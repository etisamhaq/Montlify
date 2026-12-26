"""Usage metering (tools) and the admin usage & cost dashboard API."""
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APIClient

from tools import usage_meter
from tools.models import Tool, ToolUsage

User = get_user_model()
URL = '/api/auth/admin/usage/'
PASSWORD = 'Str0ng!Passw0rd'


def fake_completion(text='Rewritten text.', prompt=1000, completion=500,
                    model='llama-3.3-70b-versatile'):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=prompt, completion_tokens=completion),
        model=model,
    )


# llama-3.3-70b-versatile: $0.00059 / 1K in, $0.00079 / 1K out
EXPECTED_COST = Decimal('1000') * Decimal('0.00059') / 1000 + Decimal('500') * Decimal('0.00079') / 1000


# ── usage_meter ───────────────────────────────────────────────────────────

def test_meter_is_noop_outside_a_request():
    usage_meter._meter.set(None)
    usage_meter.record_completion('groq', 'x', fake_completion())
    assert usage_meter.current() is None


def test_meter_accumulates_tokens_cost_and_models():
    meter = usage_meter.reset()
    usage_meter.record_completion('groq', 'fallback', fake_completion())
    usage_meter.record_completion('groq', 'fallback', fake_completion(prompt=10, completion=0,
                                                                      model='llama-3.1-8b-instant'))
    usage_meter.record_completion('groq', 'fallback', SimpleNamespace())  # no usage -> ignored
    assert (meter.prompt_tokens, meter.completion_tokens, meter.calls) == (1010, 500, 2)
    assert meter.total_tokens == 1510
    assert meter.cost_usd == EXPECTED_COST + Decimal('10') * Decimal('0.00005') / 1000
    assert meter.model == 'llama-3.3-70b-versatile,llama-3.1-8b-instant'


# ── Tool endpoint writes real usage ──────────────────────────────────────

@pytest.fixture
def groq_stub(settings):
    """Route AIService's Groq calls to a fake client."""
    settings.GROQ_API_KEY = 'test-key'
    client = mock.Mock()
    client.chat.completions.create.return_value = fake_completion()
    pool = mock.Mock()
    pool.execute_with_retry.side_effect = lambda fn: fn(client)
    with mock.patch('tools.ai_service.get_client_pool', return_value=pool):
        yield client


@pytest.mark.django_db
def test_tool_run_records_real_tokens_model_and_cost(auth_client, tool, groq_stub):
    resp = auth_client.post('/api/tools/paraphrase/', {'text': 'Make this sentence better please.',
                                                     'mode': 'standard'}, format='json')
    assert resp.status_code == 200, resp.content
    usage = ToolUsage.objects.get()
    assert usage.metered is True
    assert usage.model == 'llama-3.3-70b-versatile'
    assert (usage.prompt_tokens, usage.completion_tokens, usage.tokens_used) == (1000, 500, 1500)
    assert usage.cost_usd == EXPECTED_COST.quantize(Decimal('0.000001'))


@pytest.mark.django_db
def test_failed_tool_run_is_metered_with_zero_cost(auth_client, tool, groq_stub):
    groq_stub.chat.completions.create.side_effect = RuntimeError('boom')
    resp = auth_client.post('/api/tools/paraphrase/', {'text': 'Make this sentence better please.',
                                                     'mode': 'standard'}, format='json')
    assert resp.status_code >= 400
    usage = ToolUsage.objects.get()
    assert usage.metered is True and usage.error_message
    assert usage.cost_usd == 0 and usage.tokens_used == 0


@pytest.mark.django_db
def test_meter_does_not_leak_between_requests(auth_client, tool, groq_stub):
    body = {'text': 'Make this sentence better please.', 'mode': 'standard'}
    auth_client.post('/api/tools/paraphrase/', body, format='json')
    auth_client.post('/api/tools/paraphrase/', body, format='json')
    assert list(ToolUsage.objects.values_list('tokens_used', flat=True)) == [1500, 1500]


# ── Dashboard API: access control ────────────────────────────────────────

def _user(email, roles=(), **extra):
    u = User.objects.create_user(email=email, password=PASSWORD, **extra)
    for r in roles:
        u.groups.add(Group.objects.get(name=r))
    return u


