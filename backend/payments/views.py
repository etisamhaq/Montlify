from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import logging

from .models import Subscription, Payment, UsageQuota, Invoice
from .serializers import (
    SubscriptionSerializer, PaymentSerializer, UsageQuotaSerializer,
    InvoiceSerializer, CreateSubscriptionSerializer, CancelSubscriptionSerializer
)
from .polar_service import PolarService

User = get_user_model()
logger = logging.getLogger(__name__)


class SubscriptionView(generics.RetrieveAPIView):
    """Get current user's subscription"""
    serializer_class = SubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        try:
            return self.request.user.subscription
        except Subscription.DoesNotExist:
            from django.http import Http404
            raise Http404("No active subscription found")


class CreateSubscriptionView(generics.GenericAPIView):
    """Create a new subscription"""
    serializer_class = CreateSubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        product_id = serializer.validated_data['product_id']

        try:
            # Create Polar checkout session
            success_url = request.build_absolute_uri('/dashboard?subscription=success')
            checkout = PolarService().create_checkout_session(
                user, product_id, success_url
            )

            # Return checkout URL for frontend redirect
            # Subscription will be created via webhook after successful payment

            return Response({
                'checkout_url': checkout['url'],
                'checkout_id': checkout['id'],
                'message': 'Checkout session created successfully'
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class CancelSubscriptionView(generics.GenericAPIView):
    """Cancel user's subscription"""
    serializer_class = CancelSubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user

        try:
            subscription = user.subscription
            if not subscription or subscription.status != 'active':
                return Response({
                    'error': 'No active subscription found'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Cancel on Polar
            polar_subscription = PolarService().cancel_subscription(
                subscription.polar_subscription_id
            )

            # Update local subscription
            subscription.status = 'cancelled'
            subscription.cancel_at_period_end = True
            subscription.save()

            # Note: User tier will be updated to 'free' at the end of billing period via webhook

            return Response({
                'message': 'Subscription cancelled successfully',
                'subscription': SubscriptionSerializer(subscription).data
            })

        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class PaymentMethodsView(APIView):
    """Manage payment methods"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Get active subscriptions"""
        try:
            # Polar handles payment methods internally
            # Return user's active subscriptions instead
            subscriptions = PolarService().list_customer_subscriptions(request.user)
            return Response({
                'subscriptions': subscriptions
            })
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        """Create new checkout session"""
        # Polar doesn't support updating payment methods directly
        # Redirect to customer portal instead
        return Response({
            'message': 'Please use the customer portal to manage payment methods',
            'portal_url': settings.POLAR_CUSTOMER_PORTAL_URL if hasattr(settings, 'POLAR_CUSTOMER_PORTAL_URL') else None
        })


class UsageQuotaView(generics.RetrieveAPIView):
    """Get user's usage quota"""
    serializer_class = UsageQuotaSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        user = self.request.user
        quota, _ = UsageQuota.objects.get_or_create(user=user)
        # Sync quota with actual user data to keep them consistent
        quota.monthly_limit = user.get_usage_limit()
        quota.current_usage = user.monthly_usage_count
        quota.save(update_fields=['monthly_limit', 'current_usage'])
        return quota


class PaymentHistoryView(generics.ListAPIView):
    """Get user's payment history"""
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user)


class InvoiceListView(generics.ListAPIView):
    """Get user's invoices"""
    serializer_class = InvoiceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Invoice.objects.filter(user=self.request.user)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def create_checkout_session(request):
    """Create a checkout session for subscription"""
    from .polar_service import PolarService, PolarServiceError

    try:
        product_id = request.data.get('product_id')
        if not product_id:
            return Response({
                'error': 'Product ID is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        logger.info(f"Creating checkout for user {request.user.email} with product {product_id}")

        success_url = request.build_absolute_uri('/dashboard?subscription=success')

        polar_service = PolarService()
        checkout = polar_service.create_checkout_session(
            request.user, product_id, success_url
        )

        logger.info(f"Checkout created successfully: {checkout}")

        return Response({
            'checkout_url': checkout['url'],
            'checkout_id': checkout['id']
        })
    except PolarServiceError as e:
        logger.error(f"Polar service error: {e.message}", exc_info=True)
        if e.is_auth_error:
            return Response({
                'error': 'Payment service configuration error. Please contact support.',
                'detail': e.message
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({
            'error': e.message,
            'detail': 'Failed to create checkout session.'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"Failed to create checkout: {str(e)}", exc_info=True)
        return Response({
            'error': str(e),
            'detail': 'Failed to create checkout session. Please try again.'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def list_products(request):
    """List available products from Polar"""
    from .polar_service import PolarService, PolarServiceError

    try:
        polar_service = PolarService()
        products = polar_service.list_products()
        return Response({
            'products': products
        })
    except PolarServiceError as e:
        logger.error(f"Polar service error: {e.message}")
        return Response({
            'error': e.message,
            'products': []
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE if e.is_auth_error else status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"Failed to list products: {str(e)}")
        return Response({
            'error': str(e),
            'products': []
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAdminUser])
def validate_polar_config(request):
    """Validate Polar configuration (admin only)"""
    from .polar_service import PolarService, PolarServiceError

    try:
        polar_service = PolarService()
        result = polar_service.validate_token()
        return Response({
            'status': 'ok',
            'message': 'Polar configuration is valid',
            **result
        })
    except PolarServiceError as e:
        return Response({
            'status': 'error',
            'message': e.message,
            'is_auth_error': e.is_auth_error
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE if e.is_auth_error else status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@method_decorator(csrf_exempt, name='dispatch')
class PolarWebhookView(APIView):
    """Handle Polar webhooks"""
    permission_classes = []
    authentication_classes = []

    def post(self, request):
        payload = request.data
        event_type = request.headers.get('X-Polar-Event', '')
        signature = request.headers.get('X-Polar-Signature', '')

        # Verify webhook signature
        if not PolarService.verify_webhook_signature(request.body, signature):
            return HttpResponse(status=400)

        try:
            event = PolarService.parse_webhook_event(payload, event_type)
        except Exception as e:
            logger.error(f"Failed to parse webhook event: {e}")
            return HttpResponse(status=400)

        # Handle the event
        if event_type == 'checkout.created':
            self.handle_checkout_created(event)
        elif event_type == 'subscription.created':
            self.handle_subscription_created(event)
        elif event_type == 'subscription.updated':
            self.handle_subscription_updated(event)
        elif event_type == 'subscription.canceled':
            self.handle_subscription_canceled(event)

        return HttpResponse(status=200)

    def handle_checkout_created(self, event):
        """Handle checkout created event"""
        checkout = event.data
        user_id = checkout.customer_metadata.get('user_id')

        if not user_id:
            return

        try:
            user = User.objects.get(id=user_id)
            # Log checkout creation
            logger.info(f"Checkout created for user {user.email}")
        except User.DoesNotExist:
            logger.error(f"User not found for checkout {checkout.id}")

    def handle_subscription_created(self, event):
        """Handle subscription created event"""
        subscription = event.data
        user_id = subscription.customer_metadata.get('user_id')

        if not user_id:
            return

        try:
            user = User.objects.get(id=user_id)

            # Create or update local subscription
            sub, created = Subscription.objects.update_or_create(
                user=user,
                defaults={
                    'polar_subscription_id': subscription.id,
                    'polar_customer_id': subscription.customer_id,
                    'polar_product_id': subscription.product_id,
                    'status': 'active',
                    'current_period_start': subscription.started_at,
                    'current_period_end': subscription.current_period_end,
                    'cancel_at_period_end': False,
                }
            )

            # Update user subscription info
            user.subscription_tier = 'pro'
            user.subscription_end_date = sub.current_period_end
            user.polar_subscription_id = subscription.id
            user.save(update_fields=['subscription_tier', 'subscription_end_date', 'polar_subscription_id'])

            # Update usage quota
            usage_quota, _ = UsageQuota.objects.get_or_create(user=user)
            usage_quota.monthly_limit = settings.USAGE_LIMIT_PRO  # 2000
            usage_quota.save()

            logger.info(f"Subscription created for user {user.email}")

        except User.DoesNotExist:
            logger.error(f"User not found for subscription {subscription.id}")

    def handle_subscription_updated(self, event):
        """Handle subscription updates"""
        subscription = event.data

        try:
            sub = Subscription.objects.get(polar_subscription_id=subscription.id)
            user = sub.user

            # Update subscription
            sub.status = subscription.status
            sub.current_period_end = subscription.current_period_end
            sub.cancel_at_period_end = subscription.cancel_at_period_end if hasattr(subscription, 'cancel_at_period_end') else False
            sub.save()

            # Update user subscription info
            if subscription.status == 'active':
                user.subscription_tier = 'pro'
                user.subscription_end_date = sub.current_period_end
                user.save(update_fields=['subscription_tier', 'subscription_end_date'])
            else:
                # Only downgrade to free if the paid period has actually ended.
                # If cancel_at_period_end is set and the period hasn't ended yet,
                # keep Pro access until the period expires.
                period_ended = (
                    sub.current_period_end
                    and sub.current_period_end <= timezone.now()
                )
                if period_ended:
                    user.subscription_tier = 'free'
                    user.subscription_end_date = None
                    user.save(update_fields=['subscription_tier', 'subscription_end_date'])

                    # Reset usage quota to free tier limit
                    try:
                        usage_quota = user.usage_quota
                        usage_quota.monthly_limit = settings.USAGE_LIMIT_FREE
                        usage_quota.save(update_fields=['monthly_limit'])
                    except UsageQuota.DoesNotExist:
                        pass
                else:
                    # Period still active — keep Pro but mark the end date
                    user.subscription_end_date = sub.current_period_end
                    user.save(update_fields=['subscription_end_date'])

            logger.info(f"Subscription updated for user {user.email}")

        except Subscription.DoesNotExist:
            logger.error(f"Subscription not found for {subscription.id}")

    def handle_subscription_canceled(self, event):
        """Handle subscription cancellation"""
        subscription = event.data

        try:
            sub = Subscription.objects.get(polar_subscription_id=subscription.id)
            user = sub.user

            # Update subscription
            sub.status = 'cancelled'
            sub.cancel_at_period_end = True
            sub.save()

            # If subscription has ended, update user to free tier
            if subscription.ends_at and subscription.ends_at <= timezone.now():
                user.subscription_tier = 'free'
                user.subscription_end_date = None
                user.save()

                # Reset usage quota to free tier
                try:
                    usage_quota = user.usage_quota
                    usage_quota.monthly_limit = settings.USAGE_LIMIT_FREE
                    usage_quota.save()
                except UsageQuota.DoesNotExist:
                    pass

            logger.info(f"Subscription cancelled for user {user.email}")

        except Subscription.DoesNotExist:
            logger.error(f"Subscription not found for {subscription.id}")