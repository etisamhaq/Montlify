from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
import logging

from google.oauth2 import id_token as google_id_token
from google.auth.transport import requests as google_requests

from .serializers import (
    UserSerializer, UserCreateSerializer, LoginSerializer,
    TokenSerializer, PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer, EmailVerificationSerializer,
    ChangePasswordSerializer, UserUpdateSerializer
)
from .models import PasswordResetToken, EmailVerificationToken
from . import audit
from .tokens import (
    VersionedTokenRefreshSerializer, clear_refresh_cookie, cookie_name,
    login_response, session_response, set_refresh_cookie,
)
from .permissions import token_has_mfa
from payments.models import UsageQuota
from rewards.services import RewardService
from .tasks import send_welcome_email, send_verification_email as send_verification_email_task, send_password_reset_email as send_password_reset_email_task

User = get_user_model()
logger = logging.getLogger(__name__)


# ── Rate-limit throttles ──────────────────────────────────────────

class PasswordResetThrottle(AnonRateThrottle):
    """5 password reset requests per hour per IP."""
    rate = '5/hour'
    scope = 'password_reset'


class ResendVerificationThrottle(AnonRateThrottle):
    """3 verification email resends per hour per IP."""
    rate = '3/hour'
    scope = 'resend_verification'


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserCreateSerializer
    permission_classes = [permissions.AllowAny]
    # No JWT check: a stale/expired access token in the header must not
    # block signing in, out, or recovering an account.
    authentication_classes = []
    # Dedicated bucket — isolated from the global anon throttle so background
    # requests can't cause a false 429 on sign-up.
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'register'

    def perform_create(self, serializer):
        user = serializer.save()

        # Create usage quota for new user
        UsageQuota.objects.create(user=user)

        # Grant signup bonus coins
        try:
            RewardService.grant_signup_bonus(user)
        except Exception as e:
            logger.error(f"Failed to grant signup bonus: {e}")

        # Process referral if user was referred
        if user.referred_by:
            try:
                RewardService.process_referral(user.referred_by, user)
            except Exception as e:
                logger.error(f"Failed to process referral: {e}")

        # Invalidate any old verification tokens
        EmailVerificationToken.objects.filter(user=user, used=False).update(used=True)

        # Send verification email
        token = EmailVerificationToken.objects.create(user=user)
        self._send_verification_email(user, token)

        # Queue welcome email via Celery
        try:
            send_welcome_email.delay(user.id)
        except Exception as e:
            logger.error(f"Failed to queue welcome email: {e}")

        return user

    def _send_verification_email(self, user, token):
        """Queue verification email via Celery for async delivery."""
        try:
            send_verification_email_task.delay(user.id, str(token.token))
            logger.info(f"Queued verification email for {user.email}")
        except Exception as e:
            logger.error(f"Failed to queue verification email for {user.email}: {e}")
            # Fallback: send synchronously if Celery is down
            self._send_verification_email_sync(user, token)

    def _send_verification_email_sync(self, user, token):
        """Synchronous fallback for verification email."""
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        verify_url = f"{frontend_url}/verify-email?token={token.token}"

        subject = 'Verify your email — Montlify'
        message = render_to_string('emails/verify_email.html', {
            'user': user,
            'verify_url': verify_url,
        })

        try:
            send_mail(
                subject,
                '',
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                html_message=message,
                fail_silently=False,
            )
            logger.info(f"Verification email sent (sync) to {user.email}")
        except Exception as e:
            logger.error(f"Failed to send verification email to {user.email}: {e}")

    def create(self, request, *args, **kwargs):
        # Log registration attempt without sensitive data
        safe_data = {k: v for k, v in request.data.items() if k not in ('password', 'password_confirm', 'password2')}
        logger.info(f"Registration request from: {safe_data.get('email', 'unknown')}")
        serializer = self.get_serializer(data=request.data)

        if not serializer.is_valid():
            logger.error(f"Validation errors: {serializer.errors}")
            # Format error messages for better display
            formatted_errors = {}
            for field, errors in serializer.errors.items():
                if field == 'password':
                    # Combine password errors into a single message
                    formatted_errors[field] = ' '.join([str(error) for error in errors])
                else:
                    formatted_errors[field] = errors[0] if isinstance(errors, list) else errors
            return Response(formatted_errors, status=status.HTTP_400_BAD_REQUEST)

        user = self.perform_create(serializer)

        # Sign the new user in — they'll see a verification reminder.
        return session_response(user, mfa=False, request=request, status_code=status.HTTP_201_CREATED, extra={
            'needs_verification': True,
            'message': 'Registration successful! Please check your email to verify your account.',
        })


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    # No JWT check: a stale/expired access token in the header must not
    # block signing in, out, or recovering an account.
    authentication_classes = []
    serializer_class = LoginSerializer
    # Dedicated bucket — isolated from the global anon throttle so invisible
    # background requests (React Query retries, token refreshes, cold-start
    # page reloads) can't drain the budget and cause a false "too many
    # requests" on sign-in.
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data['user']
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])

        extra = {}
        if not user.is_verified:
            extra['needs_verification'] = True
            extra['message'] = 'Please verify your email address to unlock all features.'

        # Users with 2FA get an MFA challenge instead of tokens.
        return login_response(user, request=request, extra=extra)


