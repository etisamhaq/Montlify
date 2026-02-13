from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
import logging

from .serializers import (
    UserSerializer, UserCreateSerializer, LoginSerializer,
    TokenSerializer, PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer, EmailVerificationSerializer,
    ChangePasswordSerializer, UserUpdateSerializer
)
from .models import PasswordResetToken, EmailVerificationToken
from payments.models import UsageQuota
from rewards.services import RewardService

User = get_user_model()
logger = logging.getLogger(__name__)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserCreateSerializer
    permission_classes = [permissions.AllowAny]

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

        # Send verification email
        token = EmailVerificationToken.objects.create(user=user)
        self.send_verification_email(user, token)

        return user

    def send_verification_email(self, user, token):
        subject = 'Verify your email address'
        message = render_to_string('emails/verify_email.html', {
            'user': user,
            'token': token.token,
            'domain': self.request.get_host(),
            'protocol': 'https' if self.request.is_secure() else 'http'
        })

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                html_message=message,
                fail_silently=False,
            )
        except Exception as e:
            logger.error(f"Failed to send verification email: {e}")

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

        # Generate tokens
        refresh = RefreshToken.for_user(user)

        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            },
            'message': 'Registration successful. Please check your email to verify your account.'
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = LoginSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data['user']
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])

        refresh = RefreshToken.for_user(user)

        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        })


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh_token')
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)
        except Exception:
            return Response({'error': 'Invalid token'}, status=status.HTTP_400_BAD_REQUEST)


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

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        user = User.objects.get(email=email)

        # Create reset token
        token = PasswordResetToken.objects.create(user=user)

        # Send reset email
        self.send_reset_email(user, token)

        return Response({
            'message': 'Password reset email sent. Please check your inbox.'
        })

    def send_reset_email(self, user, token):
        subject = 'Reset your password'
        message = render_to_string('emails/password_reset.html', {
            'user': user,
            'token': token.token,
            'domain': self.request.get_host(),
            'protocol': 'https' if self.request.is_secure() else 'http'
        })

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                html_message=message,
                fail_silently=False,
            )
        except Exception as e:
            logger.error(f"Failed to send password reset email: {e}")


class PasswordResetConfirmView(generics.GenericAPIView):
    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reset_token = serializer.validated_data['reset_token']
        password = serializer.validated_data['password']

        # Update password
        user = reset_token.user
        user.set_password(password)
        user.save()

        # Mark token as used
        reset_token.used = True
        reset_token.save()

        return Response({
            'message': 'Password reset successful. You can now login with your new password.'
        })


class EmailVerificationView(generics.GenericAPIView):
    serializer_class = EmailVerificationSerializer
    permission_classes = [permissions.AllowAny]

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

        return Response({
            'message': 'Email verified successfully.'
        })


class ChangePasswordView(generics.GenericAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()

        return Response({
            'message': 'Password changed successfully.'
        })


class ResendVerificationEmailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user

        if user.is_verified:
            return Response({
                'message': 'Email is already verified.'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Create new verification token
        token = EmailVerificationToken.objects.create(user=user)

        # Send verification email
        subject = 'Verify your email address'
        message = render_to_string('emails/verify_email.html', {
            'user': user,
            'token': token.token,
            'domain': request.get_host(),
            'protocol': 'https' if request.is_secure() else 'http'
        })

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                html_message=message,
                fail_silently=False,
            )
            return Response({
                'message': 'Verification email sent. Please check your inbox.'
            })
        except Exception as e:
            logger.error(f"Failed to send verification email: {e}")
            return Response({
                'error': 'Failed to send email. Please try again later.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)