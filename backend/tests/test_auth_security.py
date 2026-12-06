"""Sessions (httpOnly refresh cookie, rotation, revocation) and two-factor auth."""

import time

import pyotp
import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from accounts import mfa
from accounts.models import AuditEvent

User = get_user_model()
PASSWORD = 'StrongPass123!'
XHR = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def member(db):
    return User.objects.create_user(email='member@example.com', password=PASSWORD)


def login(client, email='member@example.com', password=PASSWORD):
    return client.post('/api/auth/login/', {'email': email, 'password': password}, format='json')


def bearer(client, access):
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
    return client


# ─── cookie-based sessions ────────────────────────────────────────────────


@pytest.mark.django_db
def test_login_sets_httponly_cookie_and_hides_refresh(member):
    resp = login(APIClient())
    assert resp.status_code == 200
    assert 'refresh' not in resp.data['tokens'] and resp.data['tokens']['access']
    cookie = resp.cookies['mt_refresh']
    assert cookie['httponly'] and cookie['path'] == '/api/auth/'
    assert cookie['samesite'] == 'Lax'


@pytest.mark.django_db
def test_refresh_uses_cookie_rotates_and_rejects_reuse(member):
    client = APIClient()
    old = login(client).cookies['mt_refresh'].value

    assert client.post('/api/auth/token/refresh/').status_code == 403  # missing XHR header
    resp = client.post('/api/auth/token/refresh/', **XHR)
    assert resp.status_code == 200 and resp.data['access']
    new = resp.cookies['mt_refresh'].value
    assert new and new != old

    # The rotated-out token is blacklisted.
    replay = APIClient()
    replay.cookies['mt_refresh'] = old
    assert replay.post('/api/auth/token/refresh/', **XHR).status_code == 401


@pytest.mark.django_db
def test_body_refresh_only_during_migration_window(settings, member):
    from accounts.tokens import issue_tokens

    refresh = str(issue_tokens(member))
    settings.AUTH_ALLOW_BODY_REFRESH = False
    assert APIClient().post('/api/auth/token/refresh/', {'refresh': refresh}, format='json').status_code == 401
    settings.AUTH_ALLOW_BODY_REFRESH = True
    resp = APIClient().post('/api/auth/token/refresh/', {'refresh': refresh}, format='json')
    assert resp.status_code == 200 and resp.cookies['mt_refresh'].value


@pytest.mark.django_db
def test_logout_all_revokes_access_and_refresh(member):
    client = APIClient()
    access = login(client).data['tokens']['access']
    bearer(client, access)
    assert client.get('/api/auth/profile/').status_code == 200

    assert client.post('/api/auth/logout-all/').status_code == 200
    assert client.get('/api/auth/profile/').status_code == 401        # access dead
    other = APIClient()
    other.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
    assert other.get('/api/auth/profile/').status_code == 401
    assert AuditEvent.objects.filter(action='auth.sessions_revoked').exists()


@pytest.mark.django_db
def test_password_change_keeps_this_session_and_ends_others(member):
    device_a, device_b = APIClient(), APIClient()
    bearer(device_b, login(device_b).data['tokens']['access'])
    bearer(device_a, login(device_a).data['tokens']['access'])

    resp = device_a.post('/api/auth/password/change/', {
        'old_password': PASSWORD, 'new_password': 'EvenStronger456!',
        'new_password_confirm': 'EvenStronger456!', 'confirm_password': 'EvenStronger456!',
    }, format='json')
    assert resp.status_code == 200, resp.data
    bearer(device_a, resp.data['tokens']['access'])
    assert device_a.get('/api/auth/profile/').status_code == 200
    assert device_b.get('/api/auth/profile/').status_code == 401


@pytest.mark.django_db
def test_tokens_without_version_claim_still_work_until_expiry(member):
    """Tokens minted before this release have no 'tv' claim → treated as 0."""
    from rest_framework_simplejwt.tokens import RefreshToken

    legacy = RefreshToken.for_user(member).access_token
    assert bearer(APIClient(), str(legacy)).get('/api/auth/profile/').status_code == 200


# ─── two-factor authentication ────────────────────────────────────────────


def _enroll(client):
    setup = client.post('/api/auth/mfa/setup/')
    assert setup.status_code == 200
    assert setup.data['qr_svg'].startswith('data:image/svg+xml')
    secret = setup.data['secret']
    resp = client.post('/api/auth/mfa/confirm/', {'code': pyotp.TOTP(secret).now()}, format='json')
    assert resp.status_code == 200, resp.data
    assert len(resp.data['recovery_codes']) == 10
    return secret, resp


def _next_code(secret):
    """A valid code for the next time-step (the current one is now 'used')."""
    totp = pyotp.TOTP(secret)
    return totp.at(time.time() + totp.interval)


@pytest.mark.django_db
def test_mfa_enrollment_and_two_step_login(member):
    client = APIClient()
    bearer(client, login(client).data['tokens']['access'])
    secret, confirm = _enroll(client)
    recovery = confirm.data['recovery_codes']
    assert AuditEvent.objects.filter(action='mfa.enabled').exists()

    # Password alone now yields a challenge, not tokens.
    fresh = APIClient()
    first = login(fresh)
    assert first.data['mfa_required'] is True and 'tokens' not in first.data
    assert 'mt_refresh' not in first.cookies

    bad = fresh.post('/api/auth/mfa/verify/', {'mfa_token': first.data['mfa_token'], 'code': '000000'}, format='json')
    assert bad.status_code == 401

    ok = fresh.post('/api/auth/mfa/verify/', {'mfa_token': first.data['mfa_token'],
                                              'code': _next_code(secret)}, format='json')
    assert ok.status_code == 200 and ok.data['tokens']['access'] and ok.cookies['mt_refresh'].value

    # A recovery code works exactly once.
    challenge = login(APIClient()).data['mfa_token']
    assert APIClient().post('/api/auth/mfa/verify/', {'mfa_token': challenge, 'code': recovery[0]},
                            format='json').status_code == 200
    challenge = login(APIClient()).data['mfa_token']
    assert APIClient().post('/api/auth/mfa/verify/', {'mfa_token': challenge, 'code': recovery[0]},
                            format='json').status_code == 401
    assert mfa.recovery_codes_remaining(member) == 9


