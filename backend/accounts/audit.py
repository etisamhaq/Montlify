"""Write helpers for the append-only audit log (accounts.models.AuditEvent)."""

from __future__ import annotations

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


def client_ip(request) -> Optional[str]:
    if request is None:
        return None
    # Render / Vercel put the real client first in X-Forwarded-For.
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if forwarded:
        return forwarded.split(',')[0].strip() or None
    return request.META.get('REMOTE_ADDR') or None


def record(action: str, *, request=None, actor=None, target=None, **metadata: Any) -> None:
    """Append an audit event. Never raises — auditing must not break the action.

    ``actor`` defaults to ``request.user``. ``target`` may be any model
    instance (its class name, pk and str() are stored).
    """
    from .models import AuditEvent

    try:
        if actor is None and request is not None:
            user = getattr(request, 'user', None)
            actor = user if getattr(user, 'is_authenticated', False) else None
        AuditEvent.objects.create(
            actor=actor,
            actor_email=getattr(actor, 'email', '') or '',
            action=action,
            target_type=type(target).__name__ if target is not None else '',
            target_id=str(getattr(target, 'pk', '') or '') if target is not None else '',
            target_repr=str(target)[:255] if target is not None else '',
            metadata=metadata,
            ip_address=client_ip(request),
            user_agent=(request.META.get('HTTP_USER_AGENT', '')[:255] if request is not None else ''),
        )
    except Exception:  # noqa: BLE001
        logger.exception('Failed to write audit event %s', action)
