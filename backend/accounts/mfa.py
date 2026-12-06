"""
TOTP two-factor authentication (Google Authenticator, 1Password, Authy, ...).

- Secrets are encrypted at rest (Fernet, key derived from settings).
- Codes are accepted within ±1 time-step and can't be replayed.
- 10 single-use recovery codes are issued on enrollment, stored hashed.
- Login is two-step: password → short-lived signed ``mfa_token`` → code.
- Repeated wrong codes lock the second factor for a while (per user).
"""

from __future__ import annotations

import secrets
import time
from typing import List, Optional, Tuple

import pyotp
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.core import signing
from django.core.cache import cache
from django.utils import timezone

from .models import MFADevice

ISSUER = 'Montlify'
_MFA_TOKEN_SALT = 'accounts.mfa.login'
RECOVERY_CODE_COUNT = 10


class MFAError(Exception):
    pass


class MFALockedError(MFAError):
    pass


# ─── secret storage ───────────────────────────────────────────────────────


def _fernet():
    import base64
    import hashlib

    from cryptography.fernet import Fernet

    raw = getattr(settings, 'MFA_ENCRYPTION_KEY', '') or settings.SECRET_KEY
    key = base64.urlsafe_b64encode(hashlib.sha256(('mfa:' + raw).encode()).digest())
    return Fernet(key)


def _encrypt(secret: str) -> str:
    return _fernet().encrypt(secret.encode()).decode()


def _decrypt(token: str) -> str:
    return _fernet().decrypt(token.encode()).decode()


# ─── queries ──────────────────────────────────────────────────────────────


def get_device(user) -> Optional[MFADevice]:
    return MFADevice.objects.filter(user=user).first()


def has_confirmed_mfa(user) -> bool:
    return MFADevice.objects.filter(user=user, confirmed=True).exists()


# ─── enrollment ───────────────────────────────────────────────────────────


def start_enrollment(user) -> Tuple[str, str, str]:
    """Create (or replace an unconfirmed) device. Returns (secret, uri, qr_svg_data_uri)."""
    import segno

    device = get_device(user)
    if device and device.confirmed:
        raise MFAError('Two-factor authentication is already enabled.')
    secret = pyotp.random_base32()
    MFADevice.objects.update_or_create(
        user=user,
        defaults={'secret_encrypted': _encrypt(secret), 'confirmed': False,
                  'recovery_codes': [], 'last_used_step': 0},
    )
    uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=ISSUER)
    qr = segno.make(uri, error='m').svg_data_uri(scale=5, border=2)
    return secret, uri, qr


def _new_recovery_codes() -> Tuple[List[str], List[str]]:
    plain = [f'{secrets.token_hex(2)}-{secrets.token_hex(2)}-{secrets.token_hex(2)}'
             for _ in range(RECOVERY_CODE_COUNT)]
    return plain, [make_password(c) for c in plain]


def confirm_enrollment(user, code: str) -> List[str]:
    device = get_device(user)
    if device is None:
        raise MFAError('Start two-factor setup first.')
    if device.confirmed:
        raise MFAError('Two-factor authentication is already enabled.')
    if not _verify_totp(device, code):
        raise MFAError('Invalid code. Check the time on your phone and try again.')
    plain, hashed = _new_recovery_codes()
    device.confirmed = True
    device.confirmed_at = timezone.now()
    device.recovery_codes = hashed
    device.save()
    return plain


def regenerate_recovery_codes(user, code: str) -> List[str]:
    device = _require_confirmed(user)
    verify_second_factor(user, code, allow_recovery=False)
    plain, hashed = _new_recovery_codes()
    device.refresh_from_db()
    device.recovery_codes = hashed
    device.save(update_fields=['recovery_codes'])
    return plain


def disable(user, code: str) -> None:
    _require_confirmed(user)
    verify_second_factor(user, code)
    MFADevice.objects.filter(user=user).delete()


