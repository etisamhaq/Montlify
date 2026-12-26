"""Approvals: the user OKs risky tool calls before they run.

Flow:

1. The model calls a tool that needs approval. The runner saves a
   :class:`~agents.models.PendingAction` with the exact arguments, marks the run
   ``awaiting_approval``, emits an ``approval_required`` event and stops.
2. The user approves (optionally after editing the arguments) or declines via
   ``POST /api/agents/chat/approvals/<id>/``. Every decision is written to the
   audit log.
3. The client calls ``POST /api/agents/chat/runs/<id>/resume/``. The runner
   picks the run up where it stopped: it runs the approved call, or tells the
   model the user declined it, then continues.

Nothing runs by default: a pending action expires after
``AGENTS_APPROVAL_TTL_MINUTES`` (checked by the frequent cron job) and counts
as declined, and sending a new chat message declines what was pending.

Which calls need approval (``approval_reason``):

- ``tool``: the tool always needs it (``AgentTool.needs_approval``: tools that
  send things to other people, or that opted in);
- ``untrusted_content``: a tool that changes or sends something, called after
  the run read content from outside (web pages, emails, files). That content
  may carry instructions meant to hijack the agent ("prompt injection"), so
  its consequences get a human check. See ``services.taint``.
- ``data_exfiltration``: a tool that can carry data out (``egress``, e.g. a
  web search query) once the run has read both private data and untrusted
  content.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Dict, Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ..models import AgentRun, PendingAction
from ..registry import AgentTool, registry

REASON_TEXT = {
    'tool': 'This action reaches outside Montlify, so it needs your OK before it runs.',
    'untrusted_content': (
        'Earlier in this run the agent read outside content (such as web pages), which can '
        'contain hidden instructions. Check that this action is what you want.'
    ),
    'data_exfiltration': (
        'This run has read both your private data and outside content. This action could send '
        'data out of Montlify, so check that it contains nothing you want to keep private.'
    ),
}

DECLINED_NOTE = (
    'The user declined this action, so it was not run. Do not try it again. '
    'Tell the user what you would have done, and continue without it.'
)
EXPIRED_NOTE = 'Nobody approved this action in time, so it was not run. Do not try it again.'


class ApprovalError(Exception):
    """A decision that can't be applied (already decided, expired, bad args)."""


def ttl() -> timedelta:
    return timedelta(minutes=int(getattr(settings, 'AGENTS_APPROVAL_TTL_MINUTES', 1440)))


def _tool_for(action: PendingAction):
    """The tool behind a pending action: a registered tool, or one built
    for this user from a connected account."""
    tool = registry.get(action.tool_name)
    if tool is None:
        from ..personal.google import find_tool

        tool = find_tool(action.user, action.tool_name)
    return tool


def approval_reason(tool: AgentTool, run: AgentRun) -> Optional[str]:
    from .taint import egress_needs_approval

    if tool.needs_approval:
        return 'tool'
    if tool.side_effect != 'none' and run.tainted:
        return 'untrusted_content'
    if egress_needs_approval(tool, run):
        return 'data_exfiltration'
    return None


def create_pending(run: AgentRun, *, step_key: str, call, arguments: Dict[str, Any],
                   reason: str) -> PendingAction:
    action, _ = PendingAction.objects.get_or_create(
        run=run, step_key=step_key,
        defaults={
            'user': run.user,
            'tool_call_id': call.id,
            'tool_name': call.name,
            'arguments': arguments,
            'reason': reason,
            'expires_at': timezone.now() + ttl(),
        },
    )
    return action


def approval_event(action: PendingAction, tool: Optional[AgentTool]) -> Dict[str, Any]:
    return {'type': 'approval_required', 'data': serialize(action, tool)}


def serialize(action: PendingAction, tool: Optional[AgentTool] = None) -> Dict[str, Any]:
    if tool is None:
        tool = _tool_for(action)
    return {
        'action_id': str(action.id),
        'run_id': str(action.run_id),
        'conversation_id': str(action.run.conversation_id),
        'tool': action.tool_name,
        'tool_description': tool.description if tool else '',
        'side_effect': tool.side_effect if tool else 'none',
        'arguments': action.arguments,
        'edited_arguments': action.edited_arguments,
        'reason': action.reason,
        'reason_text': REASON_TEXT.get(action.reason, ''),
        'status': action.status,
        'created_at': action.created_at.isoformat() if action.created_at else None,
        'expires_at': action.expires_at.isoformat() if action.expires_at else None,
        'decided_at': action.decided_at.isoformat() if action.decided_at else None,
    }


def decide(action: PendingAction, *, approve: bool, arguments: Optional[Dict[str, Any]] = None,
           request=None) -> PendingAction:
    """Apply the user's decision. Raises :class:`ApprovalError` if it can't."""
    from accounts import audit

    from .tool_guard import prepare_arguments

    with transaction.atomic():
        action = PendingAction.objects.select_for_update().get(pk=action.pk)
        if action.status != 'pending':
            raise ApprovalError(f'This action was already {action.status}.')
        if action.expires_at <= timezone.now():
            raise ApprovalError('This approval request has expired.')

        edited = None
        if approve and arguments is not None and arguments != action.arguments:
            tool = _tool_for(action)
            if tool is None:
                raise ApprovalError('This tool is no longer available.')
            prepared = prepare_arguments(tool, arguments)
            if not prepared.ok:
                raise ApprovalError(prepared.error)
            edited = prepared.arguments

        action.status = 'approved' if approve else 'denied'
        action.edited_arguments = edited
        action.decided_at = timezone.now()
        action.save(update_fields=['status', 'edited_arguments', 'decided_at'])

    audit.record(
        f'agents.action_{action.status}', request=request, target=action,
        tool=action.tool_name, run_id=str(action.run_id), reason=action.reason,
        edited=edited is not None,
    )
    return action


def decline_pending_for_conversation(conversation, *, request=None) -> int:
    """A new message replaces a run that is waiting for approval: decline
    what it was waiting for and close the run."""
    from accounts import audit

    actions = list(PendingAction.objects.filter(
        run__conversation=conversation, status='pending',
    ).select_related('run'))
    for action in actions:
        action.status = 'denied'
        action.decided_at = timezone.now()
        action.save(update_fields=['status', 'decided_at'])
        audit.record('agents.action_denied', request=request, target=action,
                     tool=action.tool_name, run_id=str(action.run_id), reason=action.reason,
                     superseded=True)
    runs = AgentRun.objects.filter(conversation=conversation, status='awaiting_approval')
    for run in runs:
        run.mark_finished('cancelled', error='A new message was sent before the action was approved')
    return len(actions)


def expire_overdue() -> Dict[str, int]:
    """Expire pending actions past their deadline and close their runs."""
    from accounts import audit

    now = timezone.now()
    overdue = list(PendingAction.objects.filter(status='pending', expires_at__lte=now).select_related('run'))
    run_ids = set()
    for action in overdue:
        action.status = 'expired'
        action.decided_at = now
        action.save(update_fields=['status', 'decided_at'])
        audit.record('agents.action_expired', target=action, tool=action.tool_name,
                     run_id=str(action.run_id), reason=action.reason)
        run_ids.add(action.run_id)
    closed = 0
    for run in AgentRun.objects.filter(id__in=run_ids, status='awaiting_approval'):
        if not run.pending_actions.filter(status='pending').exists():
            run.mark_finished('cancelled', error='The approval request expired, so the action was not run')
            closed += 1
    return {'expired': len(overdue), 'runs_closed': closed}
