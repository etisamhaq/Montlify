"""
Reusable DRF permission classes for roles, plans and ownership.

    permission_classes = [IsAuthenticated, HasPerm('moderate_community')]
    permission_classes = [IsAuthenticated, RequiresFeature('premium_tools')]

``HasPerm`` also enforces MFA for privileged actions when
``settings.RBAC_REQUIRE_MFA`` is on: the request's access token must come
from a login that completed a second factor.
"""

from __future__ import annotations

from django.conf import settings
from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied

from .entitlements import has_feature
from .rbac import perm


def token_has_mfa(request) -> bool:
    token = getattr(request, 'auth', None)
    try:
        return bool(token and token.get('mfa', False))
    except AttributeError:
        return False


def require_mfa_if_enabled(request) -> None:
    """Raise 403 (code ``mfa_required``) if privileged access needs MFA."""
    if not getattr(settings, 'RBAC_REQUIRE_MFA', False):
        return
    if token_has_mfa(request):
        return
    raise PermissionDenied(detail={
        'detail': 'Two-factor authentication is required for this action. Enable it in '
                  'Settings → Security, then sign in again.',
        'code': 'mfa_required',
    })


def user_has_privileged_perm(request, codename: str) -> bool:
    """Object-level helper for views: perm + MFA check, without raising for
    the perm (returns False) but raising if only MFA is missing."""
    user = request.user
    if not (user and user.is_authenticated and user.has_perm(perm(codename))):
        return False
    require_mfa_if_enabled(request)
    return True


def HasPerm(*codenames: str):
    """Permission class requiring every listed ``accounts`` permission."""
    full = [perm(c) for c in codenames]

    class _HasPerm(permissions.BasePermission):
        message = 'You do not have permission to perform this action.'

        def has_permission(self, request, view):
            user = request.user
            if not (user and user.is_authenticated and user.has_perms(full)):
                return False
            require_mfa_if_enabled(request)
            return True

    _HasPerm.__name__ = 'HasPerm_' + '_'.join(codenames)
    return _HasPerm


def HasPermOrReadOnly(*codenames: str):
    base = HasPerm(*codenames)

    class _HasPermOrReadOnly(base):
        def has_permission(self, request, view):
            if request.method in permissions.SAFE_METHODS:
                return True
            return super().has_permission(request, view)

    _HasPermOrReadOnly.__name__ = 'HasPermOrReadOnly_' + '_'.join(codenames)
    return _HasPermOrReadOnly


def RequiresFeature(feature: str, message: str = 'This is a Pro feature. Upgrade to unlock it.'):
    """Permission class requiring a plan feature (see accounts.entitlements)."""

    class _RequiresFeature(permissions.BasePermission):
        def has_permission(self, request, view):
            user = request.user
            return bool(user and user.is_authenticated and has_feature(user, feature))

    _RequiresFeature.message = message
    _RequiresFeature.__name__ = f'RequiresFeature_{feature}'
    return _RequiresFeature
