"""
Bounded conversation history for the agent runner.

Sending the whole conversation on every turn eventually overflows the model's
context window and Groq's tokens-per-minute limit. This module builds the
history the LLM actually sees:

1. **Window** — only the most recent ``AGENTS_HISTORY_MAX_MESSAGES`` messages.
   The window always starts on a ``user`` message so a tool result is never
   separated from the assistant tool call that produced it.
2. **Short tool outputs** — tool results from earlier turns are truncated to
   ``AGENTS_HISTORY_TOOL_RESULT_CHARS``; the model already used them.
3. **Character budget** — if the window is still larger than
   ``AGENTS_HISTORY_MAX_CHARS``, whole old turns are dropped (the newest turn
   is always kept).
4. **Rolling summary** — messages that fall out of the window are folded into
   ``Conversation.history_summary`` by one small LLM call, injected as a system
   message. The window slides in batches of ``AGENTS_HISTORY_SUMMARY_BATCH``
   messages, so the summary is refreshed occasionally rather than every turn.
   If summarizing fails, the turn still runs with the previous summary and the
   update is retried on the next turn.
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from django.conf import settings

from ..llm import LLMResponse

logger = logging.getLogger(__name__)

_SUMMARY_MSG_CHARS = 1200      # per-message cap inside the summarization transcript
_SUMMARY_TOOL_CHARS = 300      # tool results matter less for the summary
_SUMMARY_TRANSCRIPT_CHARS = 16000

SUMMARY_SYSTEM_PROMPT = (
    'You maintain a running summary of a chat between a user and an AI writing '
    'assistant. Merge the previous summary with the new messages into one updated '
    'summary. Keep: the user\'s goals, preferences (tone, audience, style, language), '
    'important facts and names, decisions made, content already produced (briefly), '
    'and open questions. Drop small talk. Write plain prose or short bullets, at most '
    '250 words. Output only the summary.'
)


@dataclass
class HistoryResult:
    messages: List[Dict[str, Any]]
    summary_usage: Optional[LLMResponse] = None
    dropped_count: int = 0
    notes: List[str] = field(default_factory=list)


def _setting(name: str, default: int) -> int:
    try:
        return int(getattr(settings, name, default))
    except (TypeError, ValueError):
        return default


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return f'{text[:limit]}… [truncated {len(text) - limit} chars]'


def _to_payload(m, tool_chars: int) -> Dict[str, Any]:
    entry: Dict[str, Any] = {'role': m.role}
    if m.role == 'tool':
        entry['tool_call_id'] = m.tool_call_id
        entry['name'] = m.tool_name
        entry['content'] = _truncate(m.content or '', tool_chars)
    else:
        entry['content'] = m.content or ''
        if m.tool_calls:
            entry['tool_calls'] = m.tool_calls
    return entry


def _size(entry: Dict[str, Any]) -> int:
    n = len(entry.get('content') or '')
    if entry.get('tool_calls'):
        n += len(json.dumps(entry['tool_calls'], default=str))
    return n


def _next_user_index(msgs, start: int) -> int:
    """First index >= start holding a user message (len(msgs) if none)."""
    for i in range(start, len(msgs)):
        if msgs[i].role == 'user':
            return i
    return len(msgs)


def _transcript(msgs) -> str:
    lines: List[str] = []
    for m in msgs:
        if m.role == 'user':
            lines.append(f'User: {_truncate(m.content or "", _SUMMARY_MSG_CHARS)}')
        elif m.role == 'assistant':
            if m.content:
                lines.append(f'Assistant: {_truncate(m.content, _SUMMARY_MSG_CHARS)}')
            for tc in m.tool_calls or []:
                name = (tc.get('function') or {}).get('name') or 'tool'
                lines.append(f'Assistant called tool: {name}')
        elif m.role == 'tool':
            lines.append(f'Tool {m.tool_name or ""} result: '
                         f'{_truncate(m.content or "", _SUMMARY_TOOL_CHARS)}')
    text = '\n'.join(lines)
    # Keep the most recent part if a batch is unusually large.
    return text[-_SUMMARY_TRANSCRIPT_CHARS:]


def _summarize(router, previous: str, msgs) -> Optional[LLMResponse]:
    user_content = (
        f'Previous summary:\n{previous or "(none)"}\n\n'
        f'New messages:\n{_transcript(msgs)}'
    )
    res = router.chat(
        messages=[
            {'role': 'system', 'content': SUMMARY_SYSTEM_PROMPT},
            {'role': 'user', 'content': user_content},
        ],
        tools=None,
        tool_choice='none',
        temperature=0.2,
        # Generous: reasoning models spend part of this budget before answering.
        max_tokens=1024,
    )
    if not (res.content or '').strip():
        raise ValueError('empty summary from model')
    return res


def build_history(conversation, *, router) -> HistoryResult:
    """Return the bounded message list (summary + window) for the next LLM call.

    Expects the current user message to be saved already, so it is the last
    message of the conversation.
    """
    max_messages = max(2, _setting('AGENTS_HISTORY_MAX_MESSAGES', 20))
    batch = max(1, _setting('AGENTS_HISTORY_SUMMARY_BATCH', 10))
    max_chars = max(1000, _setting('AGENTS_HISTORY_MAX_CHARS', 24000))
    tool_chars = max(100, _setting('AGENTS_HISTORY_TOOL_RESULT_CHARS', 1500))

    msgs = list(conversation.messages.order_by('created_at'))
    total = len(msgs)

    # 1. Window start, advanced in whole batches so the summary isn't rebuilt
    #    every turn, then moved forward to a turn boundary.
    cut = 0
    if total > max_messages:
        cut = math.ceil((total - max_messages) / batch) * batch
        cut = _next_user_index(msgs, min(cut, total - 1))

    # 2–3. Truncate old tool outputs, then enforce the character budget by
    #      dropping whole oldest turns (never the newest one).
    window = [_to_payload(m, tool_chars) for m in msgs[cut:]]
    while sum(_size(e) for e in window) > max_chars:
        next_turn = _next_user_index(msgs, cut + 1)
        if next_turn >= total:
            break  # only the newest turn is left
        window = window[next_turn - cut:]
        cut = next_turn

    result = HistoryResult(messages=[], dropped_count=cut)

    # 4. Fold newly dropped messages into the rolling summary.
    covered = conversation.summary_message_count or 0
    if covered > total:  # messages were deleted; summary no longer lines up
        covered = 0
    summary = conversation.history_summary or ''
    if cut > covered:
        try:
            res = _summarize(router, summary, msgs[covered:cut])
            summary = res.content.strip()
            result.summary_usage = res
            conversation.history_summary = summary
            conversation.summary_message_count = cut
            conversation.save(update_fields=['history_summary', 'summary_message_count'])
        except Exception as exc:  # noqa: BLE001 — never fail the turn over a summary
            logger.warning('History summary failed for conversation %s: %s', conversation.id, exc)
            result.notes.append(f'summary_failed: {exc}')

    if summary and cut > 0:
        result.messages.append({'role': 'system', 'content': (
            'Summary of the earlier part of this conversation (older messages are not '
            'shown):\n' + summary
        )})
    result.messages.extend(close_dangling_tool_calls(window))
    return result


UNFINISHED_TOOL_RESULT = json.dumps({
    'error': 'This tool call did not finish (the run was interrupted, cancelled or not approved).',
})


def close_dangling_tool_calls(window: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Give every assistant tool call a result.

    Providers reject a history where an assistant ``tool_calls`` entry has no
    matching ``tool`` message. That happens when a run stops between the two:
    a crash, a cancelled stream, or an action that was never approved. Without
    this, one interrupted run would break every later turn of the chat.
    """
    out: List[Dict[str, Any]] = []
    i = 0
    while i < len(window):
        entry = window[i]
        out.append(entry)
        i += 1
        calls = entry.get('tool_calls') if entry.get('role') == 'assistant' else None
        if not calls:
            continue
        answered = set()
        while i < len(window) and window[i].get('role') == 'tool':
            answered.add(window[i].get('tool_call_id'))
            out.append(window[i])
            i += 1
        for call in calls:
            call_id = call.get('id')
            if call_id and call_id not in answered:
                name = (call.get('function') or {}).get('name') or call.get('name') or 'tool'
                out.append({
                    'role': 'tool', 'tool_call_id': call_id, 'name': name,
                    'content': UNFINISHED_TOOL_RESULT,
                })
    return out
