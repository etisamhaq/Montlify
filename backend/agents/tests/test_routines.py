"""Scheduled routines (#27)."""

from __future__ import annotations

import datetime as dt

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.utils import timezone
from rest_framework.test import APIClient

from agents.llm import ToolCall
from agents.models import AgentRun, Conversation, Routine
from agents.personal import routines
from agents.registry import AgentTool, registry
from agents.tasks import run_due_routines

from .conftest import FakeRouterScript

pytestmark = pytest.mark.django_db

BASE = '/api/agents/chat/routines/'
UTC = dt.timezone.utc


@pytest.fixture
def api(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


def _routine(user, **kw):
    fields = dict(name='Morning brief', prompt='Give me three headlines about climate.',
                  frequency='daily', time_of_day=dt.time(7, 30), timezone='Asia/Karachi')
    fields.update(kw)
    r = Routine(user=user, **fields)
    r.next_run_at = kw.pop('next_run_at', None) or routines.next_run_after(r)
    r.save()
    return r


# ─── schedule ──────────────────────────────────────────────────────────────


def test_next_run_daily_weekdays_weekly(user):
    r = Routine(user=user, frequency='daily', time_of_day=dt.time(7, 30), timezone='Asia/Karachi')
    # 01:00 UTC is 06:00 in Karachi (UTC+5): today's 07:30 is still ahead.
    after = dt.datetime(2026, 12, 25, 1, 0, tzinfo=UTC)  # a Friday
    assert routines.next_run_after(r, after) == dt.datetime(2026, 12, 25, 2, 30, tzinfo=UTC)
    after = dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC)
    assert routines.next_run_after(r, after) == dt.datetime(2026, 12, 26, 2, 30, tzinfo=UTC)

    r.frequency = 'weekdays'
    assert routines.next_run_after(r, after) == dt.datetime(2026, 12, 28, 2, 30, tzinfo=UTC)  # Monday

    r.frequency, r.weekday = 'weekly', 2  # Wednesday
    assert routines.next_run_after(r, after) == dt.datetime(2026, 12, 30, 2, 30, tzinfo=UTC)


def test_next_run_across_daylight_saving(user):
    r = Routine(user=user, frequency='daily', time_of_day=dt.time(8, 0), timezone='Europe/London')
    # Clocks go forward on 29 March 2026: 08:00 is 08:00 UTC before, 07:00 UTC after.
    assert routines.next_run_after(r, dt.datetime(2026, 3, 28, 9, 0, tzinfo=UTC)) == \
        dt.datetime(2026, 3, 29, 7, 0, tzinfo=UTC)
    r.time_of_day = dt.time(1, 30)  # doesn't exist on the change day; runs an hour later
    assert routines.next_run_after(r, dt.datetime(2026, 3, 28, 12, 0, tzinfo=UTC)).hour in (0, 1)


def test_validate_rejects_bad_input(user):
    bad = [
        {'name': '', 'prompt': 'x', 'time_of_day': '07:00'},
        {'name': 'a', 'prompt': '', 'time_of_day': '07:00'},
        {'name': 'a', 'prompt': 'x' * 2001, 'time_of_day': '07:00'},
        {'name': 'a', 'prompt': 'x', 'time_of_day': '7am'},
        {'name': 'a', 'prompt': 'x', 'time_of_day': '07:00', 'timezone': 'Mars/Olympus'},
        {'name': 'a', 'prompt': 'x', 'time_of_day': '07:00', 'frequency': 'weekly'},
        {'name': 'a', 'prompt': 'x', 'time_of_day': '07:00', 'frequency': 'hourly'},
        {'name': 'a', 'prompt': 'x', 'time_of_day': '07:00', 'agent_id': '00000000-0000-0000-0000-000000000000'},
    ]
    for data in bad:
        with pytest.raises(routines.RoutineError):
            routines.validate(user, data)


# ─── running ───────────────────────────────────────────────────────────────


def test_due_routine_runs_emails_and_moves_on(user, fake_router):
    r = _routine(user, next_run_at=timezone.now() - dt.timedelta(minutes=5))
    fake_router.script = [FakeRouterScript(content='## Headlines\n1. Item one [source](https://news.example/a)')]

    result = run_due_routines.run()

    assert result['ran'] == 1 and result['left_due'] == 0
    r.refresh_from_db()
    assert r.last_status == 'completed' and r.next_run_at > timezone.now()
    conv = r.last_conversation
    assert conv.metadata['routine_id'] == str(r.id) and conv.title.startswith('Morning brief')
    system = '\n'.join(m['content'] for m in fake_router.seen_calls[0]['messages'] if m['role'] == 'system')
    assert 'scheduled routine named "Morning brief"' in system and 'do not ask clarifying questions' in system

    assert len(mail.outbox) == 1
    email = mail.outbox[0]
    assert email.to == [user.email] and email.subject.startswith('Morning brief')
    html = email.alternatives[0][0]
    assert '<h2' in html and 'href="https://news.example/a"' in html and f'/chat?c={conv.id}' in html