def _require_confirmed(user) -> MFADevice:
    device = get_device(user)
    if device is None or not device.confirmed:
        raise MFAError('Two-factor authentication is not enabled.')
    return device


# ─── verification ─────────────────────────────────────────────────────────


def _normalize(code: str) -> str:
    return (code or '').strip().replace(' ', '').lower()


def _verify_totp(device: MFADevice, code: str) -> bool:
    code = _normalize(code)
    if not (code.isdigit() and len(code) == 6):
        return False
    try:
        secret = _decrypt(device.secret_encrypted)
    except Exception:  # key rotated (SECRET_KEY / MFA_ENCRYPTION_KEY changed)
        import logging
        logging.getLogger(__name__).error(
            'Cannot decrypt MFA secret for user %s; the encryption key changed. '
            'A superuser must reset this device in the admin.', device.user_id)
        return False
    totp = pyotp.TOTP(secret)
    now = time.time()
    for offset in (-1, 0, 1):
        at = now + offset * totp.interval
        if secrets.compare_digest(totp.at(at), code):
            step = int(at) // totp.interval
            # Atomic replay guard: only one request can advance past `step`.
            updated = MFADevice.objects.filter(
                pk=device.pk, last_used_step__lt=step,
            ).update(last_used_step=step)
            return bool(updated)
    return False


def _verify_recovery(device: MFADevice, code: str) -> bool:
    code = _normalize(code)
    if not code or code.isdigit():
        return False
    remaining = list(device.recovery_codes or [])
    for i, hashed in enumerate(remaining):
        if check_password(code, hashed):
            remaining.pop(i)
            device.recovery_codes = remaining
            device.save(update_fields=['recovery_codes'])
            return True
    return False


def _lock_key(user) -> str:
    return f'mfa:fail:{user.pk}'


def verify_second_factor(user, code: str, *, allow_recovery: bool = True) -> str:
    """Check a TOTP or recovery code. Returns 'totp' or 'recovery_code'.

    Raises MFALockedError after too many failures, MFAError on a wrong code.
    """
    max_fail = int(getattr(settings, 'MFA_MAX_FAILURES', 5))
    lock_seconds = int(getattr(settings, 'MFA_LOCKOUT_SECONDS', 900))
    failures = cache.get(_lock_key(user), 0)
    if failures >= max_fail:
        raise MFALockedError('Too many incorrect codes. Try again in 15 minutes.')

    device = _require_confirmed(user)
    if _verify_totp(device, code):
        cache.delete(_lock_key(user))
        return 'totp'
    if allow_recovery and _verify_recovery(device, code):
        cache.delete(_lock_key(user))
        return 'recovery_code'

    cache.set(_lock_key(user), failures + 1, lock_seconds)
    raise MFAError('Invalid authentication code.')


def recovery_codes_remaining(user) -> int:
    device = get_device(user)
    return len(device.recovery_codes or []) if device and device.confirmed else 0


# ─── login challenge token ────────────────────────────────────────────────


def make_mfa_token(user) -> str:
    return signing.dumps({'uid': str(user.pk), 'tv': user.token_version}, salt=_MFA_TOKEN_SALT)


def read_mfa_token(token: str):
    """Return the user for a valid, unexpired challenge token, else raise MFAError."""
    max_age = int(getattr(settings, 'MFA_LOGIN_TOKEN_MAX_AGE', 300))
    try:
        data = signing.loads(token or '', salt=_MFA_TOKEN_SALT, max_age=max_age)
    except signing.SignatureExpired:
        raise MFAError('Your sign-in session expired. Please sign in again.')
    except signing.BadSignature:
        raise MFAError('Invalid sign-in session. Please sign in again.')
    user = get_user_model().objects.filter(pk=data.get('uid'), is_active=True).first()
    if user is None or user.token_version != data.get('tv'):
        raise MFAError('Invalid sign-in session. Please sign in again.')
    return user
