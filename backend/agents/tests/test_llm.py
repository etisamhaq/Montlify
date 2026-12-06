"""Tests for the multi-provider router and cost estimation."""

from __future__ import annotations

from decimal import Decimal

from django.test import override_settings

from agents import llm as llm_module
from agents.llm import LLMError, LLMResponse, LLMRouter, estimate_cost_usd


class _StubProvider:
    """Minimal stand-in implementing the provider interface."""

    def __init__(self, *, name='stub', configured=True, raises=None, response=None):
        self.name = name
        self._configured = configured
        self._raises = raises
        self._response = response or LLMResponse(content='ok', provider=name, model='m')

    def is_configured(self):
        return self._configured

    def chat(self, **kwargs):
        if self._raises:
            raise self._raises
        return self._response

    def stream_chat(self, **kwargs):
        # Minimal compliance — converted into events.
        if self._raises:
            raise self._raises
        from agents.llm import LLMStreamEvent
        yield LLMStreamEvent(type='delta', delta=self._response.content)
        yield LLMStreamEvent(type='done', finish_reason='stop')


def test_estimate_cost_usd_uses_table():
    cost = estimate_cost_usd('groq', 'openai/gpt-oss-120b', 1000, 1000)
    # Expect (0.0004 + 0.0008)
    assert cost == Decimal('0.0004') + Decimal('0.0008')


def test_estimate_cost_usd_falls_back_to_default():
    cost = estimate_cost_usd('groq', 'never-heard-of-this-model', 1000, 1000)
    assert cost > Decimal('0')


def test_router_falls_back_to_next_provider(monkeypatch):
    primary = _StubProvider(name='groq', raises=RuntimeError('boom'))
    secondary = _StubProvider(name='openai', response=LLMResponse(content='2nd ok', provider='openai', model='gpt'))
    router = LLMRouter(chain=['groq', 'openai'])
    router._cache = {'groq': primary, 'openai': secondary}
    monkeypatch.setattr(router, '_provider', lambda name: router._cache[name])
    res = router.chat(messages=[{'role': 'user', 'content': 'hi'}])
    assert res.content == '2nd ok'
    assert res.provider == 'openai'


def test_router_raises_when_all_fail(monkeypatch):
    primary = _StubProvider(name='groq', raises=RuntimeError('boom'))
    router = LLMRouter(chain=['groq'])
    router._cache = {'groq': primary}
    monkeypatch.setattr(router, '_provider', lambda name: primary)
    import pytest
    with pytest.raises(LLMError):
        router.chat(messages=[{'role': 'user', 'content': 'hi'}])


# ─── OpenRouter fallback ─────────────────────────────────────────────────


class _FakeCompletions:
    def __init__(self, completion):
        self.completion = completion
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.completion


def _completion(*, content='hi', model='served/model:free', tool_calls=None):
    from types import SimpleNamespace as NS
    msg = NS(content=content, tool_calls=tool_calls)
    return NS(choices=[NS(message=msg, finish_reason='stop')], model=model,
              usage=NS(prompt_tokens=11, completion_tokens=4))


@override_settings(OPENROUTER_API_KEY='k', OPENROUTER_MODEL='primary/model:free',
                   OPENROUTER_FALLBACK_MODELS=['backup/model:free', 'openrouter/free'])
def test_openrouter_sends_model_list_and_reports_served_model():
    from types import SimpleNamespace as NS
    provider = llm_module.OpenRouterProvider()
    fake = _FakeCompletions(_completion(model='backup/model:free'))
    provider._client = NS(chat=NS(completions=fake))

    res = provider.chat(messages=[{'role': 'user', 'content': 'hi'}],
                        tools=[{'type': 'function', 'function': {'name': 't', 'parameters': {}}}])
    sent = fake.calls[0]
    assert sent['model'] == 'primary/model:free'
    assert sent['extra_body'] == {'models': ['primary/model:free', 'backup/model:free', 'openrouter/free']}
    assert sent['tool_choice'] == 'auto'
    assert res.provider == 'openrouter'
    assert res.model == 'backup/model:free'  # the model that actually answered
    assert res.cost_usd == Decimal('0')       # free models


@override_settings(OPENROUTER_API_KEY='')
def test_openrouter_is_skipped_without_a_key():
    assert llm_module.OpenRouterProvider().is_configured() is False


def test_configured_chain_marks_providers_that_have_a_fallback(monkeypatch):
    groq = _StubProvider(name='groq')
    openrouter = _StubProvider(name='openrouter')
    missing = _StubProvider(name='openai', configured=False)
    router = LLMRouter(chain=['groq', 'openrouter', 'openai'])
    monkeypatch.setattr(router, '_provider', lambda name: {'groq': groq, 'openrouter': openrouter, 'openai': missing}[name])
    chain = router.configured_chain()
    assert [p.name for p in chain] == ['groq', 'openrouter']
    assert groq.has_fallback is True
    assert openrouter.has_fallback is False  # last configured provider keeps its retries


def test_groq_fails_fast_only_when_a_fallback_exists():
    calls = []

    class Client:
        def with_options(self, **kw):
            calls.append(kw)
            return 'no-retry-client'

    provider = llm_module.GroqProvider.__new__(llm_module.GroqProvider)
    provider.has_fallback = False
    assert provider._client_for_call(Client()) != 'no-retry-client'
    provider.has_fallback = True
    assert provider._client_for_call(Client()) == 'no-retry-client'
    assert calls == [{'max_retries': 0}]


def test_stream_falls_back_from_groq_to_openrouter(monkeypatch):
    groq = _StubProvider(name='groq', raises=RuntimeError('rate_limit_exceeded'))
    openrouter = _StubProvider(name='openrouter',
                               response=LLMResponse(content='from openrouter', provider='openrouter', model='m:free'))
    router = LLMRouter(chain=['groq', 'openrouter'])
    monkeypatch.setattr(router, '_provider', lambda name: {'groq': groq, 'openrouter': openrouter}[name])
    events = list(router.stream_chat(messages=[{'role': 'user', 'content': 'hi'}]))
    assert [e.delta for e in events if e.type == 'delta'] == ['from openrouter']
