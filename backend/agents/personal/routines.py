"""Scheduled routines (#27): an agent runs a saved prompt on a schedule and
the answer is emailed to the user.

There is no always-on worker on the free tier, so the GitHub Actions cron
calls ``tasks.run_due_routines`` every hour. Each call runs the routines that
are due, within a time budget that fits the cron request, and leaves the rest
for the next call. A routine is claimed by moving its ``next_run_at`` forward
with a conditional update, so two overlapping cron calls can't both run it.

Runs go through the normal ``AgentRunner``: monthly budgets, per-run caps,
approvals and taint tracking all apply. A run that needs approval pauses and
the email asks the user to approve it in the app.
"""

from __future__ import annotations

import datetime as dt
import html
import logging
import time
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from django.utils import timezone

from ..models import Agent, AgentRun, Conversation, Routine

logger = logging.getLogger(__name__)

MAX_PROMPT = 2000
MAX_FAILURES = 3

ROUTINE_NOTE = (
    'This message is a scheduled routine named "{name}", running on {date} ({tz}). The user '
    'is not watching the chat, so do not ask clarifying questions: make sensible assumptions, '
    'do the task, and write a complete, well-structured answer they can read in an email. '
    'Cite sources for anything you looked up.'
)


class RoutineError(ValueError):
    """Invalid routine settings; the message is safe to show the user."""


# ─── schedule ──────────────────────────────────────────────────────────────


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name or 'UTC')
    except (ZoneInfoNotFoundError, ValueError):
        raise RoutineError(f'Unknown time zone {name!r}.')


def _matches(frequency: str, weekday: Optional[int], day: dt.date) -> bool:
    if frequency == 'daily':
        return True
    if frequency == 'weekdays':
        return day.weekday() < 5
    if frequency == 'weekly':
        return day.weekday() == (weekday or 0)
    raise RoutineError(f'Unknown frequency {frequency!r}.')


def next_run_after(routine: Routine, after: Optional[dt.datetime] = None) -> dt.datetime:
    """The first scheduled time strictly after ``after`` (default now), in UTC."""
    after = after or timezone.now()
    tz = zone(routine.timezone)
    local_after = after.astimezone(tz)
    day = local_after.date()
    for _ in range(8):
        candidate = dt.datetime.combine(day, routine.time_of_day).replace(tzinfo=tz)
        # Normalise across DST gaps (02:30 on a spring-forward day becomes 03:30).
        candidate = candidate.astimezone(dt.timezone.utc).astimezone(tz)
        if candidate > local_after and _matches(routine.frequency, routine.weekday, day):
            return candidate.astimezone(dt.timezone.utc)
        day += dt.timedelta(days=1)
    raise RoutineError('Could not work out the next run time.')  # pragma: no cover


def limit_for(user) -> Optional[int]:
    from accounts.entitlements import feature_limit

    value = feature_limit(user, 'routines_max')
    return None if value is None else int(value)


def validate(user, data: Dict[str, Any], instance: Optional[Routine] = None) -> Dict[str, Any]:
    """Clean routine fields from an API payload. Raises ``RoutineError``."""
    out: Dict[str, Any] = {}
    get = lambda key, default=None: data.get(key, getattr(instance, key, default) if instance else default)  # noqa: E731

    name = str(get('name') or '').strip()
    if not name:
        raise RoutineError('Give the routine a name.')
    out['name'] = name[:120]

    prompt = str(get('prompt') or '').strip()
    if not prompt:
        raise RoutineError('Write what the agent should do.')
    if len(prompt) > MAX_PROMPT:
        raise RoutineError(f'The instructions can be at most {MAX_PROMPT} characters.')
    out['prompt'] = prompt

    frequency = get('frequency', 'daily')
    if frequency not in dict(Routine.FREQUENCY_CHOICES):
        raise RoutineError('Frequency must be daily, weekdays or weekly.')
    out['frequency'] = frequency
    weekday = get('weekday')
    if frequency == 'weekly':
        try:
            weekday = int(weekday)
        except (TypeError, ValueError):
            raise RoutineError('Pick a day of the week.')
        if not 0 <= weekday <= 6:
            raise RoutineError('Pick a day of the week.')
    else:
        weekday = None
    out['weekday'] = weekday

    raw_time = get('time_of_day')
    if isinstance(raw_time, dt.time):
        out['time_of_day'] = raw_time.replace(second=0, microsecond=0)
    else:
        try:
            hours, minutes = str(raw_time or '').split(':')[:2]
            out['time_of_day'] = dt.time(int(hours), int(minutes))
        except (TypeError, ValueError):
            raise RoutineError('Time must look like 07:30.')

    tz_name = str(get('timezone', 'UTC') or 'UTC')
    zone(tz_name)
    out['timezone'] = tz_name

    delivery = get('delivery', 'email')
    if delivery not in dict(Routine.DELIVERY_CHOICES):
        raise RoutineError('Delivery must be email or app.')
    out['delivery'] = delivery

    enabled = get('enabled', True)
    out['enabled'] = bool(enabled)

    agent_id = data.get('agent_id', str(instance.agent_id) if instance and instance.agent_id else None)
    if agent_id:
        agent = Agent.objects.filter(Q(user=user) | Q(is_public=True), id=agent_id).first()
        if agent is None:
            raise RoutineError('That agent was not found.')
        out['agent'] = agent
    else:
        out['agent'] = None
    return out


