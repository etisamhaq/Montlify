"""Tests for the web search layer and the web_search / research_topic tools."""

from __future__ import annotations

from unittest import mock

import pytest
import requests

from research import web_search as ws


class _Resp:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f'{self.status_code} error')


@pytest.fixture(autouse=True)
def _clean(settings):
    from django.core.cache import cache

    cache.clear()
    settings.WEB_SEARCH_PROVIDER = 'auto'
    settings.TAVILY_API_KEY = ''
    settings.BRAVE_SEARCH_API_KEY = ''
    settings.SERPER_API_KEY = ''
    yield
    cache.clear()


TAVILY_PAYLOAD = {'results': [
    {'title': 'A', 'url': 'https://a.example/1', 'content': 'alpha text'},
    {'title': 'A dup', 'url': 'https://a.example/1', 'content': 'dup'},
    {'title': 'B', 'url': 'https://b.example/2', 'content': 'beta <b>text</b>'},
]}
WIKI_PAYLOAD = {'query': {'search': [
    {'title': 'Solar power', 'snippet': 'Solar <span class="searchmatch">power</span> is'},
]}}


# ─── provider selection ──────────────────────────────────────────────────


def test_chain_without_keys_is_wikipedia_only():
    assert ws.provider_chain() == ['wikipedia']
    assert ws.has_full_web_search() is False


def test_chain_uses_configured_keys_and_preference(settings):
    settings.TAVILY_API_KEY = 't'
    settings.SERPER_API_KEY = 's'
    assert ws.provider_chain() == ['tavily', 'serper', 'wikipedia']
    settings.WEB_SEARCH_PROVIDER = 'serper'
    assert ws.provider_chain() == ['serper', 'tavily', 'wikipedia']


# ─── search() ────────────────────────────────────────────────────────────


def test_tavily_results_are_deduped_and_cleaned(settings):
    settings.TAVILY_API_KEY = 'tvly-test'
    with mock.patch.object(ws.requests, 'post', return_value=_Resp(TAVILY_PAYLOAD)) as post:
        results = ws.search('solar', max_results=5)

    assert [r.url for r in results] == ['https://a.example/1', 'https://b.example/2']
    assert results[1].snippet == 'beta text'
    assert results[0].provider == 'tavily'
    assert post.call_args.kwargs['headers']['Authorization'] == 'Bearer tvly-test'


def test_failing_provider_falls_back_to_wikipedia(settings):
    settings.BRAVE_SEARCH_API_KEY = 'brave'
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        if 'brave' in url:
            return _Resp({}, status=500)
        return _Resp(WIKI_PAYLOAD)

    with mock.patch.object(ws.requests, 'get', side_effect=fake_get):
        results = ws.search('solar power')

    assert len(calls) == 2
    assert results[0].provider == 'wikipedia'
    assert results[0].url == 'https://en.wikipedia.org/wiki/Solar_power'
    assert results[0].snippet == 'Solar power is'


def test_all_providers_failing_raises():
    with mock.patch.object(ws.requests, 'get', side_effect=requests.ConnectionError('down')):
        with pytest.raises(ws.WebSearchError):
            ws.search('anything')


def test_results_are_cached(settings):
    settings.SERPER_API_KEY = 'k'
    payload = {'organic': [{'title': 'S', 'link': 'https://s.example', 'snippet': 'x'}]}
    with mock.patch.object(ws.requests, 'post', return_value=_Resp(payload)) as post:
        ws.search('same query')
        ws.search('same query')
    assert post.call_count == 1


def test_empty_query_returns_nothing():
    assert ws.search('   ') == []


# ─── agent tools ─────────────────────────────────────────────────────────


def _results(n):
    return [
        ws.SearchResult(title=f'T{i}', url=f'https://s{i}.example', snippet=f'snippet {i}',
                        provider='tavily')
        for i in range(1, n + 1)
    ]


def test_web_search_tool_shape():
    from agents.tool_bindings import web_search

    with mock.patch('research.web_search.search', return_value=_results(2)):
        out = web_search('query', max_results=2)

    assert out['provider'] == 'tavily'
    assert out['results'][0] == {'title': 'T1', 'url': 'https://s1.example', 'snippet': 'snippet 1'}


def test_web_search_tool_reports_errors_instead_of_raising():
    from agents.tool_bindings import web_search

    with mock.patch('research.web_search.search', side_effect=ws.WebSearchError('boom')):
        out = web_search('query')
    assert out['results'] == [] and 'boom' in out['error']


def test_research_topic_cites_real_sources():
    from agents import tool_bindings

    fake_ai = mock.Mock()
    fake_ai._generate_completion.return_value = (
        '```json\n{"summary": "Solar is growing [1].", "key_points": ["Cheap [2]"]}\n```'
    )
    with mock.patch('research.web_search.search', return_value=_results(6)), \
         mock.patch('research.scraping_service.WebScrapingService.extract_text',
                    side_effect=lambda url: {'content': f'full page text for {url} ' * 5}), \
         mock.patch.object(tool_bindings, '_ai', return_value=fake_ai):
        out = tool_bindings.research_topic('solar energy', depth='standard')

    assert out['summary'] == 'Solar is growing [1].'
    assert out['key_points'] == ['Cheap [2]']
    assert [s['id'] for s in out['sources']] == [1, 2, 3, 4, 5, 6]
    assert out['sources'][0]['url'] == 'https://s1.example'
    prompt = fake_ai._generate_completion.call_args.args[0][1]['content']
    assert 'full page text for https://s1.example' in prompt   # opened page
    assert 'snippet 6' in prompt                                # snippet-only source


def test_research_topic_without_sources_does_not_fabricate():
    from agents import tool_bindings

    fake_ai = mock.Mock()
    with mock.patch('research.web_search.search', return_value=[]), \
         mock.patch.object(tool_bindings, '_ai', return_value=fake_ai):
        out = tool_bindings.research_topic('obscure thing')

    assert out['sources'] == [] and out['summary'] == ''
    assert 'No web sources' in out['note']
    fake_ai._generate_completion.assert_not_called()


def test_tools_are_registered():
    from agents.registry import registry
    from agents import tool_bindings  # noqa: F401

    assert registry.get('web_search').is_premium is False
    assert registry.get('research_topic').is_premium is True


def test_wikipedia_only_logs_a_warning_once(monkeypatch, caplog):
    monkeypatch.setattr(ws, '_warned_wikipedia_only', False)
    monkeypatch.setattr(ws, '_search_wikipedia', lambda q, n: [])
    monkeypatch.setitem(ws._PROVIDERS, 'wikipedia', (None, lambda q, n: []))
    with caplog.at_level('WARNING', logger='research.web_search'):
        ws.search('first query')
        ws.search('second query')
    warnings = [r for r in caplog.records if 'Wikipedia only' in r.getMessage()]
    assert len(warnings) == 1
    assert 'TAVILY_API_KEY' in warnings[0].getMessage()


def test_no_warning_when_a_real_provider_is_set(settings, monkeypatch, caplog):
    settings.TAVILY_API_KEY = 'k'
    monkeypatch.setattr(ws, '_warned_wikipedia_only', False)
    monkeypatch.setitem(ws._PROVIDERS, 'tavily', ('TAVILY_API_KEY', lambda q, n: []))
    with caplog.at_level('WARNING', logger='research.web_search'):
        ws.search('a query')
    assert not [r for r in caplog.records if 'Wikipedia only' in r.getMessage()]