class CookieTokenRefreshView(APIView):
    """Exchange the httpOnly refresh cookie for a new access token.

    The refresh token rotates on every call (old one blacklisted) and the new
    one is written back to the cookie. A refresh token in the JSON body is
    accepted only while ``AUTH_ALLOW_BODY_REFRESH`` is on — it lets clients
    that still hold a localStorage token migrate to the cookie once.
    """
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        from rest_framework.exceptions import AuthenticationFailed, ValidationError
        from rest_framework_simplejwt.exceptions import TokenError

        raw = request.COOKIES.get(cookie_name())
        from_cookie = bool(raw)
        if not raw and getattr(settings, 'AUTH_ALLOW_BODY_REFRESH', False):
            raw = request.data.get('refresh')
        if not raw:
            return Response({'detail': 'Not signed in.', 'code': 'no_refresh_token'},
                            status=status.HTTP_401_UNAUTHORIZED)
        # CSRF defence in depth (cookie is also SameSite): browsers can't send
        # this header cross-site without a CORS preflight we'd reject.
        if from_cookie and request.headers.get('X-Requested-With') != 'XMLHttpRequest':
            return Response({'detail': 'Missing X-Requested-With header.'},
                            status=status.HTTP_403_FORBIDDEN)

        serializer = VersionedTokenRefreshSerializer(data={'refresh': raw})
        try:
            serializer.is_valid(raise_exception=True)
        except (TokenError, AuthenticationFailed, ValidationError) as exc:
            detail = getattr(exc, 'detail', None) or str(exc)
            response = Response({'detail': str(detail), 'code': 'token_not_valid'},
                                status=status.HTTP_401_UNAUTHORIZED)
            clear_refresh_cookie(response)
            return response

        data = serializer.validated_data
        response = Response({'access': data['access']})
        if 'refresh' in data:
            set_refresh_cookie(response, data['refresh'])
        return response


class LogoutView(APIView):
    """Sign out this device: blacklist the refresh token and clear the cookie.

    Works even with an expired access token (the cookie is what matters).
    """
    permission_classes = [permissions.AllowAny]
    # No JWT check: a stale/expired access token in the header must not
    # block signing in, out, or recovering an account.
    authentication_classes = []

    def post(self, request):
        raw = request.COOKIES.get(cookie_name()) or request.data.get('refresh_token')
        if raw:
            try:
                RefreshToken(raw).blacklist()
            except Exception:
                pass  # already invalid/expired — nothing to revoke
        response = Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)
        clear_refresh_cookie(response)
        return response


class LogoutAllView(APIView):
    """Sign out everywhere: revoke every token issued to this user."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        request.user.revoke_all_tokens()
        audit.record('auth.sessions_revoked', request=request, target=request.user, scope='self')
        response = Response({'message': 'Signed out of all devices.'})
        clear_refresh_cookie(response)
        return response


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserSerializer

    def update(self, request, *args, **kwargs):
        # Validate/save with UserUpdateSerializer, but ALWAYS respond with the
        # full UserSerializer so the client keeps every field (id, email,
        # is_pro, usage_*, referral_*, ...) and gets the absolute avatar URL.
        # Returning the slim update serializer would strip fields the SPA
        # replaces its user object with, breaking pages that read them.
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        full = UserSerializer(self.get_object(), context=self.get_serializer_context())
        return Response(full.data)


class UsageInfoView(APIView):
    """Get detailed usage information for the authenticated user"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        usage_info = user.get_usage_info()

        # Add list of premium tool slugs for the frontend
        usage_info['free_tool_slugs'] = settings.FREE_TOOL_SLUGS
        usage_info['premium_tool_slugs'] = settings.PREMIUM_TOOL_SLUGS

        return Response(usage_info)


