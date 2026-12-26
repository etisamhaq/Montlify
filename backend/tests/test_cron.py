from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import PasswordResetToken

User = get_user_model()
URL = '/api/internal/cron/{}/'


@pytest.fixture
def cron_on(settings):
    settings.CRON_SECRET = 's3cret'
    return settings


def post(group, secret=None):
    headers = {'HTTP_X_CRON_SECRET': secret} if secret is not None else {}
    return APIClient().post(URL.format(group), **headers)


@pytest.mark.django_db
def test_disabled_without_secret(settings):
    settings.CRON_SECRET = ''
    assert post('daily', 'anything').status_code == 404


@pytest.mark.django_db
def test_rejects_wrong_or_missing_secret(cron_on):
    assert post('daily', 'nope').status_code == 403
    assert post('daily').status_code == 403


@pytest.mark.django_db
def test_unknown_group_and_get_not_allowed(cron_on):
    assert post('weekly', 's3cret').status_code == 404
    assert APIClient().get(URL.format('daily'), HTTP_X_CRON_SECRET='s3cret').status_code == 405


@pytest.mark.django_db
def test_daily_runs_cleanup_and_monthly_reset(cron_on):
    user = User.objects.create_user(email='u@example.com', password='Passw0rd!x')
    User.objects.filter(pk=user.pk).update(
        monthly_usage_count=7, last_usage_reset=timezone.now() - timedelta(days=31))
    old = PasswordResetToken.objects.create(user=user)
    PasswordResetToken.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=8))
    fresh = PasswordResetToken.objects.create(user=user)

    resp = post('daily', 's3cret')

    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body['ok'] is True
    assert set(body['jobs']) == {
        'accounts.tasks.cleanup_old_sessions',
        'accounts.tasks.reset_monthly_usage',
        'agents.tasks.cleanup_stale_conversations',
    }
    assert body['jobs']['accounts.tasks.cleanup_old_sessions']['result']['password_reset_tokens'] == 1
    assert list(PasswordResetToken.objects.values_list('pk', flat=True)) == [fresh.pk]
    user.refresh_from_db()
    assert user.monthly_usage_count == 0


@pytest.mark.django_db
def test_frequent_group_runs(cron_on, monkeypatch):
    from unittest import mock

    pool = mock.Mock()
    pool.key_manager.get_stats.return_value = {'keys': {}}
    monkeypatch.setattr('tools.tasks.get_client_pool', lambda: pool)  # avoids Redis
    resp = post('frequent', 's3cret')
    assert resp.status_code == 200, resp.content
    assert set(resp.json()['jobs']) == {
        'accounts.tasks.check_usage_limits', 'tools.monitor_api_keys', 'agents.tasks.cleanup_stuck_runs',
        'agents.tasks.expire_pending_approvals',
    }
