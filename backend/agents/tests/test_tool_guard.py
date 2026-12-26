"""Tool-call hardening: argument validation, rate-limit retry, result trimming."""

from __future__ import annotations

import json

import pytest
from django.test import override_settings

from agents.llm import LLMResponse, LLMRouter, ToolCall, rate_limit_wait_seconds
from agents.models import Conversation
from agents.registry import AgentTool, registry
from agents.services.runner import AgentRunner, _compact_older_tool_results, _tool_message_content
from agents.services.tool_guard import prepare_arguments

from .conftest import FakeRouterScript

SEARCH_SCHEMA = {
    'type': 'object',
    'properties': {
        'query': {'type': 'string'},
        'max_results': {'type': 'integer', 'minimum': 1, 'maximum': 10},
        'exact': {'type': 'boolean'},
        'mode': {'type': 'string', 'enum': ['fast', 'deep']},
    },
    'required': ['query'],
}


def _make_handler(calls=None):
    def lookup(query: str, max_results: int = 5, exact: bool = False, mode: str = 'fast') -> str:
        if calls is not None:
            calls.append({'query': query, 'max_results': max_results})
        return f'found {query}'
    return lookup


def _tool(handler=None, name='lookup'):
    return AgentTool(name=name, description='Look something up', parameters=SEARCH_SCHEMA,
                     handler=handler or _make_handler())


# ─── prepare_arguments ────────────────────────────────────────────────────


def test_string_numbers_and_booleans_are_coerced():
    prepared = prepare_arguments(_tool(), {'query': 'x', 'max_results': '5', 'exact': 'TRUE'})
    assert prepared.ok
    assert prepared.arguments == {'query': 'x', 'max_results': 5, 'exact': True}


def test_unknown_fields_are_dropped_not_fatal():
    prepared = prepare_arguments(_tool(), {'query': 'x', 'language': 'en'})
    assert prepared.ok
    assert prepared.arguments == {'query': 'x'}
    assert prepared.dropped == ['language']


@pytest.mark.parametrize(('args', 'fragment'), [
    ({}, "'query' is required"),
    ({'query': 'x', 'max_results': 50}, 'max_results'),
    ({'query': 'x', 'mode': 'slow'}, 'mode'),
    ({'query': 'x', 'max_results': 'five'}, 'max_results'),
    ({'__raw__': '{"query": '}, 'not valid JSON'),
])
def test_invalid_arguments_return_a_specific_error(args, fragment):
    prepared = prepare_arguments(_tool(), args)
    assert not prepared.ok
    assert fragment in prepared.error


# ─── runner integration ──────────────────────────────────────────────────


@pytest.mark.django_db
def test_invalid_arguments_are_reported_to_the_model_and_not_executed(user, fake_router):
    calls = []
    registry.register(_tool(handler=_make_handler(calls)))
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='lookup', arguments={'max_results': 3})]),
        FakeRouterScript(tool_calls=[ToolCall(id='c2', name='lookup', arguments={'query': 'llamas'})]),
        FakeRouterScript(content='Answer.'),
    ]
    conv = Conversation.objects.create(user=user, title='t')
    events = list(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='look up llamas', stream=True,
    ))

    results = [e['data'] for e in events if e['type'] == 'tool_result']
    assert results[0]['error'] is True
    assert "'query' is required" in results[0]['result']['error']
    assert results[0]['result']['hint'].startswith('Fix the arguments')
    assert results[1]['error'] is False
    assert calls == [{'query': 'llamas', 'max_results': 5}]  # only the repaired call ran
    assert events[-1]['data']['status'] == 'completed'


@pytest.mark.django_db
def test_second_invalid_call_tells_the_model_to_stop_retrying(user, fake_router):
    registry.register(_tool())
    bad = {'query': 'x', 'mode': 'slow'}
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='lookup', arguments=bad)]),
        FakeRouterScript(tool_calls=[ToolCall(id='c2', name='lookup', arguments=bad)]),
        FakeRouterScript(content='Answer.'),
    ]
    conv = Conversation.objects.create(user=user, title='t')
    events = list(AgentRunner(router=fake_router).run(
        user=user, conversation=conv, user_message='q', stream=True,
    ))
    results = [e['data']['result'] for e in events if e['type'] == 'tool_result']
    assert 'Do not call this tool again' in results[1]['hint']


# ─── tool result size ────────────────────────────────────────────────────


@override_settings(AGENTS_TOOL_RESULT_MAX_CHARS=1000)
def test_tool_result_sent_to_model_is_capped():
    content = _tool_message_content({'text': 'a' * 5000})
    assert len(content) < 1100
    assert 'truncated' in content


@override_settings(AGENTS_TOOL_RESULT_OLD_CHARS=300)
def test_older_tool_results_are_compacted_but_latest_batch_kept():
    big = json.dumps({'text': 'b' * 2000})
    messages = [
        {'role': 'user', 'content': 'q'},
        {'role': 'assistant', 'content': None, 'tool_calls': []},
        {'role': 'tool', 'content': big},
        {'role': 'assistant', 'content': None, 'tool_calls': []},
        {'role': 'tool', 'content': big},
    ]
    _compact_older_tool_results(messages, keep_from=3)
    assert len(messages[2]['content']) < 400
    assert messages[4]['content'] == big


# ─── rate-limit retry in the router ─────────────────────────────────────


class _RateLimited(Exception):
    pass


class _FlakyProvider:
    name = 'groq'

    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def is_configured(self):
        return True

    def chat(self, **kwargs):
        self.calls += 1
        if self.calls <= self.failures:
            raise _RateLimited('Error code: 429 - Rate limit reached. Please try again in 1.5s.')
        return LLMResponse(content='ok', provider='groq', model='m')


def _router_with(provider):
    router = LLMRouter(chain=['groq'])
    router._cache = {'groq': provider}
    return router


def test_rate_limit_wait_is_parsed_from_the_message():
    assert rate_limit_wait_seconds(Exception('Please try again in 1.53s.')) == pytest.approx(1.53)
    assert rate_limit_wait_seconds(Exception('try again in 2m3.5s')) == pytest.approx(123.5)
    assert rate_limit_wait_seconds(Exception('try again in 250ms')) == pytest.approx(0.25)
    assert rate_limit_wait_seconds(Exception('boom')) is None


@override_settings(AGENTS_RATE_LIMIT_MAX_WAIT_S=5)
def test_router_waits_once_on_a_short_rate_limit(monkeypatch):
    sleeps = []
    monkeypatch.setattr('agents.llm.time.sleep', sleeps.append)
    provider = _FlakyProvider(failures=1)
    res = _router_with(provider).chat(messages=[])
    assert res.content == 'ok'
    assert provider.calls == 2
    assert len(sleeps) == 1 and 1.5 <= sleeps[0] <= 2.0


@override_settings(AGENTS_RATE_LIMIT_MAX_WAIT_S=1)
def test_router_does_not_wait_when_the_requested_wait_is_long(monkeypatch):
    from agents.llm import LLMError

    sleeps = []
    monkeypatch.setattr('agents.llm.time.sleep', sleeps.append)
    provider = _FlakyProvider(failures=5)
    with pytest.raises(LLMError):
        _router_with(provider).chat(messages=[])
    assert provider.calls == 1
    assert sleeps == []
