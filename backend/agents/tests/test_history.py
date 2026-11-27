"""Tests for the bounded conversation history (window + rolling summary)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from agents.models import AgentRunStep, Conversation, Message
from agents.services.history import build_history
from agents.services.runner import AgentRunner

from .conftest import FakeRouterScript

pytestmark = pytest.mark.django_db


@pytest.fixture
def small_window(settings):
    settings.AGENTS_HISTORY_MAX_MESSAGES = 6
    settings.AGENTS_HISTORY_SUMMARY_BATCH = 4
    settings.AGENTS_HISTORY_MAX_CHARS = 100_000
    settings.AGENTS_HISTORY_TOOL_RESULT_CHARS = 100
    return settings


def _add(conv, role, content='', idx=0, **extra):
    """Create a message with a strictly increasing created_at (stable ordering)."""
    m = Message.objects.create(conversation=conv, role=role, content=content, **extra)
    Message.objects.filter(pk=m.pk).update(
        created_at=timezone.now() - timedelta(hours=1) + timedelta(seconds=idx),
    )
    return m


def _make_turns(conv, n_turns, start=0):
    """n_turns of user/assistant pairs, then nothing else."""
    i = start
    for t in range(n_turns):
        _add(conv, 'user', f'question {t}', idx=i)
        _add(conv, 'assistant', f'answer {t}', idx=i + 1)
        i += 2
    return i


def test_short_conversation_is_sent_whole_without_summary(user, fake_router, small_window):
    conv = Conversation.objects.create(user=user)
    i = _make_turns(conv, 2)
    _add(conv, 'user', 'latest', idx=i)

    res = build_history(conv, router=fake_router)

    assert [m['content'] for m in res.messages] == [
        'question 0', 'answer 0', 'question 1', 'answer 1', 'latest',
    ]
    assert fake_router.seen_calls == []
    assert res.summary_usage is None


def test_long_conversation_is_windowed_and_summarized(user, fake_router, small_window):
    conv = Conversation.objects.create(user=user)
    i = _make_turns(conv, 6)          # 12 messages
    _add(conv, 'user', 'latest', idx=i)  # 13 total
    fake_router.script.append(FakeRouterScript(content='User asked 4 questions.'))

    res = build_history(conv, router=fake_router)

    # Summary system message first, then a window that starts on a user turn.
    assert res.messages[0]['role'] == 'system'
    assert 'User asked 4 questions.' in res.messages[0]['content']
    window = res.messages[1:]
    assert window[0]['role'] == 'user'
    assert window[-1]['content'] == 'latest'
    assert len(window) <= 6

    conv.refresh_from_db()
    assert conv.history_summary == 'User asked 4 questions.'
    assert conv.summary_message_count == res.dropped_count == 13 - len(window)

    # The summarizer saw the dropped messages, not the window.
    transcript = fake_router.seen_calls[0]['messages'][1]['content']
    assert 'question 0' in transcript
    assert 'latest' not in transcript


def test_summary_is_refreshed_in_batches_not_every_turn(user, fake_router, small_window):
    conv = Conversation.objects.create(user=user)
    i = _make_turns(conv, 3)
    _add(conv, 'user', 'q', idx=i)   # 7 messages -> window slides by one batch (4)
    fake_router.script.append(FakeRouterScript(content='summary v1'))
    build_history(conv, router=fake_router)
    assert len(fake_router.seen_calls) == 1

    # 9 messages: still inside the same batch -> no new summary call.
    _add(conv, 'assistant', 'a', idx=i + 1)
    _add(conv, 'user', 'q2', idx=i + 2)
    conv.refresh_from_db()
    res = build_history(conv, router=fake_router)
    assert len(fake_router.seen_calls) == 1
    assert 'summary v1' in res.messages[0]['content']


def test_old_tool_results_are_truncated(user, fake_router, small_window):
    conv = Conversation.objects.create(user=user)
    _add(conv, 'user', 'search it', idx=0)
    _add(conv, 'assistant', '', idx=1, tool_calls=[{
        'id': 'c1', 'type': 'function', 'function': {'name': 'web_search', 'arguments': '{}'},
    }])
    _add(conv, 'tool', 'x' * 5000, idx=2, tool_call_id='c1', tool_name='web_search')
    _add(conv, 'assistant', 'done', idx=3)
    _add(conv, 'user', 'next', idx=4)

    res = build_history(conv, router=fake_router)

    tool_msg = next(m for m in res.messages if m['role'] == 'tool')
    assert tool_msg['tool_call_id'] == 'c1'
    assert len(tool_msg['content']) < 200
    assert 'truncated 4900 chars' in tool_msg['content']


def test_char_budget_drops_oldest_turns_but_keeps_latest(user, fake_router, small_window):
    small_window.AGENTS_HISTORY_MAX_CHARS = 1000
    conv = Conversation.objects.create(user=user)
    _add(conv, 'user', 'a' * 900, idx=0)
    _add(conv, 'assistant', 'b' * 900, idx=1)
    _add(conv, 'user', 'c' * 1500, idx=2)  # newest turn alone exceeds budget
    fake_router.script.append(FakeRouterScript(content='earlier: a/b'))

    res = build_history(conv, router=fake_router)

    contents = [m['content'] for m in res.messages if m['role'] != 'system']
    assert contents == ['c' * 1500]
    assert res.dropped_count == 2


def test_summary_failure_does_not_break_the_turn(user, fake_router, small_window):
    conv = Conversation.objects.create(user=user)
    i = _make_turns(conv, 6)
    _add(conv, 'user', 'latest', idx=i)
    fake_router.script.append(FakeRouterScript(error='rate limited'))

    res = build_history(conv, router=fake_router)

    assert res.messages[-1]['content'] == 'latest'
    assert res.summary_usage is None
    assert res.notes and 'summary_failed' in res.notes[0]
    conv.refresh_from_db()
    assert conv.summary_message_count == 0  # retried next turn


def test_runner_uses_bounded_history_and_records_summary_step(user, fake_router, small_window):
    conv = Conversation.objects.create(user=user)
    _make_turns(conv, 6)
    fake_router.script = [
        FakeRouterScript(content='summary of earlier chat', prompt_tokens=50, completion_tokens=20),
        FakeRouterScript(content='Final answer'),
    ]

    events = list(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='new question', stream=True,
    ))

    assert events[-1]['data']['status'] == 'completed'
    llm_messages = fake_router.seen_calls[1]['messages']
    assert any('summary of earlier chat' in (m.get('content') or '') for m in llm_messages
               if m['role'] == 'system')
    # The runner appends its own reply to the same list after the call, so drop it.
    non_system = [m for m in llm_messages if m['role'] != 'system'][:-1]
    assert len(non_system) <= 6
    assert non_system[0]['role'] == 'user'
    assert non_system[-1]['content'] == 'new question'
    assert 'question 0' not in [m['content'] for m in non_system]

    step = AgentRunStep.objects.get(payload__purpose='history_summary')
    assert step.payload['prompt_tokens'] == 50
    assert events[-1]['data']['prompt_tokens'] >= 50
