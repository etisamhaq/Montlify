"""Agent tools for the personal features. Imported by ``agents.tool_bindings``.

Each tool reads the calling user from ``registry.require_user()`` (set by the
runner for every call), never from its arguments, so a model can't act on
another user's data.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from ..registry import current_tool_context, register_tool, require_user


def _conversation():
    from ..models import Conversation

    ctx = current_tool_context()
    if ctx is None or not ctx.conversation_id:
        return None
    return Conversation.objects.filter(id=ctx.conversation_id).first()


# ─── Memory (#23) ──────────────────────────────────────────────────────────


def _memory_on(user) -> bool:
    from . import memory

    return memory.is_enabled(user)


@register_tool(
    name='save_memory',
    description=(
        "Remember a lasting fact or preference about the user for future chats (e.g. 'Prefers "
        "British English', 'Is a final-year nursing student'). Use it when the user asks you to "
        "remember something, or clearly states a lasting preference about how you should help "
        "them. One short fact per call, written in the third person. Do not save passing "
        "details of this task, guesses, or secrets. To correct a saved memory, pass its id as "
        "`replaces`."
    ),
    parameters={
        'type': 'object',
        'properties': {
            'text': {'type': 'string', 'description': 'The fact, max 300 characters.'},
            'category': {
                'type': 'string',
                'enum': ['preference', 'about_me', 'work', 'other'],
                'default': 'other',
            },
            'replaces': {
                'type': 'string',
                'description': 'Id of a saved memory this one corrects (optional).',
            },
        },
        'required': ['text'],
    },
    category='memory',
    side_effect='write',
    core=True,
    available=_memory_on,
    direct=True,
    timeout_s=15,
)
def save_memory(text: str, category: str = 'other', replaces: Optional[str] = None) -> Dict[str, Any]:
    from . import memory

    user = require_user()
    conversation = _conversation()
    if not memory.active_for(user, conversation):
        return {'saved': False, 'error': 'Memory is off for this chat.'}
    try:
        fact, action = memory.save(
            user, text, category=category, source='agent',
            conversation=conversation, replaces=replaces,
        )
    except memory.MemoryRefused as exc:
        return {'saved': False, 'error': str(exc)}
    return {'saved': True, 'action': action, 'id': fact.short_id, 'text': fact.text}


@register_tool(
    name='forget_memory',
    description=(
        "Delete a saved memory about the user, by the id shown next to it. Use it when the user "
        "asks you to forget something or says a memory is wrong and should not be replaced."
    ),
    parameters={
        'type': 'object',
        'properties': {'id': {'type': 'string', 'description': 'The memory id, e.g. 3f2a9c1d.'}},
        'required': ['id'],
    },
    category='memory',
    side_effect='write',
    core=True,
    available=_memory_on,
    direct=True,
    timeout_s=15,
)
def forget_memory(id: str) -> Dict[str, Any]:  # noqa: A002 - matches the tool schema
    from . import memory

    user = require_user()
    if not memory.active_for(user, _conversation()):
        return {'deleted': False, 'error': 'Memory is off for this chat.'}
    fact = memory.forget(user, id)
    if fact is None:
        return {'deleted': False, 'error': f'No memory with id {id!r}.'}
    return {'deleted': True, 'text': fact.text}
