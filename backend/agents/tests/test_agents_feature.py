"""Tests for the consumer Agent feature: CRUD, starters, quota, and the
agent-driven runner (persona + tool filtering)."""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from agents.models import Agent, AgentRun, Conversation
from agents.registry import AgentTool, registry
from agents.llm import ToolCall

from .conftest import FakeRouterScript


@pytest.fixture
def api(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


# ─── Agent CRUD + starters ──────────────────────────────────────────────────


@pytest.mark.django_db
def test_listing_agents_seeds_public_starters(api):
    assert Agent.objects.filter(is_public=True).count() == 0
    resp = api.get('/api/agents/chat/agents/')
    assert resp.status_code == 200
    data = resp.json()
    results = data['results'] if isinstance(data, dict) else data
    names = {a['name'] for a in results}
    assert 'Writing Assistant' in names
    # Starters are public and not owned by the caller.
    starters = [a for a in results if a['is_public']]
    assert starters and all(a['is_owner'] is False for a in starters)


@pytest.mark.django_db
def test_create_update_delete_own_agent(api):
    create = api.post('/api/agents/chat/agents/', {
        'name': 'Blog Writer',
        'description': 'Writes blog posts',
        'system_prompt': 'You write punchy blog posts.',
        'allowed_tools': ['paraphrase_text'],
        'temperature': 0.4,
        'icon': '📝',
    }, format='json')
    assert create.status_code == 201, create.content
    agent = create.json()
    assert agent['is_owner'] is True
    assert agent['is_public'] is False
    assert agent['allowed_tools'] == ['paraphrase_text']

    # Update
    upd = api.patch(f"/api/agents/chat/agents/{agent['id']}/",
                    {'name': 'Blog Writer Pro'}, format='json')
    assert upd.status_code == 200
    assert upd.json()['name'] == 'Blog Writer Pro'

    # Delete
    dele = api.delete(f"/api/agents/chat/agents/{agent['id']}/")
    assert dele.status_code == 204
    assert not Agent.objects.filter(id=agent['id']).exists()


@pytest.mark.django_db
def test_cannot_edit_public_starter(api):
    api.get('/api/agents/chat/agents/')  # seed starters
    starter = Agent.objects.filter(is_public=True).first()
    resp = api.patch(f'/api/agents/chat/agents/{starter.id}/',
                     {'name': 'Hijacked'}, format='json')
    assert resp.status_code == 403
    starter.refresh_from_db()
    assert starter.name != 'Hijacked'


@pytest.mark.django_db
def test_temperature_validation(api):
    resp = api.post('/api/agents/chat/agents/',
                    {'name': 'Bad', 'temperature': 9}, format='json')
    assert resp.status_code == 400


# ─── Daily quota ────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_agent_creation_cap(api, settings):
    settings.AGENTS_MAX_AGENTS_FREE = 2
    for i in range(2):
        r = api.post('/api/agents/chat/agents/', {'name': f'Agent {i}'}, format='json')
        assert r.status_code == 201, r.content
    r = api.post('/api/agents/chat/agents/', {'name': 'Too many'}, format='json')
    assert r.status_code == 403
    assert 'limit of 2 agents' in r.json().get('detail', '')


@pytest.mark.django_db
def test_usage_endpoint(api, user, settings):
    settings.AGENTS_FREE_TIER_DAILY_LIMIT = 50
    settings.AGENTS_MAX_AGENTS_FREE = 20
    conv = Conversation.objects.create(user=user)
    AgentRun.objects.create(user=user, conversation=conv, status='completed')
    r = api.get('/api/agents/chat/usage/')
    assert r.status_code == 200
    d = r.json()
    assert d['daily_run_limit'] == 50
    assert d['daily_run_used'] == 1
    assert d['daily_run_remaining'] == 49
    assert d['agents_limit'] == 20
    assert d['is_pro'] is False


@pytest.mark.django_db
def test_daily_quota_blocks_stream(api, user, settings):
    settings.AGENTS_FREE_TIER_DAILY_LIMIT = 2
    for _ in range(2):
        conv = Conversation.objects.create(user=user)
        AgentRun.objects.create(user=user, conversation=conv, status='completed')
    resp = api.post('/api/agents/chat/stream/', {'message': 'hi'}, format='json')
    assert resp.status_code == 429


# ─── Agent-driven runner: persona + tool filtering ──────────────────────────


@pytest.mark.django_db
def test_runner_applies_agent_persona_and_tool_filter(user, fake_router):
    # Register two tools; the agent will only allow one.
    def _noop(**kwargs):
        return {'ok': True}

    registry.register(AgentTool(
        name='tool_allowed', description='allowed', parameters={'type': 'object', 'properties': {}},
        handler=_noop, category='test'))
    registry.register(AgentTool(
        name='tool_blocked', description='blocked', parameters={'type': 'object', 'properties': {}},
        handler=_noop, category='test'))

    from agents.services.runner import AgentRunner

    conv = Conversation.objects.create(user=user)
    fake_router.script = [FakeRouterScript(content='Done.', finish_reason='stop')]

    runner = AgentRunner(router=fake_router)
    events = list(runner.run(
        user=user,
        conversation=conv,
        user_message='hello',
        system_prompt='You are a very specific test persona.',
        allowed_tool_names=['tool_allowed'],
        temperature=0.3,
        stream=True,
    ))

    # Terminal event is a successful 'done'.
    assert events[-1]['type'] == 'done'
    assert events[-1]['data']['status'] == 'completed'

    call = fake_router.seen_calls[0]
    # Persona applied as the system message.
    assert call['messages'][0]['role'] == 'system'
    assert call['messages'][0]['content'] == 'You are a very specific test persona.'
    # Temperature threaded through.
    assert call['temperature'] == 0.3
    # Only the allowed tool is exposed to the model.
    tool_names = {t['function']['name'] for t in (call['tools'] or [])}
    # The agent's own selection, plus the personal (core) tools every agent gets.
    core = {t.name for t in registry.all() if t.core and t.is_available_for(user)}
    assert tool_names == {'tool_allowed'} | core
    assert 'tool_blocked' not in tool_names


@pytest.mark.django_db
def test_stream_endpoint_accepts_event_stream_header(api, fake_router):
    """The SSE endpoint must satisfy an ``Accept: text/event-stream`` request
    (regression: DRF returned 406 because the view only had JSONRenderer)."""
    fake_router.script = [FakeRouterScript(content='Hi there', finish_reason='stop')]
    resp = api.post(
        '/api/agents/chat/stream/',
        {'message': 'hello'},
        format='json',
        HTTP_ACCEPT='text/event-stream',
    )
    assert resp.status_code == 200, getattr(resp, 'data', resp)
    assert resp['content-type'].startswith('text/event-stream')
    body = b''.join(resp.streaming_content).decode()
    # Backend framing: `event: <type>\ndata: <json>`
    assert 'event:' in body and 'data:' in body


@pytest.mark.django_db
def test_tools_execute_through_mcp_and_emit_stage_events(user, fake_router):
    """Tools registered in the registry are exposed via the in-process FastMCP
    server, executed through the in-memory MCP client, and the runner emits the
    visual-flow stage events."""
    from agents.services.mcp_bridge import call_tool, list_tool_specs
    from agents.services.runner import AgentRunner

    def echo_tool(text: str) -> str:
        return f'echo: {text}'

    registry.register(AgentTool(
        name='echo_tool', description='Echo the input text back.',
        parameters={'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']},
        handler=echo_tool, category='test'))

    # The MCP server exposes the tool and executes it via a real MCP round-trip.
    specs = list_tool_specs()
    assert any(s['name'] == 'echo_tool' for s in specs)
    assert call_tool('echo_tool', {'text': 'hi'}) == 'echo: hi'

    # Runner: model calls the tool, then answers. Verify stage events + result.
    conv = Conversation.objects.create(user=user)
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='echo_tool', arguments={'text': 'hi'})]),
        FakeRouterScript(content='All done.'),
    ]
    runner = AgentRunner(router=fake_router)
    events = list(runner.run(
        user=user, conversation=conv, user_message='echo hi please',
        allowed_tool_names=['echo_tool'], stream=True,
    ))

    stages = [e['data'].get('stage') for e in events if e['type'] == 'stage']
    assert 'start' in stages and 'tool' in stages and 'responding' in stages

    start = next(e for e in events if e['type'] == 'stage' and e['data'].get('stage') == 'start')
    assert 'echo_tool' in start['data']['available_tools']

    results = [e for e in events if e['type'] == 'tool_result']
    assert results and results[0]['data']['name'] == 'echo_tool'
    assert results[0]['data']['error'] is False
    assert 'echo: hi' in str(results[0]['data']['result'])


