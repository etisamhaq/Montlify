"""Permission helpers for the agents API.

Users only ever see their own conversations and runs. Holders of the
``view_user_content`` permission (support/admin roles) may *read* other
users' conversations; every such access is written to the audit log.
"""

from __future__ import annotations

from rest_framework import permissions

from accounts import audit
from accounts.permissions import user_has_privileged_perm


def can_view_user_content(request) -> bool:
    """Read-only cross-user access (no MFA check here; see _owner_or_audited)."""
    return (
        request.method in permissions.SAFE_METHODS
        and request.user.is_authenticated
        and request.user.has_perm('accounts.view_user_content')
    )


def _owner_or_audited(request, obj) -> bool:
    if obj.user_id == request.user.id:
        return True
    if request.method in permissions.SAFE_METHODS and user_has_privileged_perm(request, 'view_user_content'):
        audit.record('user_content.viewed', request=request, target=obj, owner_id=str(obj.user_id))
        return True
    return False


class IsConversationOwner(permissions.BasePermission):
    message = 'You do not have access to this conversation.'

    def has_object_permission(self, request, view, obj) -> bool:  # type: ignore[override]
        return _owner_or_audited(request, obj)


class IsRunOwner(permissions.BasePermission):
    message = 'You do not have access to this run.'

    def has_object_permission(self, request, view, obj) -> bool:  # type: ignore[override]
        return _owner_or_audited(request, obj)


class IsWorkflowAccessible(permissions.BasePermission):
    """Built-in workflows are readable by anyone authenticated; user-owned
    workflows are private to their owner."""

    def has_object_permission(self, request, view, obj) -> bool:  # type: ignore[override]
        if request.method in permissions.SAFE_METHODS and obj.is_builtin:
            return True
        return obj.owner_id == request.user.id
