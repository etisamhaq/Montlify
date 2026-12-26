"""End-to-end tests for the agent runner with a mocked LLM router."""

from __future__ import annotations

import pytest
from django.test import override_settings

from agents.llm import ToolCall
from agents.models import AgentRun, Conversation, Message
from agents.registry import AgentTool, registry
from agents.services.runner import AgentRunner

from .conftest import FakeRouterScript

pytestmark = pytest.mark.django_db


def _drain(events):
    return list(events)


def _types(events):
    return [e['type'] for e in events]


def test_simple_completion_no_tools(user, fake_router):
    fake_router.script.append(FakeRouterScript(content='Hello!', finish_reason='stop'))
    conv = Conversation.objects.create(user=user, title='t')

    events = _drain(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='Hi there', stream=True,
    ))

    types = _types(events)
    assert 'run_start' in types
    assert types.count('token') == len('Hello!')
    assert types[-1] == 'done'
    assert events[-1]['data']['status'] == 'completed'
    assert events[-1]['data']['final_output'] == 'Hello!'

    msgs = list(conv.messages.order_by('created_at'))
    assert [m.role for m in msgs] == ['user', 'assistant']
    assert msgs[1].content == 'Hello!'


def test_tool_call_loop_executes_tool_and_completes(user, fake_router):
    captured = {}

    def echo(text: str) -> str:
        captured['text'] = text
        return f'echoed:{text}'

    registry.register(AgentTool(
        name='echo_tool', description='Echo', parameters={
            'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text'],
        }, handler=echo,
    ))

    fake_router.script = [
        FakeRouterScript(
            tool_calls=[ToolCall(id='c1', name='echo_tool', arguments={'text': 'hello'})],
            finish_reason='tool_calls',
        ),
        FakeRouterScript(content='Done!', finish_reason='stop'),
    ]
    conv = Conversation.objects.create(user=user, title='t')
    events = _drain(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='please echo', stream=True,
    ))

    assert captured['text'] == 'hello'
    types = _types(events)
    assert types.count('tool_call') == 1
    assert types.count('tool_result') == 1
    tool_evt = next(e for e in events if e['type'] == 'tool_result')
    assert tool_evt['data']['name'] == 'echo_tool'
    assert tool_evt['data']['result'] == 'echoed:hello'
    assert events[-1]['type'] == 'done'
    assert events[-1]['data']['status'] == 'completed'

    # Both tool messages should be persisted to the conversation.
    msgs = list(conv.messages.order_by('created_at'))
    roles = [m.role for m in msgs]
    assert roles == ['user', 'assistant', 'tool', 'assistant']
    assert msgs[2].tool_name == 'echo_tool'


def test_premium_tool_hidden_from_free_user(user, fake_router):
    registry.register(AgentTool(
        name='premium_only_tool', description='Premium', parameters={'type': 'object', 'properties': {}},
        handler=lambda: 'should_not_be_called', is_premium=True,
    ))
    fake_router.script.append(FakeRouterScript(content='ok', finish_reason='stop'))
    conv = Conversation.objects.create(user=user, title='t')
    _drain(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='hi', stream=True,
    ))
    schemas = fake_router.seen_calls[0]['tools']
    names = [s['function']['name'] for s in (schemas or [])]
    assert 'premium_only_tool' not in names


def test_premium_tool_visible_for_pro(pro_user, fake_router):
    registry.register(AgentTool(
        name='premium_visible_tool', description='Premium', parameters={'type': 'object', 'properties': {}},
        handler=lambda: 'ok', is_premium=True,
    ))
    fake_router.script.append(FakeRouterScript(content='ok', finish_reason='stop'))
    conv = Conversation.objects.create(user=pro_user, title='t')
    _drain(AgentRunner(router=fake_router).run(
        user=pro_user, conversation=conv, user_message='hi', stream=True,
    ))
    schemas = fake_router.seen_calls[0]['tools']
    names = [s['function']['name'] for s in (schemas or [])]
    assert 'premium_visible_tool' in names