@pytest.mark.django_db
def test_mfa_code_cannot_be_replayed(member):
    client = APIClient()
    bearer(client, login(client).data['tokens']['access'])
    secret, _ = _enroll(client)
    code = _next_code(secret)
    member.refresh_from_db()
    assert mfa.verify_second_factor(member, code) == 'totp'
    with pytest.raises(mfa.MFAError):
        mfa.verify_second_factor(member, code)


@pytest.mark.django_db
def test_mfa_lockout_after_repeated_failures(settings, member):
    settings.MFA_MAX_FAILURES = 3
    client = APIClient()
    bearer(client, login(client).data['tokens']['access'])
    secret, _ = _enroll(client)
    for _ in range(3):
        with pytest.raises(mfa.MFAError):
            mfa.verify_second_factor(member, '123456')
    with pytest.raises(mfa.MFALockedError):
        mfa.verify_second_factor(member, _next_code(secret))


@pytest.mark.django_db
def test_mfa_challenge_token_dies_with_session_revocation(member):
    client = APIClient()
    bearer(client, login(client).data['tokens']['access'])
    secret, _ = _enroll(client)
    challenge = login(APIClient()).data['mfa_token']
    User.objects.get(pk=member.pk).revoke_all_tokens()
    resp = APIClient().post('/api/auth/mfa/verify/', {'mfa_token': challenge, 'code': _next_code(secret)},
                            format='json')
    assert resp.status_code == 401


@pytest.mark.django_db
def test_mfa_disable_requires_code(member):
    client = APIClient()
    bearer(client, login(client).data['tokens']['access'])
    secret, confirm = _enroll(client)
    bearer(client, confirm.data['tokens']['access'])
    assert client.post('/api/auth/mfa/disable/', {'code': '000000'}, format='json').status_code == 400
    resp = client.post('/api/auth/mfa/disable/', {'code': _next_code(secret)}, format='json')
    assert resp.status_code == 200
    assert not mfa.has_confirmed_mfa(member)
    assert 'tokens' in login(APIClient()).data


@pytest.mark.django_db
def test_verification_link_does_not_bypass_mfa(member):
    from accounts.models import EmailVerificationToken

    client = APIClient()
    bearer(client, login(client).data['tokens']['access'])
    _enroll(client)
    token = EmailVerificationToken.objects.create(user=member)
    resp = APIClient().post('/api/auth/email/verify/', {'token': str(token.token)}, format='json')
    assert resp.status_code == 200
    assert resp.data.get('mfa_required') is True and 'tokens' not in resp.data


# ─── Django admin login requires the second factor ────────────────────────


@pytest.mark.django_db
def test_admin_site_login_requires_mfa(settings, client):
    settings.RBAC_REQUIRE_MFA = True
    admin = User.objects.create_superuser(email='root@example.com', password=PASSWORD)
    url = '/' + settings.ADMIN_URL + 'login/'

    resp = client.post(url, {'username': admin.email, 'password': PASSWORD})
    assert resp.status_code == 200 and b'two-factor' in resp.content.lower()

    secret, _ = mfa.start_enrollment(admin)[0], None
    mfa.confirm_enrollment(admin, pyotp.TOTP(secret).now())
    resp = client.post(url, {'username': admin.email, 'password': PASSWORD, 'otp_code': '000000'})
    assert resp.status_code == 200  # wrong code → form re-rendered
    resp = client.post(url, {'username': admin.email, 'password': PASSWORD,
                             'otp_code': _next_code(secret)})
    assert resp.status_code == 302


@pytest.mark.django_db
def test_logout_works_with_expired_access_token_and_kills_refresh(member):
    client = APIClient()
    resp = login(client)
    refresh_cookie = resp.cookies['mt_refresh'].value
    client.credentials(HTTP_AUTHORIZATION='Bearer expired.or.garbage')
    out = client.post('/api/auth/logout/')
    assert out.status_code == 200 and out.cookies['mt_refresh'].value == ''
    # The refresh token from that session is now blacklisted.
    replay = APIClient()
    replay.cookies['mt_refresh'] = refresh_cookie
    assert replay.post('/api/auth/token/refresh/', **XHR).status_code == 401


@pytest.mark.django_db
def test_login_ignores_stale_bearer_header(member):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION='Bearer expired.or.garbage')
    assert login(client).status_code == 200


def test_celery_tasks_bind_to_configured_app():
    # Regression: core/__init__.py must load the Celery app, otherwise
    # @shared_task uses Celery's default app and ignores CELERY_* settings
    # (in production, emails were queued to Redis with no worker to send them).
    from accounts.tasks import send_password_reset_email
    from core.celery import app

    assert send_password_reset_email.app is app
    assert send_password_reset_email.app.conf.task_always_eager is True


def test_password_reset_request_sends_email(member):
    from django.core import mail

    resp = APIClient().post('/api/auth/password/reset/', {'email': member.email}, format='json')
    assert resp.status_code == 200
    assert len(mail.outbox) == 1
    assert member.email in mail.outbox[0].to
    assert '/reset-password?token=' in mail.outbox[0].alternatives[0][0]
