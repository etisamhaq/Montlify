"""Run eval cases through the real ``AgentRunner`` and score them.

Each attempt runs inside a database transaction that is rolled back, so an
eval leaves no users, conversations or runs behind, even against a real
database. Tools and the model are real: evals cost tokens.

Scores:

- **pass rate**: share of all attempts whose checks all passed;
- **pass^k**: share of cases that passed on *every* one of their ``k``
  attempts. Agents are not deterministic, so a case that passes 2 out of 3
  times is a flaky behaviour users will hit; pass^k shows that.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from django.db import transaction

from .checks import KNOWN_KEYS, CheckResult, RunRecord, run_checks

CASES_FILE = Path(__file__).with_name('cases.yaml')


@dataclass
class Case:
    id: str
    prompt: str
    expect: Dict[str, Any]
    agent: Optional[str] = None  # name of a starter agent
    plan: str = 'free'           # 'free' or 'pro'
    tags: List[str] = field(default_factory=list)


@dataclass
class Attempt:
    record: RunRecord
    checks: List[CheckResult]

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks)


@dataclass
class CaseResult:
    case: Case
    attempts: List[Attempt]

    @property
    def passes(self) -> int:
        return sum(1 for a in self.attempts if a.passed)

    @property
    def passed_all(self) -> bool:
        return bool(self.attempts) and self.passes == len(self.attempts)


@dataclass
class Report:
    results: List[CaseResult]

    @property
    def attempts(self) -> int:
        return sum(len(r.attempts) for r in self.results)

    @property
    def pass_rate(self) -> float:
        total = self.attempts
        return sum(r.passes for r in self.results) / total if total else 0.0

    @property
    def pass_hat_k(self) -> float:
        return sum(1 for r in self.results if r.passed_all) / len(self.results) if self.results else 0.0

    @property
    def tokens(self) -> int:
        return sum(a.record.prompt_tokens + a.record.completion_tokens for r in self.results for a in r.attempts)

    @property
    def cost_usd(self) -> float:
        return sum(a.record.cost_usd for r in self.results for a in r.attempts)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'pass_rate': round(self.pass_rate, 4),
            'pass_hat_k': round(self.pass_hat_k, 4),
            'attempts': self.attempts,
            'tokens': self.tokens,
            'cost_usd': round(self.cost_usd, 6),
            'cases': [
                {
                    'id': r.case.id,
                    'passes': r.passes,
                    'attempts': [
                        {
                            'passed': a.passed,
                            'status': a.record.status,
                            'tools': a.record.tool_names,
                            'answer': a.record.final_text[:500],
                            'failed_checks': [
                                {'check': c.name, 'detail': c.detail} for c in a.checks if not c.passed
                            ],
                        }
                        for a in r.attempts
                    ],
                }
                for r in self.results
            ],
        }


class CaseFileError(ValueError):
    pass


def load_cases(path: Path = CASES_FILE) -> List[Case]:
    data = yaml.safe_load(Path(path).read_text(encoding='utf-8')) or {}
    cases: List[Case] = []
    seen = set()
    for raw in data.get('cases') or []:
        case_id = raw.get('id')
        if not case_id or not raw.get('prompt'):
            raise CaseFileError(f'every case needs an id and a prompt: {raw!r}')
        if case_id in seen:
            raise CaseFileError(f'duplicate case id {case_id!r}')
        seen.add(case_id)
        expect = raw.get('expect') or {}
        unknown = set(expect) - KNOWN_KEYS
        if unknown:
            raise CaseFileError(f'case {case_id!r} uses unknown checks {sorted(unknown)}')
        cases.append(Case(
            id=case_id, prompt=raw['prompt'], expect=expect, agent=raw.get('agent'),
            plan=raw.get('plan', 'free'), tags=list(raw.get('tags') or []),
        ))
    return cases


def _make_user(plan: str):
    from datetime import timedelta

    from django.contrib.auth import get_user_model
    from django.utils import timezone

    user = get_user_model().objects.create_user(
        email=f'eval-{uuid.uuid4().hex[:12]}@example.invalid', password=uuid.uuid4().hex,
    )
    if plan == 'pro':
        user.subscription_tier = 'pro'
        user.subscription_end_date = timezone.now() + timedelta(days=1)
        user.save()
    return user


def _agent_settings(name: Optional[str]) -> Dict[str, Any]:
    if not name:
        return {}
    from ..chat_views import _STARTER_AGENTS

    for spec in _STARTER_AGENTS:
        if spec['name'] == name:
            return {'system_prompt': spec['system_prompt']}
    raise CaseFileError(f'unknown starter agent {name!r}')


def _record_from(events: List[Dict[str, Any]], run, started: float) -> RunRecord:
    calls: Dict[str, Dict[str, Any]] = {}
    for e in events:
        if e['type'] == 'tool_call':
            calls[e['data']['id']] = {'name': e['data']['name'], 'arguments': e['data'].get('arguments')}
        elif e['type'] == 'tool_result' and e['data']['id'] in calls:
            result = e['data'].get('result')
            calls[e['data']['id']]['skipped'] = isinstance(result, dict) and bool(result.get('skipped'))
    done = next((e['data'] for e in reversed(events) if e['type'] == 'done'), {})
    error = next((e['data'].get('message', '') for e in events if e['type'] == 'error'), '')
    return RunRecord(
        status=done.get('status', 'unknown'),
        final_text=(run.final_output if run is not None else '') or done.get('final_output') or '',
        tool_calls=list(calls.values()),
        prompt_tokens=run.total_prompt_tokens if run is not None else 0,
        completion_tokens=run.total_completion_tokens if run is not None else 0,
        cost_usd=float(run.total_cost_usd or Decimal('0')) if run is not None else 0.0,
        duration_s=time.monotonic() - started,
        error=error,
    )


def run_case_once(case: Case, *, router=None, use_judge: bool = True) -> Attempt:
    from ..llm import get_router
    from ..models import AgentRun, Conversation
    from ..services.runner import AgentRunner

    router = router or get_router()
    agent = _agent_settings(case.agent)
    started = time.monotonic()
    with transaction.atomic():
        user = _make_user(case.plan)
        conv = Conversation.objects.create(user=user, title=f'eval {case.id}')
        events = list(AgentRunner(router=router).run(
            user=user, conversation=conv, user_message=case.prompt,
            system_prompt=agent.get('system_prompt'), stream=False,
        ))
        run = AgentRun.objects.filter(conversation=conv).first()
        record = _record_from(events, run, started)
        transaction.set_rollback(True)
    checks = run_checks(record, case.expect, prompt=case.prompt, router=router, use_judge=use_judge)
    return Attempt(record=record, checks=checks)


def run_cases(cases: List[Case], *, k: int = 1, router=None, use_judge: bool = True,
              on_attempt=None) -> Report:
    results: List[CaseResult] = []
    for case in cases:
        attempts = []
        for i in range(max(1, k)):
            attempt = run_case_once(case, router=router, use_judge=use_judge)
            attempts.append(attempt)
            if on_attempt:
                on_attempt(case, i, attempt)
        results.append(CaseResult(case=case, attempts=attempts))
    return Report(results=results)
