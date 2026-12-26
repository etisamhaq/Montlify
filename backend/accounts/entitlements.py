"""
Plan entitlements — what a customer's subscription unlocks.

This is the single place that maps plans to features and limits. Code asks
``has_feature(user, ...)`` / ``feature_limit(user, ...)`` instead of checking
``user.is_pro`` (or ``is_staff``) inline, so changing a plan is a one-file edit.

Staff roles are separate (accounts.rbac); the only bridge is the
``bypass_plan_limits`` permission, which gives a role Pro-level features.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from django.conf import settings

from .rbac import perm

FREE = 'free'
PRO = 'pro'


def _plans() -> Dict[str, Dict[str, Any]]:
    # Built on each call so settings overrides (env, tests) apply.
    return {
        FREE: {
            'premium_tools': False,
            'premium_agent_tools': False,
            'agents_daily_runs': int(getattr(settings, 'AGENTS_FREE_TIER_DAILY_LIMIT', 50)),
            'agents_max_agents': int(getattr(settings, 'AGENTS_MAX_AGENTS_FREE', 20)),
            'community_daily_posts': 3,
            # Dollar cap on AI spend (agents + tools) per calendar month.
            'ai_monthly_budget_usd': float(getattr(settings, 'AI_FREE_MONTHLY_BUDGET_USD', 1.0)),
            'memory_max_facts': 50,
            'files_max_documents': 10,
            'files_max_chunks': 400,
            'routines_max': 2,
        },
        PRO: {
            'premium_tools': True,
            'premium_agent_tools': True,
            'agents_daily_runs': int(getattr(settings, 'AGENTS_PRO_TIER_DAILY_LIMIT', 500)),
            'agents_max_agents': int(getattr(settings, 'AGENTS_MAX_AGENTS_PRO', 100)),
            'community_daily_posts': None,  # unlimited
            'ai_monthly_budget_usd': float(getattr(settings, 'AI_PRO_MONTHLY_BUDGET_USD', 10.0)),
            'memory_max_facts': 500,
            'files_max_documents': 200,
            'files_max_chunks': 6000,
            'routines_max': 20,
        },
    }


def plan_for(user) -> str:
    """The user's effective plan ('free' or 'pro')."""
    if not getattr(user, 'is_authenticated', False):
        return FREE
    if getattr(user, 'is_pro', False):
        return PRO
    if user.has_perm(perm('bypass_plan_limits')):
        return PRO
    return FREE


def features_for(user) -> Dict[str, Any]:
    return dict(_plans()[plan_for(user)])


def has_feature(user, feature: str) -> bool:
    return bool(features_for(user).get(feature))


def feature_limit(user, feature: str) -> Optional[float]:
    """Numeric limit for ``feature``; ``None`` means unlimited."""
    return features_for(user).get(feature)
