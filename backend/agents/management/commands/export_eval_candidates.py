"""List recent bad agent runs as starting points for new eval cases.

    python manage.py export_eval_candidates --days 14

Prints YAML stubs (paste into agents/evals/cases.yaml, then write the checks)
for runs that got a thumbs-down, ended without an answer, or failed. The
prompts are real user messages: read and anonymise them before committing.
"""

from __future__ import annotations

from datetime import timedelta

import yaml
from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = 'Print recent thumbs-down / no-answer / failed runs as eval case stubs.'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=14)
        parser.add_argument('--limit', type=int, default=20)

    def handle(self, *args, **opts):
        from agents.models import AgentRun, OutputRating

        since = timezone.now() - timedelta(days=opts['days'])
        stubs, seen = [], set()

        disliked = OutputRating.objects.filter(rating=-1, created_at__gte=since).select_related('message')
        for rating in disliked[:opts['limit']]:
            run = AgentRun.objects.filter(
                conversation_id=rating.message.conversation_id, started_at__lte=rating.message.created_at,
            ).order_by('-started_at').first()
            if run and run.id not in seen:
                seen.add(run.id)
                stubs.append(self._stub(run, 'thumbs_down', rating.comment))

        bad = AgentRun.objects.filter(
            started_at__gte=since, status__in=['no_answer', 'failed'],
        ).exclude(id__in=seen).order_by('-started_at')
        for run in bad[:max(0, opts['limit'] - len(stubs))]:
            stubs.append(self._stub(run, run.status, run.error_message))

        if not stubs:
            self.stdout.write('No candidate runs found.')
            return
        self.stdout.write('# Review and anonymise before adding to agents/evals/cases.yaml\n')
        self.stdout.write(yaml.safe_dump({'cases': stubs}, sort_keys=False, allow_unicode=True))

    @staticmethod
    def _stub(run, why: str, note: str = ''):
        tools = list(run.steps.filter(kind='tool_call').values_list('tool_name', flat=True))
        return {
            'id': f'from-run-{str(run.id)[:8]}',
            'prompt': run.user_input,
            'tags': ['from-production', why],
            'expect': {'judge': f'TODO: describe a good answer. Seen: {why}; tools {tools}; {note}'[:300]},
        }
