"""Run traces and agent YAML export/import (Phase 2, step 11)."""

from __future__ import annotations

import pytest
import yaml
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from agents.llm import ToolCall
from agents.models import Agent, AgentRun, Conversation
from agents.registry import AgentTool, registry
from agents.services.runner import AgentRunner

from .conftest import FakeRouterScript

pytestmark = pytest.mark.django_db
AGENTS = '/api/agents/chat/agents/'


@pytest.fixture
def api(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


def test_run_trace_has_timings_models_taint_and_approvals(api, user, fake_router):
    registry.register(AgentTool(name='read_web', description='r', handler=lambda: {'page': 'x'},
                                parameters={'type': 'object', 'properties': {}}, reads_untrusted=True))
    registry.register(AgentTool(name='post_it', description='p', handler=lambda: 'ok',
                                parameters={'type': 'object', 'properties': {}}, side_effect='write'))
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='read_web', arguments={})]),
        FakeRouterScript(tool_calls=[ToolCall(id='c2', name='post_it', arguments={})]),
    ]
    conv = Conversation.objects.create(user=user)
    list(AgentRunner(router=fake_router).run(user=user, conversation=conv, user_message='go', stream=False))
    run = AgentRun.objects.get(conversation=conv)

    trace = api.get(f'/api/agents/chat/runs/{run.id}/').json()
    llm = [s for s in trace['steps'] if s['kind'] == 'llm']
    assert llm[0]['payload']['provider'] == 'groq' and llm[0]['payload']['model'] == 'fake-model'
    assert llm[0]['payload']['tool_names'] == ['read_web'] and 'duration_ms' in llm[0]
    assert trace['tainted'] is True and trace['taint_sources'] == ['read_web']
    assert trace['approvals'][0]['tool'] == 'post_it' and trace['approvals'][0]['status'] == 'pending'


def test_export_import_round_trip(api, user):
    agent = Agent.objects.create(user=user, name='Study Buddy', icon='📚', description='Quizzes you',
                                 system_prompt='You are patient.\nAsk one question at a time.',
                                 allowed_tools=['web_search'], suggested_prompts=['Quiz me'], temperature=0.4)
    res = api.get(f'{AGENTS}{agent.id}/export/')
    assert res.status_code == 200 and 'study-buddy.agent.yaml' in res['Content-Disposition']
    data = yaml.safe_load(res.content.decode())
    assert data['format'] == 'montlify-agent' and data['tools'] == ['web_search']

    res = api.post(f'{AGENTS}import/', {'yaml': res.content.decode()}, format='json')
    assert res.status_code == 201, res.content
    copy = Agent.objects.get(id=res.json()['id'])
    assert copy.id != agent.id and copy.user == user and not copy.is_public
    assert copy.system_prompt == agent.system_prompt and copy.temperature == 0.4 and copy.icon == '📚'


def test_import_drops_unknown_tools_and_rejects_bad_files(api):
    text = 'name: Helper\ntools: [web_search, teleport]\n'
    res = api.post(f'{AGENTS}import/', {'yaml': text}, format='json').json()
    assert res['allowed_tools'] == ['web_search'] and 'teleport' in res['warnings'][0]

    for bad in ['', 'just a string', 'name: x\ntemperature: 9', 'format: other\nname: x',
                'name: [unclosed', 'tools: [a]', '!!python/object/apply:os.system ["id"]']:
        assert api.post(f'{AGENTS}import/', {'yaml': bad}, format='json').status_code == 400, bad


def test_import_respects_agent_limit(api, user, settings):
    settings.AGENTS_MAX_AGENTS_FREE = 1
    Agent.objects.create(user=user, name='one')
    assert api.post(f'{AGENTS}import/', {'yaml': 'name: two'}, format='json').status_code == 403


def test_cannot_export_someone_elses_private_agent(api):
    other = get_user_model().objects.create_user(email='eve@example.com', password='pw12345!')
    agent = Agent.objects.create(user=other, name='Private')
    assert api.get(f'{AGENTS}{agent.id}/export/').status_code == 404