def _client(user=None):
    c = APIClient()
    if user:
        c.force_authenticate(user)
    return c


@pytest.mark.django_db
def test_access_rules():
    assert _client().get(URL).status_code == 401
    assert _client(_user('plain@example.com')).get(URL).status_code == 403
    assert _client(_user('mod@example.com', ['moderator'])).get(URL).status_code == 403
    assert _client(_user('support@example.com', ['support'])).get(URL).status_code == 403
    assert _client(_user('ops@example.com', ['admin'])).get(URL).status_code == 200
    root = User.objects.create_superuser(email='root@example.com', password=PASSWORD)
    assert _client(root).get(URL).status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize('days', ['0', '366', 'abc', '-5'])
def test_days_validation(days):
    admin = User.objects.create_superuser(email='root@example.com', password=PASSWORD)
    assert _client(admin).get(URL, {'days': days}).status_code == 400


# ── Dashboard API: numbers ───────────────────────────────────────────────

def _usage(user, tool, *, days_ago=0, metered=True, tokens=0, prompt=0, completion=0,
           cost='0', error='', model='llama-3.3-70b-versatile'):
    row = ToolUsage.objects.create(
        user=user, tool=tool, input_data={}, output_data={}, processing_time=1.5,
        metered=metered, model=model if metered else '', tokens_used=tokens,
        prompt_tokens=prompt, completion_tokens=completion, cost_usd=Decimal(cost),
        error_message=error,
    )
    ToolUsage.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(days=days_ago))
    return row


def _agent_run(user, *, days_ago=0, prompt=0, completion=0, cost='0', status='completed',
               provider='groq', model='openai/gpt-oss-120b'):
    from agents.models import AgentRun, Conversation

    conv = Conversation.objects.create(user=user, title='t')
    run = AgentRun.objects.create(user=user, conversation=conv, status=status, provider=provider,
                                  model=model, total_prompt_tokens=prompt,
                                  total_completion_tokens=completion, total_cost_usd=Decimal(cost))
    AgentRun.objects.filter(pk=run.pk).update(started_at=timezone.now() - timedelta(days=days_ago))
    return run


@pytest.fixture
def dataset(db):
    para = Tool.objects.create(name='Paraphraser', slug='paraphrase', description='d',
                               category='writing', icon='e')
    essay = Tool.objects.create(name='Essay Writer', slug='essay-writer', description='d',
                                category='writing', icon='e')
    alice = _user('alice@example.com')
    bob = _user('bob@example.com')
    carol = _user('carol@example.com')  # no usage at all

    _usage(alice, para, tokens=1500, prompt=1000, completion=500, cost='0.001000')
    _usage(alice, para, tokens=0, cost='0', error='AI service error')
    _usage(alice, essay, days_ago=2, tokens=3000, prompt=2000, completion=1000, cost='0.004000')
    _usage(bob, para, days_ago=1, metered=False, tokens=4000)  # legacy: 4000 chars ~ 1000 tokens
    _usage(bob, essay, days_ago=40, tokens=9999, cost='9.000000')  # outside 30-day window

    _agent_run(bob, prompt=800, completion=200, cost='0.010000')
    _agent_run(bob, days_ago=3, prompt=100, completion=0, cost='0.000500', status='failed')
    _agent_run(alice, days_ago=60, prompt=1, completion=1, cost='5.000000')  # outside window

    admin = User.objects.create_superuser(email='root@example.com', password=PASSWORD)
    return SimpleNamespace(para=para, essay=essay, alice=alice, bob=bob, carol=carol, admin=admin)


def _legacy_cost(chars):
    from accounts.usage_analytics import _legacy_cost
    return round(float(_legacy_cost(chars)), 6)


@pytest.mark.django_db
def test_summary_totals(dataset):
    data = _client(dataset.admin).get(URL, {'days': 30}).json()
    s = data['summary']
    legacy = _legacy_cost(4000)
    assert data['days'] == 30
    assert s['total_users'] == 4 and s['new_users'] == 4
    assert s['active_users'] == 2
    assert (s['tool_runs'], s['tool_errors']) == (4, 1)
    assert (s['agent_runs'], s['agent_failures']) == (2, 1)
    assert s['tokens'] == 1500 + 3000 + 1000 + 1000 + 100
    assert s['unmetered_tool_runs'] == 1
    assert s['estimated_cost_usd'] == legacy
    assert s['tool_cost_usd'] == pytest.approx(0.005 + legacy)
    assert s['agent_cost_usd'] == pytest.approx(0.0105)
    assert s['total_cost_usd'] == pytest.approx(0.0155 + legacy)


