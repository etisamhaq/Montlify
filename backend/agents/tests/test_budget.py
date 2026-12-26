"""Spend limits (#21): monthly budgets, per-run caps and the daily circuit breaker."""

from __future__ import annotations

import json
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient

from accounts.budget import BudgetExceeded, budget_status, check_budget, monthly_spend_usd
from agents.llm import ToolCall
from agents.models import AgentRun, Conversation
from agents.registry import AgentTool, registry
from agents.services.runner import AgentRunner

from .conftest import FakeRouterScript

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def _spend(user, amount):
    conv = Conversation.objects.create(user=user, title='past')
    return AgentRun.objects.create(
        user=user, conversation=conv, status='completed', total_cost_usd=Decimal(amount),
    )


def _tool_usage(user, amount):
    from tools.models import Tool, ToolUsage

    tool, _ = Tool.objects.get_or_create(
        slug='budget-test-tool', defaults={'name': 'Budget test', 'description': 'x', 'category': 'writing'},
    )
    return ToolUsage.objects.create(user=user, tool=tool, input_data={}, cost_usd=Decimal(amount))


# ─── monthly budget ──────────────────────────────────────────────────────


@override_settings(AI_FREE_MONTHLY_BUDGET_USD=1.0)
def test_monthly_spend_counts_agents_and_tools(user):
    _spend(user, '0.40')
    _tool_usage(user, '0.15')
    assert monthly_spend_usd(user, use_cache=False) == Decimal('0.55')
    status = budget_status(user, use_cache=False)
    assert status['monthly_budget_usd'] == '1.0'
    assert status['budget_exceeded'] is False
    check_budget(user)  # under budget: no error


@override_settings(AI_FREE_MONTHLY_BUDGET_USD=0.5)
def test_over_budget_raises_a_clear_error(user):
    _spend(user, '0.50')
    with pytest.raises(BudgetExceeded) as exc:
        check_budget(user)
    assert exc.value.status_code == 429
    assert exc.value.detail['code'] == 'budget_exceeded'
    assert 'Upgrade to Pro' in str(exc.value.detail['detail'])


@override_settings(AI_FREE_MONTHLY_BUDGET_USD=0.5, AI_PRO_MONTHLY_BUDGET_USD=5.0)
def test_pro_users_get_the_pro_budget(pro_user):
    _spend(pro_user, '0.60')
    check_budget(pro_user)
    assert budget_status(pro_user)['monthly_budget_usd'] == '5.0'


@override_settings(AI_FREE_MONTHLY_BUDGET_USD=0.01)
def test_staff_with_bypass_have_no_budget(user):
    from accounts.rbac import perm

    _spend(user, '5.00')
    user.has_perm = lambda p, obj=None: p == perm('bypass_plan_limits')
    check_budget(user)
    assert budget_status(user)['monthly_budget_usd'] is None


@override_settings(AI_FREE_MONTHLY_BUDGET_USD=0.5)
def test_chat_endpoint_refuses_when_over_budget(user):
    _spend(user, '0.75')
    client = APIClient()
    client.force_authenticate(user)
    res = client.post('/api/agents/chat/stream/', {'message': 'hi'}, format='json')
    assert res.status_code == 429
    assert json.loads(res.content)['code'] == 'budget_exceeded'


@override_settings(AI_FREE_MONTHLY_BUDGET_USD=0.5)
def test_usage_endpoint_reports_the_budget(user):
    _spend(user, '0.20')
    client = APIClient()
    client.force_authenticate(user)
    data = client.get('/api/agents/chat/usage/').json()
    assert data['monthly_budget_usd'] == '0.5'
    assert data['monthly_spend_usd'] == '0.200000'
    assert data['monthly_budget_remaining_usd'] == '0.300000'


