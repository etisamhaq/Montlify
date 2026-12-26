"""Monthly AI spend limits per user, plus a platform-wide daily circuit breaker.

Agents and tools record what each call cost (``AgentRun.total_cost_usd``,
``ToolUsage.cost_usd``). Count limits (monthly tool uses, daily agent runs)
don't stop one user from running up a large bill with long, expensive runs, so
each plan also has a monthly dollar budget: ``ai_monthly_budget_usd`` in
``accounts.entitlements``.

- ``check_budget(user)`` raises :class:`BudgetExceeded` (HTTP 429,
  ``code: "budget_exceeded"``) once the month's spend reaches the budget. The
  agent chat, workflow and tool endpoints call it before starting work.
- ``monthly_spend_usd(user)`` sums both sources for the current calendar
  month (UTC), cached for ``AI_SPEND_CACHE_SECONDS``.
- Staff roles with the ``bypass_plan_limits`` permission have no budget.
- ``global_spend_today_usd()`` feeds the agent runner's circuit breaker
  (``AGENTS_GLOBAL_DAILY_BUDGET_USD``), which stops all agent runs for the day
  if total spend spikes, whoever causes it.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, Optional

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException

from .rbac import perm

ZERO = Decimal('0')


class BudgetExceeded(APIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_code = 'budget_exceeded'

    def __init__(self, message: str):
        super().__init__(detail={'detail': message, 'code': 'budget_exceeded'})


def _month_start(now: Optional[datetime] = None) -> datetime:
    now = now or timezone.now()
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _day_start(now: Optional[datetime] = None) -> datetime:
    now = now or timezone.now()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def _cache_key(user) -> str:
    return f'ai_spend:{user.pk}:{_month_start():%Y%m}'


def has_unlimited_budget(user) -> bool:
    return bool(getattr(user, 'is_authenticated', False) and user.has_perm(perm('bypass_plan_limits')))


def monthly_budget_usd(user) -> Optional[Decimal]:
    """The user's budget this month, or ``None`` for unlimited."""
    if has_unlimited_budget(user):
        return None
    from .entitlements import feature_limit

    value = feature_limit(user, 'ai_monthly_budget_usd')
    if value is None:
        return None
    budget = Decimal(str(value))
    return budget if budget > 0 else None


def _sum(qs, field: str) -> Decimal:
    return qs.aggregate(total=Sum(field))['total'] or ZERO


def monthly_spend_usd(user, *, use_cache: bool = True) -> Decimal:
    """What the user's agent runs and tool calls cost this calendar month."""
    from django.core.cache import cache

    key = _cache_key(user)
    if use_cache:
        try:
            cached = cache.get(key)
        except Exception:  # cache backend down — compute it
            cached = None
        if cached is not None:
            return Decimal(str(cached))

    from agents.models import AgentRun
    from tools.models import ToolUsage

    start = _month_start()
    spent = (
        _sum(AgentRun.objects.filter(user=user, started_at__gte=start), 'total_cost_usd')
        + _sum(ToolUsage.objects.filter(user=user, created_at__gte=start), 'cost_usd')
    )
    try:
        cache.set(key, str(spent), int(getattr(settings, 'AI_SPEND_CACHE_SECONDS', 60)))
    except Exception:
        pass
    return spent


def invalidate_spend(user) -> None:
    """Drop the cached total after new spend is recorded."""
    from django.core.cache import cache

    try:
        cache.delete(_cache_key(user))
    except Exception:
        pass


def budget_status(user, *, use_cache: bool = True) -> Dict[str, Any]:
    budget = monthly_budget_usd(user)
    spent = monthly_spend_usd(user, use_cache=use_cache)
    return {
        'monthly_budget_usd': None if budget is None else str(budget),
        'monthly_spend_usd': str(spent.quantize(Decimal('0.000001'))),
        'monthly_budget_remaining_usd': (
            None if budget is None else str(max(ZERO, budget - spent).quantize(Decimal('0.000001')))
        ),
        'budget_exceeded': budget is not None and spent >= budget,
    }


def budget_exceeded_message(user) -> str:
    from .entitlements import PRO, plan_for

    message = "You've used this month's AI budget for your plan. It resets on the 1st of next month."
    if plan_for(user) != PRO:
        message += ' Upgrade to Pro for a much larger budget.'
    return message


def check_budget(user) -> None:
    """Raise :class:`BudgetExceeded` if the user has no budget left this month."""
    budget = monthly_budget_usd(user)
    if budget is None:
        return
    if monthly_spend_usd(user) >= budget:
        raise BudgetExceeded(budget_exceeded_message(user))


def global_spend_today_usd() -> Decimal:
    """Total agent spend across all users since midnight UTC."""
    from agents.models import AgentRun

    return _sum(AgentRun.objects.filter(started_at__gte=_day_start()), 'total_cost_usd')
