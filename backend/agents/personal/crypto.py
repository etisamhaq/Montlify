"""Encrypt OAuth tokens and OAuth state at rest (Fernet: AES-128-CBC + HMAC).

The key is ``CONNECTOR_ENCRYPTION_KEY`` (a Fernet key) if set, otherwise one
derived from ``SECRET_KEY``. Changing the key makes stored tokens unreadable;
users then reconnect, nothing else breaks.
"""

from __future__ import annotations

import base64
import hashlib
import json
from typing import Any, Optional

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


class DecryptError(ValueError):
    pass


def _fernet() -> Fernet:
    key = getattr(settings, 'CONNECTOR_ENCRYPTION_KEY', '') or ''
    if not key:
        digest = hashlib.sha256(f'montlify-connectors:{settings.SECRET_KEY}'.encode()).digest()
        key = base64.urlsafe_b64encode(digest).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt(text: str) -> str:
    return _fernet().encrypt((text or '').encode()).decode() if text else ''


def decrypt(token: str, *, max_age: Optional[int] = None) -> str:
    if not token:
        return ''
    try:
        return _fernet().decrypt(token.encode(), ttl=max_age).decode()
    except (InvalidToken, ValueError) as exc:
        raise DecryptError('could not decrypt') from exc


def seal(data: Any, ) -> str:
    return encrypt(json.dumps(data, separators=(',', ':')))


def unseal(token: str, *, max_age: int) -> Any:
    return json.loads(decrypt(token, max_age=max_age))
