"""Spend caps checked before every LLM call of an agent run.

Billing alerts arrive after the money is gone, so the runner asks this guard
before each call whether the call could push the run over a cap. The check
uses the worst case for the call (the estimated prompt plus the full
``max_tokens`` reply), so a cap holds even if the reply is as long as allowed.

Caps, all configurable (0 disables one):

- per run: total tokens, estimated cost and wall-clock time
  (``AGENTS_RUN_MAX_TOKENS``, ``AGENTS_RUN_MAX_COST_USD``,
  ``AGENTS_RUN_MAX_SECONDS``);
- per user: the plan's monthly budget (``accounts.budget``);
- platform: total agent spend today (``AGENTS_GLOBAL_DAILY_BUDGET_USD``).

Hitting a per-run cap after the agent has gathered something asks it for its
final answer (no more tools, shorter reply). Hitting the user or platform cap,
or a per-run cap that even a final answer would cross, stops the run.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List, Optional

from django.conf import settings

from ..llm import estimate_cost_usd

ZERO = Decimal('0')
# A rough, model-independent estimate: about 4 characters per token.
CHARS_PER_TOKEN = 4
FINAL_ANSWER_MAX_TOKENS = 1024


def estimate_prompt_tokens(messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]]) -> int:
    chars = 0
    for m in messages:
        chars += len(m.get('content') or '')
        if m.get('tool_calls'):
            chars += len(json.dumps(m['tool_calls'], default=str))
    if tools:
        chars += len(json.dumps(tools, default=str))
    return chars // CHARS_PER_TOKEN + 4 * len(messages)


@dataclass
class Decision:
    action: str  # 'ok' | 'finalize' | 'stop'
    reason: str = ''
    code: str = ''
    message: str = ''


OK = Decision('ok')


class RunBudget:
    """Tracks one run (or one resumed stretch of it) against the caps."""

    def __init__(self, run) -> None:
        from accounts.budget import global_spend_today_usd, monthly_budget_usd, monthly_spend_usd

        self.run = run
        self.started = time.monotonic()
        self.max_tokens = int(getattr(settings, 'AGENTS_RUN_MAX_TOKENS', 0) or 0)
        self.max_cost = Decimal(str(getattr(settings, 'AGENTS_RUN_MAX_COST_USD', 0) or 0))
        self.max_seconds = float(getattr(settings, 'AGENTS_RUN_MAX_SECONDS', 0) or 0)
        # A caller with a tighter deadline (a routine inside a cron request)
        # can lower the time cap for this run via ``run.config['max_seconds']``.
        override = float((run.config or {}).get('max_seconds') or 0)
        if override > 0:
            self.max_seconds = min(self.max_seconds, override) if self.max_seconds > 0 else override
        global_cap = Decimal(str(getattr(settings, 'AGENTS_GLOBAL_DAILY_BUDGET_USD', 0) or 0))
        self.global_cap = global_cap if global_cap > 0 else None

        # Snapshots at the start; this run's own spend is added as it goes.
        run_cost = run.total_cost_usd or ZERO
        self.user_budget = monthly_budget_usd(run.user)
        self.user_spent_before = (
            monthly_spend_usd(run.user, use_cache=False) - run_cost
            if self.user_budget is not None else ZERO
        )
        self.global_spent_before = (
            global_spend_today_usd() - run_cost if self.global_cap is not None else ZERO
        )

    # ─── public ───────────────────────────────────────────────────────

    def limits(self) -> Dict[str, Any]:
        """What the client is told at run start."""
        remaining = None
        if self.user_budget is not None:
            remaining = str(max(ZERO, self.user_budget - self.user_spent_before))
        return {
            'max_tokens': self.max_tokens or None,
            'max_cost_usd': str(self.max_cost) if self.max_cost > 0 else None,
            'max_seconds': self.max_seconds or None,
            'monthly_remaining_usd': remaining,
        }

    def check(self, *, prompt_tokens: int, max_tokens: int, provider: str, model: str,
              can_finalize: bool, final_prompt_tokens: Optional[int] = None) -> Decision:
        """Decide whether the next LLM call may run.

        ``final_prompt_tokens`` is the prompt size if the call became the final
        answer instead (no tool schemas sent); defaults to ``prompt_tokens``.
        """
        final_prompt = prompt_tokens if final_prompt_tokens is None else final_prompt_tokens
        hard = self._hard_limit(min(prompt_tokens, final_prompt), max_tokens, provider, model)
        if hard:
            return hard
        if not self._crosses_run_cap(prompt_tokens, max_tokens, provider, model):
            return OK
        if can_finalize and not self._crosses_run_cap(
            final_prompt, FINAL_ANSWER_MAX_TOKENS, provider, model, include_time=False,
        ):
            return Decision('finalize', reason='run_cap')
        return Decision(
            'stop', reason='run_cap', code='budget_exceeded',
            message='This request needed more AI work than one run allows, so it was stopped. '
                    'Try a narrower question.',
        )

    # ─── internals ────────────────────────────────────────────────────

    def _worst_cost(self, prompt_tokens: int, max_tokens: int, provider: str, model: str) -> Decimal:
        return estimate_cost_usd(provider, model, prompt_tokens, max_tokens)

    def _run_cost(self) -> Decimal:
        return self.run.total_cost_usd or ZERO

    def _hard_limit(self, prompt_tokens, max_tokens, provider, model) -> Optional[Decision]:
        # Even the smallest useful call must fit the user and platform budgets.
        worst = self._worst_cost(prompt_tokens, min(max_tokens, FINAL_ANSWER_MAX_TOKENS), provider, model)
        if self.user_budget is not None and self.user_spent_before + self._run_cost() + worst > self.user_budget:
            from accounts.budget import budget_exceeded_message

            return Decision('stop', reason='user_budget', code='budget_exceeded',
                            message=budget_exceeded_message(self.run.user))
        if self.global_cap is not None and self.global_spent_before + self._run_cost() + worst > self.global_cap:
            return Decision(
                'stop', reason='global_budget', code='unavailable',
                message='The AI service has reached its usage limit for today. Please try again tomorrow.',
            )
        return None

    def _crosses_run_cap(self, prompt_tokens, max_tokens, provider, model, *, include_time=True) -> bool:
        if include_time and self.max_seconds and time.monotonic() - self.started > self.max_seconds:
            return True
        used_tokens = (self.run.total_prompt_tokens or 0) + (self.run.total_completion_tokens or 0)
        if self.max_tokens and used_tokens + prompt_tokens + max_tokens > self.max_tokens:
            return True
        if self.max_cost > 0:
            worst = self._worst_cost(prompt_tokens, max_tokens, provider, model)
            if self._run_cost() + worst > self.max_cost:
                return True
        return False
