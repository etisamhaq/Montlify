"""Durable runs: every step is saved, and an interrupted run can be resumed."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.test import override_settings
from django.utils import timezone

from agents.llm import ToolCall
from agents.models import AgentRun, AgentRunStep, Conversation
from agents.registry import AgentTool, registry
from agents.services.history import UNFINISHED_TOOL_RESULT, close_dangling_tool_calls
from agents.services.runner import AgentRunner
from agents.tasks import cleanup_stuck_runs

from .conftest import FakeRouterScript

pytestmark = pytest.mark.django_db


def _register_counter():
    calls = []

    def count_words(text: str) -> dict:
        calls.append(text)
        return {'words': len(text.split())}

    registry.register(AgentTool(
        name='count_words', description='Count words', handler=count_words,
        parameters={'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']},
    ))
    return calls


def _run_until(runner, *, user, conv, stop_after):
    """Consume a run's events up to (and including) the first ``stop_after``
    event, then simulate a crash: the process dies, so the run is left
    'running' with whatever was already saved."""
    events = []
    gen = runner.run(user=user, conversation=conv, user_message='count the words in "a b c"', stream=True)
    for event in gen:
        events.append(event)
        if event['type'] == stop_after:
            break
    run_id = next(e['data']['run_id'] for e in events if e['type'] == 'run_start')
    gen.close()  # the GeneratorExit marks it cancelled ...
    AgentRun.objects.filter(id=run_id).update(status='running', finished_at=None, error_message='')
    return AgentRun.objects.get(id=run_id)  # ... a crash would not have


def _tool_call(call_id='c1'):
    return ToolCall(id=call_id, name='count_words', arguments={'text': 'a b c'})


def test_steps_are_saved_with_stable_keys(user, fake_router):
    _register_counter()
    fake_router.script = [
        FakeRouterScript(tool_calls=[_tool_call()]),
        FakeRouterScript(content='There are 3 words.'),
    ]
    conv = Conversation.objects.create(user=user, title='t')
    list(AgentRunner(router=fake_router).run(user=user, conversation=conv, user_message='count', stream=True))
    run = AgentRun.objects.get(conversation=conv)
    assert list(run.steps.values_list('step_key', flat=True)) == ['llm:1', 'tool:1:c1', 'llm:2']
    assert run.heartbeat_at is not None
    assert run.config['temperature'] == 0.7


def test_resume_runs_unfinished_tool_calls_then_answers(user, fake_router):
    calls = _register_counter()
    fake_router.script = [FakeRouterScript(tool_calls=[_tool_call()])]
    conv = Conversation.objects.create(user=user, title='t')
    run = _run_until(AgentRunner(router=fake_router), user=user, conv=conv, stop_after='message_end')
    assert calls == []  # crashed before the tool ran

    fake_router.script = [FakeRouterScript(content='There are 3 words.')]
    events = list(AgentRunner(router=fake_router).resume(run, stream=True))

    assert calls == ['a b c']
    assert events[0]['data']['resumed'] is True
    assert events[-1]['data']['status'] == 'completed'
    assert events[-1]['data']['final_output'] == 'There are 3 words.'
    run.refresh_from_db()
    assert run.status == 'completed'
    assert list(run.steps.values_list('step_key', flat=True)) == ['llm:1', 'tool:1:c1', 'llm:2']
    roles = list(conv.messages.order_by('created_at').values_list('role', flat=True))
    assert roles == ['user', 'assistant', 'tool', 'assistant']


def test_resume_never_repeats_a_finished_tool_call(user, fake_router):
    calls = _register_counter()
    fake_router.script = [FakeRouterScript(tool_calls=[_tool_call()])]
    conv = Conversation.objects.create(user=user, title='t')
    run = _run_until(AgentRunner(router=fake_router), user=user, conv=conv, stop_after='tool_result')
    assert calls == ['a b c']

    fake_router.script = [FakeRouterScript(content='3 words.')]
    events = list(AgentRunner(router=fake_router).resume(run, stream=True))

    assert calls == ['a b c']  # not run a second time
    assert 'tool_call' not in [e['type'] for e in events]
    assert events[-1]['data']['status'] == 'completed'
    # The resumed LLM call saw the saved tool result.
    sent = fake_router.seen_calls[-1]['messages']
    assert any(m.get('role') == 'tool' and '"words": 3' in m.get('content', '') for m in sent)


def test_resume_keeps_the_step_budget(user, fake_router):
    _register_counter()
    fake_router.script = [FakeRouterScript(tool_calls=[_tool_call('c1')])]
    conv = Conversation.objects.create(user=user, title='t')
    run = _run_until(AgentRunner(router=fake_router, max_steps=2), user=user, conv=conv, stop_after='tool_result')

    fake_router.script = [FakeRouterScript(content='Final.')]
    events = list(AgentRunner(router=fake_router, max_steps=2).resume(run, stream=True))
    # Step 2 is the last one: no tools are offered.
    assert fake_router.seen_calls[-1]['tools'] is None
    assert events[-1]['data']['steps'] == 2


def test_dangling_tool_calls_get_a_placeholder_result():
    window = [
        {'role': 'user', 'content': 'q'},
        {'role': 'assistant', 'content': None, 'tool_calls': [
            {'id': 'a', 'function': {'name': 'x'}}, {'id': 'b', 'function': {'name': 'y'}},
        ]},
        {'role': 'tool', 'tool_call_id': 'a', 'name': 'x', 'content': '1'},
        {'role': 'user', 'content': 'next question'},
    ]
    out = close_dangling_tool_calls(window)
    assert [m['role'] for m in out] == ['user', 'assistant', 'tool', 'tool', 'user']
    assert out[3]['tool_call_id'] == 'b' and out[3]['content'] == UNFINISHED_TOOL_RESULT


def test_a_new_turn_after_an_interrupted_run_still_works(user, fake_router):
    _register_counter()
    fake_router.script = [FakeRouterScript(tool_calls=[_tool_call()])]
    conv = Conversation.objects.create(user=user, title='t')
    run = _run_until(AgentRunner(router=fake_router), user=user, conv=conv, stop_after='message_end')
    AgentRun.objects.filter(id=run.id).update(status='failed')

    fake_router.script = [FakeRouterScript(content='Hello again.')]
    list(AgentRunner(router=fake_router).run(user=user, conversation=conv, user_message='hi', stream=True))
    sent = fake_router.seen_calls[-1]['messages']
    ids_called = {tc['id'] for m in sent for tc in (m.get('tool_calls') or [])}
    ids_answered = {m.get('tool_call_id') for m in sent if m.get('role') == 'tool'}
    assert ids_called <= ids_answered


def _make_stale(run, minutes=30):
    AgentRun.objects.filter(id=run.id).update(heartbeat_at=timezone.now() - timedelta(minutes=minutes))


def test_cron_resumes_an_interrupted_run(user, fake_router):
    calls = _register_counter()
    fake_router.script = [FakeRouterScript(tool_calls=[_tool_call()])]
    conv = Conversation.objects.create(user=user, title='t')
    run = _run_until(AgentRunner(router=fake_router), user=user, conv=conv, stop_after='message_end')
    _make_stale(run)

    fake_router.script = [FakeRouterScript(content='3 words.')]
    result = cleanup_stuck_runs.run()

    assert result['resumed'] == [{'run_id': str(run.id), 'status': 'completed'}]
    assert result['marked_failed'] == 0
    run.refresh_from_db()
    assert run.status == 'completed' and run.resume_count == 1
    assert calls == ['a b c']


def test_cron_leaves_fresh_runs_alone_and_fails_exhausted_ones(user, fake_router):
    conv = Conversation.objects.create(user=user, title='t')
    fresh = AgentRun.objects.create(user=user, conversation=conv, status='running', heartbeat_at=timezone.now())
    exhausted = AgentRun.objects.create(user=user, conversation=conv, status='running', resume_count=1)
    _make_stale(exhausted)

    result = cleanup_stuck_runs.run()

    assert result['resumed'] == []
    assert result['marked_failed'] == 1
    fresh.refresh_from_db(); exhausted.refresh_from_db()
    assert fresh.status == 'running'
    assert exhausted.status == 'failed'


@override_settings(AGENTS_RESUME_MAX_AGE_HOURS=1)
def test_cron_does_not_resume_old_runs(user, fake_router):
    conv = Conversation.objects.create(user=user, title='t')
    old = AgentRun.objects.create(user=user, conversation=conv, status='running')
    AgentRun.objects.filter(id=old.id).update(
        started_at=timezone.now() - timedelta(hours=3), heartbeat_at=timezone.now() - timedelta(hours=3),
    )
    result = cleanup_stuck_runs.run()
    assert result['resumed'] == [] and result['marked_failed'] == 1


def test_step_keys_are_unique_per_run(user):
    from django.db import IntegrityError, transaction

    conv = Conversation.objects.create(user=user, title='t')
    run = AgentRun.objects.create(user=user, conversation=conv)
    AgentRunStep.objects.create(run=run, kind='llm', step_key='llm:1')
    AgentRunStep.objects.create(run=run, kind='llm')  # unkeyed rows are fine
    AgentRunStep.objects.create(run=run, kind='llm')
    with pytest.raises(IntegrityError), transaction.atomic():
        AgentRunStep.objects.create(run=run, kind='llm', step_key='llm:1')