@pytest.mark.django_db
def test_rate_limit_error_is_humanized(user, fake_router):
    """A raw Groq 429 becomes a friendly, actionable message (no raw detail)."""
    from agents.services.runner import AgentRunner

    conv = Conversation.objects.create(user=user)
    fake_router.script = [FakeRouterScript(
        error='Error code: 429 - rate limit reached for model on tokens per day '
              '(TPD): Limit 100000, Used 99624. Please try again in 21m19s.'
    )]
    runner = AgentRunner(router=fake_router)
    events = list(runner.run(user=user, conversation=conv, user_message='hi', stream=True))

    err = next(e for e in events if e['type'] == 'error')
    assert err['data']['code'] == 'rate_limit'
    assert 'rate-limited' in err['data']['message'].lower()
    assert '429' not in err['data']['message']  # raw detail is hidden from users
    assert events[-1]['type'] == 'done' and events[-1]['data']['status'] == 'failed'


@pytest.mark.django_db
def test_runner_streaming_captures_usage_and_provider(user, fake_router):
    from agents.services.runner import AgentRunner

    conv = Conversation.objects.create(user=user)
    fake_router.script = [FakeRouterScript(
        content='Hi there', prompt_tokens=42, completion_tokens=7)]

    runner = AgentRunner(router=fake_router)
    list(runner.run(user=user, conversation=conv, user_message='hello', stream=True))

    run = AgentRun.objects.filter(user=user).latest('started_at')
    assert run.total_prompt_tokens == 42
    assert run.total_completion_tokens == 7
