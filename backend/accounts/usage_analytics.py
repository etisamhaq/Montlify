"""Usage & cost analytics for the admin dashboard.

Sources:
- ``tools.ToolUsage``: one row per tool run. Rows with ``metered=True`` carry
  real LLM tokens and an estimated USD cost (see tools/usage_meter.py). Older
  rows only have a character count in ``tokens_used``; their tokens (~4 chars
  per token) and cost are *estimated* and reported separately.
- ``agents.AgentRun``: one row per agent chat turn, with real tokens and cost.

Costs are estimates from the price table in agents/llm.py, not provider bills.
"""
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, Max, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

CHARS_PER_TOKEN = 4
MAX_DAYS = 365
TOP_USERS = 50

User = get_user_model()



# Agent run statuses counted as failures on the dashboard.
FAILED_RUN_STATUSES = ['failed', 'moderation_blocked', 'no_answer']

def _legacy_cost(chars) -> Decimal:
    """Estimated cost of un-metered rows: chars -> tokens, split evenly in/out."""
    from agents.llm import estimate_cost_usd

    tokens = int(chars or 0) // CHARS_PER_TOKEN
    half = tokens // 2
    return estimate_cost_usd('groq', getattr(settings, 'GROQ_MODEL', ''), half, tokens - half)


def _money(value) -> float:
    return round(float(value or 0), 6)


def _tool_aggregates():
    return dict(
        runs=Count('id'),
        errors=Count('id', filter=~Q(error_message='')),
        metered_tokens=Sum('tokens_used', filter=Q(metered=True)),
        legacy_chars=Sum('tokens_used', filter=Q(metered=False)),
        prompt_tokens=Sum('prompt_tokens'),
        completion_tokens=Sum('completion_tokens'),
        metered_cost=Sum('cost_usd'),
    )


def _tool_costs(row):
    """Return (tokens, cost, estimated_cost_part) for an aggregated ToolUsage row."""
    legacy_chars = row.get('legacy_chars') or 0
    legacy_cost = _legacy_cost(legacy_chars)
    tokens = (row.get('metered_tokens') or 0) + legacy_chars // CHARS_PER_TOKEN
    cost = Decimal(row.get('metered_cost') or 0) + legacy_cost
    return tokens, cost, legacy_cost