def test_failed_and_no_answer_runs_do_not_use_the_daily_limit(user):
    from agents.chat_views import _daily_run_count

    conv = Conversation.objects.create(user=user, title='t')
    for status in ('completed', 'failed', 'no_answer', 'cancelled'):
        AgentRun.objects.create(user=user, conversation=conv, status=status)
    assert _daily_run_count(user) == 2


# ─── per-run caps inside the runner ─────────────────────────────────────


def _register_search():
    registry.clear()  # only this tool, so prompt estimates stay small

    def search(query: str) -> dict:
        return {'results': [query] * 5}

    registry.register(AgentTool(
        name='search', description='Search', handler=search,
        parameters={'type': 'object', 'properties': {'query': {'type': 'string'}}, 'required': ['query']},
    ))


def _run(user, router, **kwargs):
    conv = Conversation.objects.create(user=user, title='t')
    events = list(AgentRunner(router=router, **kwargs).run(
        user=user, conversation=conv, user_message='research llamas', stream=True,
    ))
    return events, AgentRun.objects.get(conversation=conv)


@override_settings(AGENTS_RUN_MAX_TOKENS=4000)
def test_run_token_cap_asks_for_the_final_answer(user, fake_router):
    _register_search()
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='search', arguments={'query': 'a'})],
                         prompt_tokens=2000, completion_tokens=100),
        FakeRouterScript(content='Final answer from what I found.'),
    ]
    events, run = _run(user, fake_router)

    second = fake_router.seen_calls[1]
    assert second['tools'] is None  # no more tools
    assert second['max_tokens'] == 1024
    assert events[-1]['data']['status'] == 'completed'
    assert run.final_output == 'Final answer from what I found.'


@override_settings(AGENTS_RUN_MAX_TOKENS=1000)
def test_run_stops_when_even_a_final_answer_would_cross_the_cap(user, fake_router):
    _register_search()
    fake_router.script = [FakeRouterScript(content='never sent')]
    events, run = _run(user, fake_router)

    assert fake_router.seen_calls == []
    assert run.status == 'budget_exceeded'
    error = next(e for e in events if e['type'] == 'error')
    assert error['data']['code'] == 'budget_exceeded'
    assert events[-1]['data']['status'] == 'budget_exceeded'


@override_settings(AI_FREE_MONTHLY_BUDGET_USD=0.01)
def test_monthly_budget_stops_a_run_part_way(user, fake_router):
    _register_search()
    _spend(user, '0.009')
    fake_router.script = [
        FakeRouterScript(tool_calls=[ToolCall(id='c1', name='search', arguments={'query': 'a'})],
                         prompt_tokens=1000, completion_tokens=100),
        FakeRouterScript(content='never sent'),
    ]
    # The first call fits (the user had budget left), the second would not.
    with override_settings(AGENTS_RUN_MAX_TOKENS=0, AGENTS_RUN_MAX_COST_USD=0):
        events, run = _run(user, fake_router)
    assert len(fake_router.seen_calls) == 1
    assert run.status == 'budget_exceeded'
    assert "this month's AI budget" in next(e for e in events if e['type'] == 'error')['data']['message']


@override_settings(AGENTS_GLOBAL_DAILY_BUDGET_USD=0.001, AI_FREE_MONTHLY_BUDGET_USD=0)
def test_global_daily_circuit_breaker(user, pro_user, fake_router):
    _register_search()
    _spend(pro_user, '0.002')  # someone else's spend today
    fake_router.script = [FakeRouterScript(content='never sent')]
    events, run = _run(user, fake_router)
    assert run.status == 'budget_exceeded'
    assert next(e for e in events if e['type'] == 'error')['data']['code'] == 'unavailable'


def test_run_start_reports_its_limits(user, fake_router):
    fake_router.script = [FakeRouterScript(content='Hi')]
    events, _ = _run(user, fake_router)
    budget = next(e for e in events if e['type'] == 'budget')['data']
    assert budget['max_tokens'] == 60000
    assert budget['monthly_remaining_usd'] is not None