class PasswordResetRequestView(generics.GenericAPIView):
    serializer_class = PasswordResetRequestSerializer
    permission_classes = [permissions.AllowAny]
    # No JWT check: a stale/expired access token in the header must not
    # block signing in, out, or recovering an account.
    authentication_classes = []
    throttle_classes = [PasswordResetThrottle]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']

        # Always return success to prevent email enumeration
        try:
            user = User.objects.get(email=email)

            # Invalidate any previous unused reset tokens
            PasswordResetToken.objects.filter(user=user, used=False).update(used=True)

            # Create fresh token
            token = PasswordResetToken.objects.create(user=user)

            # Send reset email
            self._send_reset_email(user, token)
        except User.DoesNotExist:
            # Don't reveal that user doesn't exist
            logger.info(f"Password reset requested for non-existent email: {email}")

        return Response({
            'message': 'If an account exists with this email, you will receive a password reset link shortly.'
        })

    def _send_reset_email(self, user, token):
        """Queue password reset email via Celery for async delivery."""
        try:
            send_password_reset_email_task.delay(user.id, str(token.token))
            logger.info(f"Queued password reset email for {user.email}")
        except Exception as e:
            logger.error(f"Failed to queue reset email for {user.email}: {e}")
            # Fallback: send synchronously if Celery is down
            self._send_reset_email_sync(user, token)

    def _send_reset_email_sync(self, user, token):
        """Synchronous fallback for password reset email."""
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        reset_url = f"{frontend_url}/reset-password?token={token.token}"

        subject = 'Reset your password — Montlify'
        message = render_to_string('emails/password_reset.html', {
            'user': user,
            'reset_url': reset_url,
        })

        try:
            send_mail(
                subject,
                '',
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                html_message=message,
                fail_silently=False,
            )
            logger.info(f"Password reset email sent (sync) to {user.email}")
        except Exception as e:
            logger.error(f"Failed to send password reset email to {user.email}: {e}")


class PasswordResetConfirmView(generics.GenericAPIView):
    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [permissions.AllowAny]
    # No JWT check: a stale/expired access token in the header must not
    # block signing in, out, or recovering an account.
    authentication_classes = []

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reset_token = serializer.validated_data['reset_token']
        password = serializer.validated_data['password']

        # Update password
        user = reset_token.user
        user.set_password(password)
        user.save()
        # A reset means the password may have been compromised: end every session.
        user.revoke_all_tokens()

        # Mark token as used
        reset_token.used = True
        reset_token.save()
        audit.record('auth.password_reset', request=request, actor=user, target=user)

        return Response({
            'message': 'Password reset successful. You can now login with your new password.'
        })


class EmailVerificationView(generics.GenericAPIView):
    serializer_class = EmailVerificationSerializer
    permission_classes = [permissions.AllowAny]
    # No JWT check: a stale/expired access token in the header must not
    # block signing in, out, or recovering an account.
    authentication_classes = []

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        verification_token = serializer.context['verification_token']
        user = verification_token.user

        # Verify user
        user.is_verified = True
        user.save(update_fields=['is_verified'])

        # Mark token as used
        verification_token.used = True
        verification_token.save()

        # Sign the user in so the frontend can update its state (2FA users
        # get a challenge instead — a verification link must not bypass MFA).
        return login_response(user, request=request, extra={'message': 'Email verified successfully!'})


