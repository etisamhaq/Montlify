"""Run the agent quality evals against the real model and tools.

    python manage.py run_agent_evals                  # every case once
    python manage.py run_agent_evals -k 3             # 3 attempts each, reports pass^3
    python manage.py run_agent_evals --case grammar-fix --case flashcards
    python manage.py run_agent_evals --tag research --no-judge
    python manage.py run_agent_evals --json evals.json --threshold 0.85

Needs a real LLM key (GROQ_API_KEY, or another configured provider). Costs
tokens; nothing is written to the database (each attempt is rolled back).
Exits with status 1 when the pass rate is below --threshold, so it can gate a
manual or scheduled CI job.
"""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand, CommandError

from agents.evals.harness import CASES_FILE, CaseFileError, load_cases, run_cases


class Command(BaseCommand):
    help = 'Run the agent quality evals (real model, costs tokens).'

    def add_arguments(self, parser):
        parser.add_argument('-k', type=int, default=1, help='Attempts per case (default 1).')
        parser.add_argument('--case', action='append', default=[], help='Only this case id (repeatable).')
        parser.add_argument('--tag', action='append', default=[], help='Only cases with this tag (repeatable).')
        parser.add_argument('--no-judge', action='store_true', help='Skip the LLM-judge checks.')
        parser.add_argument('--threshold', type=float, default=0.8,
                            help='Minimum pass rate (0-1) for exit status 0 (default 0.8).')
        parser.add_argument('--cases-file', default=str(CASES_FILE), help='Path to the cases YAML.')
        parser.add_argument('--json', dest='json_path', help='Also write the full report to this file.')

    def handle(self, *args, **opts):
        from agents.llm import get_router

        try:
            cases = load_cases(opts['cases_file'])
        except (OSError, CaseFileError) as exc:
            raise CommandError(str(exc))
        if opts['case']:
            wanted = set(opts['case'])
            unknown = wanted - {c.id for c in cases}
            if unknown:
                raise CommandError(f'unknown case ids: {sorted(unknown)}')
            cases = [c for c in cases if c.id in wanted]
        if opts['tag']:
            tags = set(opts['tag'])
            cases = [c for c in cases if tags & set(c.tags)]
        if not cases:
            raise CommandError('no cases selected')

        router = get_router()
        if not router.configured_chain():
            raise CommandError('No LLM provider is configured (set GROQ_API_KEY or another provider key).')

        k = max(1, opts['k'])
        self.stdout.write(f'Running {len(cases)} case(s) x {k} attempt(s)...\n')

        def progress(case, i, attempt):
            mark = self.style.SUCCESS('PASS') if attempt.passed else self.style.ERROR('FAIL')
            rec = attempt.record
            self.stdout.write(
                f'  {mark}  {case.id}  #{i + 1}  {rec.status}  tools={rec.tool_names or "-"}  '
                f'{rec.prompt_tokens + rec.completion_tokens} tok  {rec.duration_s:.1f}s'
            )
            for check in attempt.checks:
                if not check.passed:
                    self.stdout.write(f'          x {check.name}: {check.detail}')

        report = run_cases(cases, k=k, router=router, use_judge=not opts['no_judge'], on_attempt=progress)

        self.stdout.write('\n' + '-' * 72)
        width = max(len(r.case.id) for r in report.results)
        for r in report.results:
            line = f'{r.case.id.ljust(width)}  {r.passes}/{len(r.attempts)}'
            style = self.style.SUCCESS if r.passed_all else (self.style.WARNING if r.passes else self.style.ERROR)
            self.stdout.write(style(line))
        self.stdout.write('-' * 72)
        self.stdout.write(
            f'pass rate {report.pass_rate:.0%}   pass^{k} {report.pass_hat_k:.0%}   '
            f'tokens {report.tokens:,}   est. cost ${report.cost_usd:.4f}'
        )

        if opts['json_path']:
            with open(opts['json_path'], 'w', encoding='utf-8') as fh:
                json.dump({'k': k, **report.to_dict()}, fh, indent=2, ensure_ascii=False)
            self.stdout.write(f'Report written to {opts["json_path"]}')

        if report.pass_rate < opts['threshold']:
            self.stderr.write(self.style.ERROR(
                f'Pass rate {report.pass_rate:.0%} is below the threshold {opts["threshold"]:.0%}.'
            ))
            raise SystemExit(1)