def build_usage_report(days: int = 30) -> dict:
    from agents.models import AgentRun
    from accounts.entitlements import plan_for
    from tools.models import ToolUsage

    days = max(1, min(int(days), MAX_DAYS))
    now = timezone.now()
    since = now - timedelta(days=days)

    tool_qs = ToolUsage.objects.filter(created_at__gte=since)
    agent_qs = AgentRun.objects.filter(started_at__gte=since)

    # ── Summary ──────────────────────────────────────────────────────────
    tool_totals = tool_qs.aggregate(**_tool_aggregates())
    tool_tokens, tool_cost, estimated_cost = _tool_costs(tool_totals)
    agent_totals = agent_qs.aggregate(
        runs=Count('id'),
        failed=Count('id', filter=Q(status__in=FAILED_RUN_STATUSES)),
        prompt_tokens=Sum('total_prompt_tokens'),
        completion_tokens=Sum('total_completion_tokens'),
        cost=Sum('total_cost_usd'),
    )
    agent_tokens = (agent_totals['prompt_tokens'] or 0) + (agent_totals['completion_tokens'] or 0)
    agent_cost = Decimal(agent_totals['cost'] or 0)

    active_user_ids = set(tool_qs.values_list('user_id', flat=True).distinct()) | set(
        agent_qs.values_list('user_id', flat=True).distinct()
    )
    unmetered_runs = tool_qs.filter(metered=False).count()

    summary = {
        'total_users': User.objects.count(),
        'new_users': User.objects.filter(date_joined__gte=since).count(),
        'active_users': len(active_user_ids),
        'tool_runs': tool_totals['runs'] or 0,
        'tool_errors': tool_totals['errors'] or 0,
        'agent_runs': agent_totals['runs'] or 0,
        'agent_failures': agent_totals['failed'] or 0,
        'tokens': tool_tokens + agent_tokens,
        'tool_cost_usd': _money(tool_cost),
        'agent_cost_usd': _money(agent_cost),
        'total_cost_usd': _money(tool_cost + agent_cost),
        'estimated_cost_usd': _money(estimated_cost),
        'unmetered_tool_runs': unmetered_runs,
    }

    # ── Daily series (every day in the window, zero-filled) ─────────────
    daily = {}
    start_date = since.date()
    for offset in range(days + 1):
        d = start_date + timedelta(days=offset)
        daily[d] = {'date': d.isoformat(), 'tool_runs': 0, 'agent_runs': 0, 'cost_usd': Decimal('0')}
    for row in tool_qs.annotate(day=TruncDate('created_at')).values('day').annotate(**_tool_aggregates()):
        bucket = daily.get(row['day'])
        if bucket:
            bucket['tool_runs'] = row['runs']
            bucket['cost_usd'] += _tool_costs(row)[1]
    for row in agent_qs.annotate(day=TruncDate('started_at')).values('day').annotate(
            runs=Count('id'), cost=Sum('total_cost_usd')):
        bucket = daily.get(row['day'])
        if bucket:
            bucket['agent_runs'] = row['runs']
            bucket['cost_usd'] += Decimal(row['cost'] or 0)
    daily_series = [dict(v, cost_usd=_money(v['cost_usd'])) for v in daily.values()]

    # ── By tool ──────────────────────────────────────────────────────────
    tools = []
    for row in tool_qs.values('tool__name', 'tool__slug').annotate(
            users=Count('user', distinct=True), avg_seconds=Avg('processing_time'),
            **_tool_aggregates()):
        tokens, cost, legacy = _tool_costs(row)
        tools.append({
            'name': row['tool__name'],
            'slug': row['tool__slug'],
            'runs': row['runs'],
            'users': row['users'],
            'errors': row['errors'],
            'tokens': tokens,
            'cost_usd': _money(cost),
            'estimated': legacy > 0,
            'avg_seconds': round(row['avg_seconds'] or 0, 2),
        })
    tools.sort(key=lambda t: (t['cost_usd'], t['runs']), reverse=True)

    # ── By agent model ───────────────────────────────────────────────────
    models = []
    for row in agent_qs.values('provider', 'model').annotate(
            runs=Count('id'),
            failed=Count('id', filter=Q(status__in=FAILED_RUN_STATUSES)),
            prompt_tokens=Sum('total_prompt_tokens'),
            completion_tokens=Sum('total_completion_tokens'),
            cost=Sum('total_cost_usd')).order_by('-cost', '-runs'):
        models.append({
            'provider': row['provider'] or 'unknown',
            'model': row['model'] or 'unknown',
            'runs': row['runs'],
            'failed': row['failed'],
            'prompt_tokens': row['prompt_tokens'] or 0,
            'completion_tokens': row['completion_tokens'] or 0,
            'cost_usd': _money(row['cost']),
        })

    # ── By user (top spenders) ───────────────────────────────────────────
    per_user = {}

    def _entry(uid):
        return per_user.setdefault(uid, {
            'tool_runs': 0, 'agent_runs': 0, 'tokens': 0, 'cost': Decimal('0'),
            'estimated': False, 'last_active': None, 'top_tool': None,
        })

    for row in tool_qs.values('user_id').annotate(last=Max('created_at'), **_tool_aggregates()):
        tokens, cost, legacy = _tool_costs(row)
        e = _entry(row['user_id'])
        e.update(tool_runs=row['runs'], tokens=e['tokens'] + tokens, cost=e['cost'] + cost,
                 estimated=legacy > 0, last_active=row['last'])
    for row in agent_qs.values('user_id').annotate(
            runs=Count('id'), last=Max('started_at'),
            p=Sum('total_prompt_tokens'), c=Sum('total_completion_tokens'), cost=Sum('total_cost_usd')):
        e = _entry(row['user_id'])
        e['agent_runs'] = row['runs']
        e['tokens'] += (row['p'] or 0) + (row['c'] or 0)
        e['cost'] += Decimal(row['cost'] or 0)
        if e['last_active'] is None or (row['last'] and row['last'] > e['last_active']):
            e['last_active'] = row['last']

    ranked = sorted(per_user.items(),
                    key=lambda kv: (kv[1]['cost'], kv[1]['tool_runs'] + kv[1]['agent_runs']),
                    reverse=True)[:TOP_USERS]
    top_ids = [uid for uid, _ in ranked]

    # Most-used tool per top user, in one query.
    favourite = {}
    for row in tool_qs.filter(user_id__in=top_ids).values('user_id', 'tool__name').annotate(
            n=Count('id')).order_by('user_id', '-n'):
        favourite.setdefault(row['user_id'], row['tool__name'])

    users_by_id = User.objects.in_bulk(top_ids)
    users = []
    for uid, e in ranked:
        u = users_by_id.get(uid)
        if u is None:
            continue
        users.append({
            'id': str(uid),
            'email': u.email,
            'name': f'{u.first_name} {u.last_name}'.strip(),
            'plan': plan_for(u),
            'tool_runs': e['tool_runs'],
            'agent_runs': e['agent_runs'],
            'tokens': e['tokens'],
            'cost_usd': _money(e['cost']),
            'estimated': e['estimated'],
            'top_tool': favourite.get(uid),
            'last_active': e['last_active'].isoformat() if e['last_active'] else None,
        })

    return {
        'days': days,
        'since': since.isoformat(),
        'generated_at': now.isoformat(),
        'summary': summary,
        'daily': daily_series,
        'tools': tools,
        'agent_models': models,
        'users': users,
    }
