"""
JWT issuing, revocation and the httpOnly refresh-token cookie.

- Every token carries ``tv`` (the user's ``token_version``) and ``mfa``
  (whether the login completed a second factor). Bumping ``token_version``
  revokes all of a user's tokens instantly (see authentication.py).
- The refresh token is never exposed to JavaScript: it is set as an
  ``HttpOnly`` cookie scoped to ``/api/auth/``. The SPA keeps only the
  short-lived access token, in memory.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken


def issue_tokens(user, *, mfa: bool = False) -> RefreshToken:
    refresh = RefreshToken.for_user(user)
    refresh['tv'] = user.token_version
    refresh['mfa'] = bool(mfa)
    return refresh


def _cookie_kwargs() -> Dict[str, Any]:
    return {
        'path': getattr(settings, 'AUTH_REFRESH_COOKIE_PATH', '/api/auth/'),
        'secure': bool(getattr(settings, 'AUTH_REFRESH_COOKIE_SECURE', not settings.DEBUG)),
        'httponly': True,
        'samesite': getattr(settings, 'AUTH_REFRESH_COOKIE_SAMESITE', 'Lax'),
    }


def cookie_name() -> str:
    return getattr(settings, 'AUTH_REFRESH_COOKIE_NAME', 'mt_refresh')


def set_refresh_cookie(response, refresh) -> None:
    lifetime = api_settings.REFRESH_TOKEN_LIFETIME
    response.set_cookie(
        cookie_name(), str(refresh),
        max_age=int(lifetime.total_seconds()),
        **_cookie_kwargs(),
    )


def clear_refresh_cookie(response) -> None:
    kw = _cookie_kwargs()
    response.delete_cookie(cookie_name(), path=kw['path'], samesite=kw['samesite'])


def session_response(user, *, mfa: bool, extra: Optional[Dict[str, Any]] = None,
                     status_code: int = status.HTTP_200_OK, request=None) -> Response:
    """Log ``user`` in: body carries the access token, cookie the refresh."""
    from .serializers import UserSerializer

    refresh = issue_tokens(user, mfa=mfa)
    body: Dict[str, Any] = {
        'user': UserSerializer(user, context={'request': request}).data,
        'tokens': {'access': str(refresh.access_token)},
    }
    if extra:
        body.update(extra)
    response = Response(body, status=status_code)
    set_refresh_cookie(response, refresh)
    return response


def login_response(user, *, request=None, extra: Optional[Dict[str, Any]] = None,
                   status_code: int = status.HTTP_200_OK) -> Response:
    """Finish a first-factor login: either a session, or an MFA challenge."""
    from .mfa import has_confirmed_mfa, make_mfa_token

    if has_confirmed_mfa(user):
        body = {'mfa_required': True, 'mfa_token': make_mfa_token(user)}
        if extra:
            body.update({k: v for k, v in extra.items() if k in ('is_new_user', 'needs_verification')})
        return Response(body, status=status.HTTP_200_OK)
    return session_response(user, mfa=False, extra=extra, status_code=status_code, request=request)


class VersionedTokenRefreshSerializer(TokenRefreshSerializer):
    """Refresh that also rejects revoked sessions (stale ``tv`` claim)."""

    def validate(self, attrs):
        refresh = self.token_class(attrs['refresh'])
        user_id = refresh.payload.get(api_settings.USER_ID_CLAIM)
        User = get_user_model()
        user = User.objects.filter(**{api_settings.USER_ID_FIELD: user_id}).first()
        if user is None or not user.is_active:
            raise AuthenticationFailed('No active account found for the given token.',
                                       code='no_active_account')
        if int(refresh.payload.get('tv', 0)) != user.token_version:
            raise AuthenticationFailed('This session has been signed out.', code='token_revoked')
        return super().validate(attrs)