def test_unknown_tool_call_records_error_and_continues(user, fake_router):
    fake_router.script = [
        FakeRouterScript(
            tool_calls=[ToolCall(id='c1', name='nope', arguments={})],
            finish_reason='tool_calls',
        ),
        FakeRouterScript(content='Sorry, fixed it.', finish_reason='stop'),
    ]
    conv = Conversation.objects.create(user=user, title='t')
    events = _drain(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='fail please', stream=True,
    ))
    tool_result = next(e for e in events if e['type'] == 'tool_result')
    assert tool_result['data']['error'] is True
    assert events[-1]['type'] == 'done'
    assert events[-1]['data']['status'] == 'completed'


def test_max_steps_safeguard(user, fake_router):
    # The model never stops calling a tool — runner must cap and finish.
    registry.register(AgentTool(
        name='loop_tool', description='loop', parameters={'type': 'object', 'properties': {}},
        handler=lambda: 'loop',
    ))
    fake_router.script = [
        FakeRouterScript(
            tool_calls=[ToolCall(id=f'c{i}', name='loop_tool', arguments={})],
            finish_reason='tool_calls',
        )
        for i in range(10)
    ]
    conv = Conversation.objects.create(user=user, title='t')
    events = _drain(AgentRunner(max_steps=3, router=fake_router).run(
        user=user, conversation=conv, user_message='hi', stream=True,
    ))
    assert events[-1]['type'] == 'done'
    # Step budget exhausted without any text: the run finishes deterministically
    # and is recorded as 'no_answer', not as a success.
    assert events[-1]['data']['status'] == 'no_answer'
    assert AgentRun.objects.get(id=events[-1]['data']['run_id']).status == 'no_answer'


def test_moderation_blocks_request(monkeypatch, user, fake_router):
    """When moderation flags input, the runner must short-circuit."""
    from agents.services import moderation as mod_module

    monkeypatch.setattr(
        'agents.services.runner.moderate_input',
        lambda text: mod_module.ModerationResult(flagged=True, category='violence'),
    )
    conv = Conversation.objects.create(user=user, title='t')
    events = _drain(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='blocked input', stream=True,
    ))
    assert events[0]['type'] == 'error'
    assert events[-1]['type'] == 'done'
    assert events[-1]['data']['status'] == 'blocked'
    # No conversation messages should have been persisted for moderation rejection.
    assert conv.messages.count() == 0


def test_last_step_forces_final_answer(user, fake_router):
    # On the last step the runner disables tools and asks for an answer,
    # so a model that keeps searching still ends with a real reply.
    registry.register(AgentTool(
        name='loop_tool', description='loop', parameters={'type': 'object', 'properties': {}},
        handler=lambda: 'loop',
    ))
    fake_router.script = [
        FakeRouterScript(
            tool_calls=[ToolCall(id=f'c{i}', name='loop_tool', arguments={})],
            finish_reason='tool_calls',
        )
        for i in range(2)
    ] + [FakeRouterScript(content='Here is what I found.', finish_reason='stop')]
    conv = Conversation.objects.create(user=user, title='t')
    events = _drain(AgentRunner(max_steps=3, router=fake_router).run(
        user=user, conversation=conv, user_message='hi', stream=True,
    ))
    assert [bool(c['tools']) for c in fake_router.seen_calls] == [True, True, False]
    sent = fake_router.seen_calls[-1]['messages']
    assert any(m['role'] == 'system' and 'final answer' in m['content'] for m in sent)
    # Tool history is sent as plain text, so the model cannot try another tool.
    assert not any(m['role'] == 'tool' or m.get('tool_calls') for m in sent)
    assert any(m['role'] == 'user' and m['content'].startswith('Result of loop_tool') for m in sent)
    assert events[-1]['data']['status'] == 'completed'
    assert events[-1]['data']['final_output'] == 'Here is what I found.'