class ChangePasswordView(generics.GenericAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        # Sign out every other device; keep this one signed in with new tokens.
        user.revoke_all_tokens()
        audit.record('auth.password_changed', request=request, target=user)
        return session_response(user, mfa=token_has_mfa(request), request=request,
                                extra={'message': 'Password changed successfully.'})


class ResendVerificationEmailView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ResendVerificationThrottle]

    def post(self, request):
        # Support both authenticated users and unauthenticated with email
        user = None
        if request.user and request.user.is_authenticated:
            user = request.user
        else:
            email = request.data.get('email')
            if email:
                try:
                    user = User.objects.get(email=email)
                except User.DoesNotExist:
                    pass

        if not user:
            # Don't reveal if email exists
            return Response({
                'message': 'If an account exists, a verification email has been sent.'
            })

        if user.is_verified:
            return Response({
                'message': 'Email is already verified.'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Invalidate old tokens
        EmailVerificationToken.objects.filter(user=user, used=False).update(used=True)

        # Create new verification token
        token = EmailVerificationToken.objects.create(user=user)

        # Build email
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        verify_url = f"{frontend_url}/verify-email?token={token.token}"

        subject = 'Verify your email — Montlify'
        message = render_to_string('emails/verify_email.html', {
            'user': user,
            'verify_url': verify_url,
        })

        try:
            send_mail(
                subject,
                '',
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                html_message=message,
                fail_silently=False,
            )
            logger.info(f"Resent verification email to {user.email}")
            return Response({
                'message': 'Verification email sent! Please check your inbox.'
            })
        except Exception as e:
            logger.error(f"Failed to resend verification email to {user.email}: {e}")
            return Response({
                'error': 'Failed to send email. Please try again later.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GoogleAuthView(APIView):
    """
    Handle Google OAuth sign-in / sign-up.
    Accepts a Google ID token (credential) from the frontend, verifies it
    with Google, and either logs in an existing user or creates a new one.
    """
    permission_classes = [permissions.AllowAny]
    # No JWT check: a stale/expired access token in the header must not
    # block signing in, out, or recovering an account.
    authentication_classes = []
    # Share the 'login' bucket — same isolation rationale as LoginView.
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        credential = request.data.get('credential')
        if not credential:
            return Response(
                {'error': 'Google credential is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Verify the Google ID token
        client_id = settings.GOOGLE_OAUTH_CLIENT_ID
        if not client_id:
            logger.error("GOOGLE_OAUTH_CLIENT_ID is not configured")
            return Response(
                {'error': 'Google authentication is not configured on the server.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        try:
            idinfo = google_id_token.verify_oauth2_token(
                credential,
                google_requests.Request(),
                client_id,
            )
        except ValueError as e:
            logger.warning(f"Google token verification failed: {e}")
            return Response(
                {'error': 'Invalid Google token. Please try again.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Extract user info from verified token
        google_user_id = idinfo['sub']
        email = idinfo.get('email')
        email_verified = idinfo.get('email_verified', False)
        first_name = idinfo.get('given_name', '')
        last_name = idinfo.get('family_name', '')
        avatar_url = idinfo.get('picture', '')

        if not email:
            return Response(
                {'error': 'Email not provided by Google. Please use an account with an email.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Try to find existing user by google_id or email
        user = None
        is_new_user = False

        # First check by google_id
        try:
            user = User.objects.get(google_id=google_user_id)
        except User.DoesNotExist:
            pass

        # Then check by email
        if not user:
            try:
                user = User.objects.get(email=email)
                # Link Google account to existing email-based account
                user.google_id = google_user_id
                if email_verified and not user.is_verified:
                    user.is_verified = True
                user.save(update_fields=['google_id', 'is_verified'])
                logger.info(f"Linked Google account to existing user: {email}")
            except User.DoesNotExist:
                pass

        # Create new user if not found
        if not user:
            is_new_user = True
            user = User.objects.create_user(
                email=email,
                password=None,  # No password for OAuth users
                first_name=first_name,
                last_name=last_name,
                google_id=google_user_id,
                is_verified=email_verified,
            )
            logger.info(f"Created new user via Google OAuth: {email}")

            # Create usage quota for new user
            UsageQuota.objects.create(user=user)

            # Grant signup bonus coins
            try:
                RewardService.grant_signup_bonus(user)
            except Exception as e:
                logger.error(f"Failed to grant signup bonus for Google user: {e}")

        # Update last login
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])

        if not user.is_active:
            return Response({'error': 'This account has been disabled.'},
                            status=status.HTTP_403_FORBIDDEN)

        return login_response(user, request=request, extra={'is_new_user': is_new_user})