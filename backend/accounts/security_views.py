"""Account security endpoints: two-factor authentication (TOTP)."""

from __future__ import annotations

from django.conf import settings
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import audit, mfa
from .rbac import is_privileged
from .tokens import session_response


def _code(request) -> str:
    return str(request.data.get('code') or '')


def _error(exc: Exception, http_status=status.HTTP_400_BAD_REQUEST) -> Response:
    if isinstance(exc, mfa.MFALockedError):
        http_status = status.HTTP_429_TOO_MANY_REQUESTS
    return Response({'detail': str(exc)}, status=http_status)


class MFAStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        device = mfa.get_device(request.user)
        enabled = bool(device and device.confirmed)
        return Response({
            'enabled': enabled,
            'confirmed_at': device.confirmed_at if enabled else None,
            'recovery_codes_remaining': mfa.recovery_codes_remaining(request.user),
            # Staff must enable 2FA before privileged actions work.
            'required': bool(getattr(settings, 'RBAC_REQUIRE_MFA', False)) and is_privileged(request.user),
        })


class MFASetupView(APIView):
    """Step 1: create a secret and return the QR code to scan."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            secret, uri, qr = mfa.start_enrollment(request.user)
        except mfa.MFAError as exc:
            return _error(exc)
        return Response({'secret': secret, 'otpauth_uri': uri, 'qr_svg': qr})


class MFAConfirmView(APIView):
    """Step 2: confirm with a code; returns recovery codes (shown once).

    Enabling 2FA signs out every other device and upgrades this session to an
    MFA session (the user just proved possession of the authenticator).
    """
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'mfa'

    def post(self, request):
        try:
            codes = mfa.confirm_enrollment(request.user, _code(request))
        except mfa.MFAError as exc:
            return _error(exc)
        request.user.revoke_all_tokens()
        audit.record('mfa.enabled', request=request, target=request.user)
        return session_response(request.user, mfa=True, request=request,
                                extra={'recovery_codes': codes})


class MFADisableView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'mfa'

    def post(self, request):
        try:
            mfa.disable(request.user, _code(request))
        except mfa.MFAError as exc:
            return _error(exc)
        request.user.revoke_all_tokens()
        audit.record('mfa.disabled', request=request, target=request.user)
        return session_response(request.user, mfa=False, request=request,
                                extra={'message': 'Two-factor authentication disabled.'})


class MFARecoveryCodesView(APIView):
    """Replace all recovery codes (requires a current authenticator code)."""
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'mfa'

    def post(self, request):
        try:
            codes = mfa.regenerate_recovery_codes(request.user, _code(request))
        except mfa.MFAError as exc:
            return _error(exc)
        audit.record('mfa.recovery_codes_regenerated', request=request, target=request.user)
        return Response({'recovery_codes': codes})


class MFALoginVerifyView(APIView):
    """Second login step: ``{mfa_token, code}`` → session (access + cookie)."""
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'mfa'

    def post(self, request):
        try:
            user = mfa.read_mfa_token(request.data.get('mfa_token'))
            method = mfa.verify_second_factor(user, _code(request))
        except mfa.MFAError as exc:
            return _error(exc, status.HTTP_401_UNAUTHORIZED)
        if method == 'recovery_code':
            audit.record('mfa.recovery_code_used', request=request, actor=user, target=user,
                         remaining=mfa.recovery_codes_remaining(user))
        extra = {}
        if not user.is_verified:
            extra['needs_verification'] = True
        return session_response(user, mfa=True, request=request, extra=extra)
