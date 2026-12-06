"""JWT authentication that honours session revocation (``token_version``)."""

from __future__ import annotations

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed


class VersionedJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        # Tokens minted before token_version existed carry no claim → 0, which
        # matches the default, so they keep working until they expire.
        if int(validated_token.get('tv', 0)) != user.token_version:
            raise AuthenticationFailed('This session has been signed out.', code='token_revoked')
        return user