def test_routine_runs_only_once_when_claimed_twice(user, fake_router):
    r = _routine(user, next_run_at=timezone.now() - dt.timedelta(minutes=1))
    now = timezone.now()
    stale = Routine.objects.get(id=r.id)
    assert routines.claim(r, now) is True
    assert routines.claim(stale, now) is False  # a second cron call loses the race


def test_time_budget_leaves_the_rest_for_next_call(user, fake_router):
    for i in range(3):
        _routine(user, name=f'r{i}', next_run_at=timezone.now() - dt.timedelta(minutes=10 - i))
    fake_router.script = [FakeRouterScript(content='done')]
    result = routines.run_due(time_budget_s=1000, batch=1)
    assert result['ran'] == 1 and result['left_due'] == 2
    assert routines.run_due(time_budget_s=10)['ran'] == 0  # not enough time left to start one


def test_email_html_cannot_leak_data():
    out = routines.safe_email_html(
        'Hi ![x](https://evil.example/p.png?d=secret) <img src="https://evil.example/2.png"> '
        '<script>alert(1)</script> [ok](https://good.example) [bad](javascript:alert(1))'
    )
    assert '<img' not in out and '<script' not in out and 'javascript:' not in out
    assert 'href="https://evil.example/p.png?d=secret"' in out  # shown as a link, not loaded
    assert 'rel="noopener noreferrer nofollow"' in out


def test_paused_for_approval_emails_a_link(user, fake_router):
    registry.register(AgentTool(name='send_note', description='Send', handler=lambda to: 'sent',
                                parameters={'type': 'object', 'properties': {'to': {'type': 'string'}}},
                                side_effect='send'))
    r = _routine(user, next_run_at=timezone.now() - dt.timedelta(minutes=1))
    fake_router.script = [FakeRouterScript(tool_calls=[ToolCall(id='c1', name='send_note', arguments={'to': 'x'})])]
    run_due_routines.run()
    r.refresh_from_db()
    assert r.last_status == 'awaiting_approval' and r.consecutive_failures == 0
    assert mail.outbox[0].subject.startswith('Approve a step')


def test_failures_pause_the_routine_after_three(user, fake_router):
    r = _routine(user)
    for i in range(3):
        fake_router.script = [FakeRouterScript(error='provider down')] * 4
        routines.run_routine(r)
        r.refresh_from_db()
    assert r.enabled is False and 'Paused after 3 failed runs' in r.last_error
    assert len(mail.outbox) == 1 and 'did not finish' in mail.outbox[0].subject


def test_over_quota_is_skipped_without_running(user, fake_router, settings):
    settings.AGENTS_FREE_TIER_DAILY_LIMIT = 0
    r = _routine(user)
    result = routines.run_routine(r)
    assert result['status'] == 'skipped'
    assert not AgentRun.objects.filter(user=user).exists() and not mail.outbox


def test_app_delivery_sends_no_email(user, fake_router):
    r = _routine(user, delivery='app')
    fake_router.script = [FakeRouterScript(content='ok')]
    routines.run_routine(r)
    assert not mail.outbox


# ─── API ───────────────────────────────────────────────────────────────────


def test_api_create_update_run_delete(api, user, fake_router):
    res = api.post(BASE, {'name': 'Brief', 'prompt': 'Top AI news', 'time_of_day': '08:15',
                          'timezone': 'Europe/Berlin', 'frequency': 'weekly', 'weekday': 0}, format='json')
    assert res.status_code == 201, res.content
    body = res.json()
    assert body['next_run_at'] and body['time_of_day'] == '08:15' and body['weekday'] == 0

    rid = body['id']
    res = api.patch(f'{BASE}{rid}/', {'enabled': False}, format='json').json()
    assert res['enabled'] is False and res['next_run_at'] is None

    fake_router.script = [FakeRouterScript(content='Here is your brief.')]
    res = api.post(f'{BASE}{rid}/run/').json()
    assert res['status'] == 'completed' and res['routine']['last_conversation_id']
    assert Conversation.objects.filter(id=res['conversation']).exists()

    assert api.delete(f'{BASE}{rid}/').status_code == 204


def test_api_plan_limit_and_ownership(api, user):
    for i in range(2):
        _routine(user, name=f'r{i}')
    res = api.post(BASE, {'name': 'third', 'prompt': 'x', 'time_of_day': '09:00'}, format='json')
    assert res.status_code == 400 and 'includes 2 routines' in res.json()['detail']

    other = get_user_model().objects.create_user(email='eve@example.com', password='pw12345!')
    theirs = _routine(other)
    assert api.get(f'{BASE}{theirs.id}/').status_code == 404
    assert api.post(f'{BASE}{theirs.id}/run/').status_code == 404
    assert api.delete(f'{BASE}{theirs.id}/').status_code == 404