def check_capacity(user) -> None:
    limit = limit_for(user)
    if limit is not None and Routine.objects.filter(user=user).count() >= limit:
        raise RoutineError(
            f"Your plan includes {limit} routine{'s' if limit != 1 else ''}. Delete one or upgrade to Pro."
        )


def serialize(routine: Routine) -> Dict[str, Any]:
    return {
        'id': str(routine.id),
        'name': routine.name,
        'prompt': routine.prompt,
        'agent_id': str(routine.agent_id) if routine.agent_id else None,
        'agent_name': routine.agent.name if routine.agent_id and routine.agent else None,
        'frequency': routine.frequency,
        'weekday': routine.weekday,
        'time_of_day': routine.time_of_day.strftime('%H:%M') if routine.time_of_day else None,
        'timezone': routine.timezone,
        'delivery': routine.delivery,
        'enabled': routine.enabled,
        'next_run_at': routine.next_run_at.isoformat() if routine.next_run_at and routine.enabled else None,
        'last_run_at': routine.last_run_at.isoformat() if routine.last_run_at else None,
        'last_status': routine.last_status or None,
        'last_error': routine.last_error or None,
        'last_conversation_id': str(routine.last_conversation_id) if routine.last_conversation_id else None,
        'consecutive_failures': routine.consecutive_failures,
        'created_at': routine.created_at.isoformat() if routine.created_at else None,
    }


# ─── delivery ──────────────────────────────────────────────────────────────


def safe_email_html(markdown_text: str) -> str:
    """Agent output as email HTML with no way to leak data on open: raw HTML
    is escaped, images become links, links show where they go."""
    import markdown as md
    from bs4 import BeautifulSoup

    escaped = (markdown_text or '').replace('&', '&amp;').replace('<', '&lt;')
    rendered = md.markdown(escaped, extensions=['extra', 'sane_lists'])
    soup = BeautifulSoup(rendered, 'html.parser')
    for img in soup.find_all('img'):
        src = img.get('src') or ''
        label = f"[Image: {img.get('alt')}]" if img.get('alt') else '[Image]'
        if src.startswith(('http://', 'https://')):
            link = soup.new_tag('a', href=src)
            link.string = label
            img.replace_with(link)
        else:
            img.replace_with(label)
    for a in soup.find_all('a'):
        href = a.get('href') or ''
        if not href.startswith(('http://', 'https://', 'mailto:')):
            a.unwrap()
            continue
        a.attrs = {'href': href, 'rel': 'noopener noreferrer nofollow', 'target': '_blank'}
    return str(soup)


def _email_layout(title: str, body_html: str, footer_html: str) -> str:
    return (
        '<div style="font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;max-width:640px;'
        'margin:0 auto;color:#111827;line-height:1.55">'
        f'<h2 style="margin:0 0 12px">{html.escape(title)}</h2>{body_html}'
        '<hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0">'
        f'<p style="font-size:12px;color:#6b7280">{footer_html}</p></div>'
    )


def deliver(routine: Routine, run: Optional[AgentRun], conversation: Conversation) -> bool:
    """Email the result. Returns True if an email was sent."""
    if routine.delivery != 'email' or not routine.user.email:
        return False
    base = getattr(settings, 'FRONTEND_URL', '').rstrip('/')
    chat_url = f'{base}/chat?c={conversation.id}'
    manage_url = f'{base}/agents/routines'
    status = run.status if run else 'failed'
    footer = (
        f'Montlify routine “{html.escape(routine.name)}”. '
        f'<a href="{chat_url}">Open the chat</a> · <a href="{manage_url}">Manage routines</a>'
    )
    if status == 'awaiting_approval':
        subject = f'Approve a step in “{routine.name}”'
        text = (f'Your routine "{routine.name}" wants to take an action that needs your approval.\n'
                f'Open the chat to approve or decline it: {chat_url}')
        body = (f'<p>Your routine wants to take an action that needs your approval.</p>'
                f'<p><a href="{chat_url}">Review it in Montlify</a></p>')
    elif status in ('completed',) and run and run.final_output:
        subject = f'{routine.name} · {timezone.now().astimezone(zone(routine.timezone)).strftime("%a %d %b")}'
        text = f'{run.final_output}\n\n---\nOpen the chat: {chat_url}\nManage routines: {manage_url}'
        body = safe_email_html(run.final_output)
    else:
        subject = f'Your routine “{routine.name}” did not finish'
        reason = (run.error_message if run else '') or routine.last_error or 'The agent could not produce an answer.'
        text = f'{reason}\n\nOpen the chat: {chat_url}\nManage routines: {manage_url}'
        body = f'<p>{html.escape(reason)}</p>'
    try:
        send_mail(subject[:150], text, settings.DEFAULT_FROM_EMAIL, [routine.user.email],
                  html_message=_email_layout(routine.name, body, footer), fail_silently=False)
        return True
    except Exception:  # noqa: BLE001 - the run itself succeeded; log and move on
        logger.exception('Could not email routine %s', routine.id)
        return False