@pytest.mark.django_db
def test_by_tool_by_model_and_daily(dataset):
    data = _client(dataset.admin).get(URL, {'days': 30}).json()

    tools = {t['slug']: t for t in data['tools']}
    assert set(tools) == {'paraphrase', 'essay-writer'}
    assert data['tools'][0]['slug'] == 'essay-writer'  # most expensive first
    assert tools['paraphrase'] | {'cost_usd': None} == {
        'name': 'Paraphraser', 'slug': 'paraphrase', 'runs': 3, 'users': 2, 'errors': 1,
        'tokens': 1500 + 1000, 'cost_usd': None, 'estimated': True, 'avg_seconds': 1.5,
    }
    assert tools['paraphrase']['cost_usd'] == pytest.approx(0.001 + _legacy_cost(4000))
    assert tools['essay-writer']['estimated'] is False

    assert data['agent_models'] == [{
        'provider': 'groq', 'model': 'openai/gpt-oss-120b', 'runs': 2, 'failed': 1,
        'prompt_tokens': 900, 'completion_tokens': 200, 'cost_usd': 0.0105,
    }]

    daily = data['daily']
    assert len(daily) == 31
    assert sum(d['tool_runs'] for d in daily) == 4
    assert sum(d['agent_runs'] for d in daily) == 2
    assert sum(d['cost_usd'] for d in daily) == pytest.approx(data['summary']['total_cost_usd'])
    assert daily[-1]['date'] == timezone.now().date().isoformat()


@pytest.mark.django_db
def test_by_user(dataset):
    data = _client(dataset.admin).get(URL, {'days': 30}).json()
    users = {u['email']: u for u in data['users']}
    assert set(users) == {'alice@example.com', 'bob@example.com'}  # carol has no usage
    assert data['users'][0]['email'] == 'bob@example.com'  # bob costs more (agent runs)

    bob = users['bob@example.com']
    assert (bob['tool_runs'], bob['agent_runs'], bob['tokens']) == (1, 2, 1000 + 1100)
    assert bob['estimated'] is True and bob['top_tool'] == 'Paraphraser'
    assert bob['plan'] == 'free'

    alice = users['alice@example.com']
    assert (alice['tool_runs'], alice['agent_runs'], alice['tokens']) == (3, 0, 4500)
    assert alice['cost_usd'] == pytest.approx(0.005)
    assert alice['estimated'] is False and alice['top_tool'] == 'Paraphraser'
    assert alice['last_active'] is not None


@pytest.mark.django_db
def test_longer_window_includes_older_rows(dataset):
    data = _client(dataset.admin).get(URL, {'days': 90}).json()
    assert data['summary']['tool_runs'] == 5
    assert data['summary']['agent_runs'] == 3
    assert len(data['daily']) == 91


@pytest.mark.django_db
def test_empty_database_returns_zeros():
    admin = User.objects.create_superuser(email='root@example.com', password=PASSWORD)
    data = _client(admin).get(URL, {'days': 7}).json()
    assert data['summary']['tool_runs'] == 0 and data['summary']['total_cost_usd'] == 0
    assert data['tools'] == [] and data['users'] == [] and data['agent_models'] == []
    assert len(data['daily']) == 8


@pytest.mark.django_db
def test_tool_call_refused_when_monthly_budget_is_used_up(auth_client, user, tool, settings):
    """#21: tools share the monthly AI budget with agents."""
    from django.core.cache import cache

    settings.AI_FREE_MONTHLY_BUDGET_USD = 0.01
    cache.clear()
    ToolUsage.objects.create(user=user, tool=tool, input_data={}, cost_usd=Decimal('0.02'))
    resp = auth_client.post('/api/tools/paraphrase/', {'text': 'Make this better.', 'mode': 'standard'},
                            format='json')
    assert resp.status_code == 429
    assert resp.json()['code'] == 'budget_exceeded'
    cache.clear()