def test_repeated_tool_call_is_skipped(user, fake_router):
    # The same search twice (only plural/punctuation differ) runs the tool once.
    calls = []
    registry.register(AgentTool(
        name='search_tool', description='search',
        parameters={'type': 'object', 'properties': {'query': {'type': 'string'}, 'max_results': {'type': 'integer'}}},
        handler=lambda query, max_results=5: calls.append(query) or 'results',
    ))
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='a', name='search_tool', arguments={'query': 'best laptops under $1000'})],
                         finish_reason='tool_calls'),
        FakeRouterScript(tool_calls=[ToolCall(id='b', name='search_tool', arguments={'query': 'Best laptop under 1000', 'max_results': 10})],
                         finish_reason='tool_calls'),
        FakeRouterScript(tool_calls=[ToolCall(id='c', name='search_tool', arguments={'query': 'battery life of tablets'})],
                         finish_reason='tool_calls'),
        FakeRouterScript(content='done', finish_reason='stop'),
    ]
    conv = Conversation.objects.create(user=user, title='t')
    events = _drain(AgentRunner(max_steps=6, router=fake_router).run(
        user=user, conversation=conv, user_message='hi', stream=True,
    ))
    assert calls == ['best laptops under $1000', 'battery life of tablets']
    results = [e['data'] for e in events if e['type'] == 'tool_result']
    assert results[1]['result']['skipped'] is True
    assert events[-1]['data']['status'] == 'completed'


def test_message_end_reports_step_usage(user, fake_router):
    fake_router.script = [FakeRouterScript(content='hello', finish_reason='stop',
                                           prompt_tokens=12, completion_tokens=5)]
    conv = Conversation.objects.create(user=user, title='t')
    events = _drain(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='hi', stream=True,
    ))
    end = next(e['data'] for e in events if e['type'] == 'message_end')
    assert end['prompt_tokens'] == 12 and end['completion_tokens'] == 5
    assert 'cost_usd' in end


def test_client_disconnect_marks_run_cancelled(user, fake_router):
    fake_router.script = [FakeRouterScript(content='hello', finish_reason='stop')]
    conv = Conversation.objects.create(user=user, title='t')
    gen = AgentRunner(router=fake_router).run(user=user, conversation=conv, user_message='hi', stream=True)
    run_id = None
    for evt in gen:
        if evt['type'] == 'run_start':
            run_id = evt['data']['run_id']
        if evt['type'] == 'message_start':
            break
    gen.close()  # what the server does when the client goes away
    run = AgentRun.objects.get(id=run_id)
    assert run.status == 'cancelled'
    assert run.finished_at is not None


def test_safe_event_stream_closes_inner_generator_on_disconnect():
    from agents.services.streaming import safe_event_stream

    closed = []

    def inner():
        try:
            yield {'type': 'a', 'data': {}}
            yield {'type': 'b', 'data': {}}
        except GeneratorExit:
            closed.append(True)
            raise

    outer = safe_event_stream(inner)
    next(outer)
    outer.close()
    assert closed == [True]


@override_settings(AGENTS_MAX_RESUMES=0)
def test_cleanup_stuck_runs_marks_old_running_runs_failed(user):
    from datetime import timedelta
    from django.utils import timezone
    from agents.tasks import cleanup_stuck_runs

    conv = Conversation.objects.create(user=user, title='t')
    old = AgentRun.objects.create(user=user, conversation=conv, user_input='x', status='running')
    AgentRun.objects.filter(id=old.id).update(started_at=timezone.now() - timedelta(hours=2))
    fresh = AgentRun.objects.create(user=user, conversation=conv, user_input='y', status='running')
    done = AgentRun.objects.create(user=user, conversation=conv, user_input='z', status='completed')
    AgentRun.objects.filter(id=done.id).update(started_at=timezone.now() - timedelta(hours=2))

    assert cleanup_stuck_runs.run()['marked_failed'] == 1
    old.refresh_from_db(); fresh.refresh_from_db(); done.refresh_from_db()
    assert old.status == 'failed' and 'Interrupted' in old.error_message and old.finished_at
    assert fresh.status == 'running'
    assert done.status == 'completed'