# ─── running ───────────────────────────────────────────────────────────────


def _over_daily_quota(user) -> Optional[str]:
    from accounts.budget import BudgetExceeded, check_budget

    from ..chat_views import _daily_run_count, _daily_run_limit

    try:
        check_budget(user)
    except BudgetExceeded as exc:
        detail = exc.detail.get('detail') if isinstance(exc.detail, dict) else str(exc.detail)
        return str(detail)
    if _daily_run_count(user) >= _daily_run_limit(user):
        return 'Daily agent run limit reached.'
    return None


def run_routine(routine: Routine, *, max_seconds: Optional[float] = None) -> Dict[str, Any]:
    """Run one routine now and deliver it. Updates its status fields; does
    not move ``next_run_at`` (the caller claims the slot)."""
    from ..services.runner import DEFAULT_SYSTEM_PROMPT, AgentRunner

    user = routine.user
    now = timezone.now()
    local = now.astimezone(zone(routine.timezone))
    blocked = _over_daily_quota(user)
    if blocked:
        routine.last_run_at, routine.last_status, routine.last_error = now, 'skipped', blocked[:500]
        routine.save(update_fields=['last_run_at', 'last_status', 'last_error', 'updated_at'])
        return {'routine': str(routine.id), 'status': 'skipped', 'reason': blocked}

    agent = routine.agent
    conversation = Conversation.objects.create(
        user=user, agent=agent, title=f'{routine.name} · {local.strftime("%d %b %Y")}'[:200],
        metadata={'routine_id': str(routine.id)},
    )
    persona = (agent.system_prompt.strip() if agent and agent.system_prompt else '') or DEFAULT_SYSTEM_PROMPT
    note = ROUTINE_NOTE.format(name=routine.name, date=local.strftime('%A %d %B %Y, %H:%M'), tz=routine.timezone)
    error = ''
    try:
        for _ in AgentRunner().run(
            user=user, conversation=conversation, user_message=routine.prompt,
            system_prompt=f'{persona}\n\n{note}',
            allowed_tool_names=list(agent.allowed_tools) if agent and agent.allowed_tools else None,
            temperature=float(agent.temperature) if agent else 0.5,
            stream=False, max_seconds=max_seconds,
        ):
            pass
    except Exception as exc:  # noqa: BLE001 - one routine must not stop the rest
        logger.exception('Routine %s crashed', routine.id)
        error = str(exc)[:500] or exc.__class__.__name__

    run = AgentRun.objects.filter(conversation=conversation).order_by('-started_at').first()
    status = run.status if run else 'failed'
    ok = status in ('completed', 'awaiting_approval')
    routine.last_run_at = now
    routine.last_status = status
    routine.last_error = '' if ok else (error or (run.error_message if run else '') or status)[:500]
    routine.last_conversation = conversation
    routine.consecutive_failures = 0 if ok else routine.consecutive_failures + 1
    if routine.consecutive_failures >= MAX_FAILURES:
        routine.enabled = False
        routine.last_error = (f'Paused after {MAX_FAILURES} failed runs in a row. '
                              f'Last error: {routine.last_error}')[:500]
    routine.save(update_fields=['last_run_at', 'last_status', 'last_error', 'last_conversation',
                                'consecutive_failures', 'enabled', 'updated_at'])
    emailed = deliver(routine, run, conversation) if (ok or not routine.enabled) else False
    return {'routine': str(routine.id), 'status': status, 'conversation': str(conversation.id), 'emailed': emailed}


def claim(routine: Routine, now: dt.datetime) -> bool:
    """Move the routine's next run forward; True if this caller won it."""
    upcoming = next_run_after(routine, now)
    return Routine.objects.filter(id=routine.id, next_run_at=routine.next_run_at, enabled=True) \
        .update(next_run_at=upcoming) == 1


def run_due(*, time_budget_s: Optional[float] = None, batch: Optional[int] = None) -> Dict[str, Any]:
    """Run routines whose time has come, oldest first, within the budget."""
    time_budget_s = float(time_budget_s if time_budget_s is not None
                          else getattr(settings, 'AGENTS_ROUTINES_TIME_BUDGET_S', 170))
    batch = int(batch if batch is not None else getattr(settings, 'AGENTS_ROUTINES_BATCH', 5))
    started = time.monotonic()
    now = timezone.now()
    results: List[Dict[str, Any]] = []
    due = list(Routine.objects.filter(enabled=True, next_run_at__lte=now)
               .select_related('user', 'agent').order_by('next_run_at')[:batch])
    for routine in due:
        remaining = time_budget_s - (time.monotonic() - started)
        if remaining < 45:  # not enough time for a useful run; next cron call will take it
            break
        if not claim(routine, now):
            continue
        results.append(run_routine(routine, max_seconds=max(30.0, remaining - 15)))
    left = Routine.objects.filter(enabled=True, next_run_at__lte=now).count()
    return {'ran': len(results), 'left_due': left, 'results': results}
