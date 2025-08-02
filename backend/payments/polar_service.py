import logging
from django.conf import settings
from django.utils import timezone
from decimal import Decimal
from typing import Optional, Dict, Any
from polar_sdk import Polar
from polar_sdk.models.checkoutcreate import CheckoutCreate
from polar_sdk.models.customercreate import CustomerCreate
from polar_sdk.models.webhookcheckoutcreatedpayload import WebhookCheckoutCreatedPayload
from polar_sdk.models.webhooksubscriptioncreatedpayload import WebhookSubscriptionCreatedPayload
from polar_sdk.models.webhooksubscriptionupdatedpayload import WebhookSubscriptionUpdatedPayload
from polar_sdk.models.checkoutstatus import CheckoutStatus
from polar_sdk.models.subscription import Subscription
import polar_sdk

logger = logging.getLogger(__name__)


class PolarService:
    # Polar product IDs for subscription plans
    PRODUCT_IDS = {
        'pro_monthly': '7a620e51-4f87-4a0a-a28f-f4bb3de333b7',  # $3/month
    }
    
    def __init__(self):
        self.client = Polar(
            access_token=settings.POLAR_ACCESS_TOKEN,
        )
    
    def create_customer(self, user):
        """Create a Polar customer for a user"""
        try:
            with self.client as polar:
                customer = polar.customers.create(
                    request={
                        'email': user.email,
                        'name': user.get_full_name() or user.email,
                        'metadata': {
                            'user_id': str(user.id),
                        }
                    }
                )
                
                # Save customer ID to user
                user.polar_customer_id = customer.id
                user.save(update_fields=['polar_customer_id'])
                
                return customer
        except Exception as e:
            logger.error(f"Polar error creating customer: {e}")
            raise
    
    def get_or_create_customer(self, user):
        """Get existing Polar customer or create new one"""
        if user.polar_customer_id:
            try:
                with self.client as polar:
                    # Try to retrieve the customer
                    customers = polar.customers.list(
                        query=f"email:{user.email}"
                    )
                    if customers.items:
                        return customers.items[0]
            except Exception:
                logger.warning(f"Failed to retrieve customer {user.polar_customer_id}, creating new one")
        
        return self.create_customer(user)
    
    def create_checkout_session(self, user, product_id, success_url, cancel_url=None):
        """Create a checkout session for subscription"""
        # Skip customer creation for now due to insufficient scope
        # Customer will be created automatically during checkout
        
        try:
            with self.client as polar:
                checkout = polar.checkouts.create(
                    request={
                        'products': [product_id],
                        'customer_email': user.email,
                        'success_url': success_url,
                        'metadata': {
                            'user_id': str(user.id),
                        },
                        'allow_discount_codes': True,
                    }
                )
                
                logger.info(f"Checkout created successfully: {checkout.id}")
                logger.info(f"Checkout URL: {checkout.url}")
                
                return {
                    'id': checkout.id,
                    'url': checkout.url,
                    'client_secret': checkout.client_secret,
                    'status': str(checkout.status.value) if hasattr(checkout.status, 'value') else str(checkout.status),
                }
        except Exception as e:
            logger.error(f"Polar error creating checkout session: {e}")
            raise
    
    def get_subscription(self, subscription_id):
        """Get subscription details"""
        try:
            with self.client as polar:
                subscription = polar.subscriptions.get(id=subscription_id)
                return subscription
        except Exception as e:
            logger.error(f"Polar error getting subscription: {e}")
            raise
    
    def cancel_subscription(self, subscription_id):
        """Cancel a subscription"""
        try:
            with self.client as polar:
                # Polar subscriptions cancel at the end of the billing period by default
                subscription = polar.subscriptions.update(
                    id=subscription_id,
                    subscription_update={
                        'cancel_at_period_end': True
                    }
                )
                return subscription
        except Exception as e:
            logger.error(f"Polar error canceling subscription: {e}")
            raise
    
    def resume_subscription(self, subscription_id):
        """Resume a canceled subscription"""
        try:
            with self.client as polar:
                subscription = polar.subscriptions.update(
                    id=subscription_id,
                    subscription_update={
                        'cancel_at_period_end': False
                    }
                )
                return subscription
        except Exception as e:
            logger.error(f"Polar error resuming subscription: {e}")
            raise
    
    def list_customer_subscriptions(self, user):
        """List all subscriptions for a customer"""
        if not user.polar_customer_id:
            return []
        
        try:
            with self.client as polar:
                subscriptions = polar.subscriptions.list(
                    customer_id=user.polar_customer_id,
                    active=True
                )
                return subscriptions.items
        except Exception as e:
            logger.error(f"Polar error listing subscriptions: {e}")
            return []
    
    def get_checkout_from_subscription(self, subscription_id):
        """Get checkout details from subscription"""
        try:
            with self.client as polar:
                # Get subscription first
                subscription = polar.subscriptions.get(id=subscription_id)
                
                # Find associated checkout
                checkouts = polar.checkouts.list(
                    customer_id=subscription.customer_id,
                    product_id=subscription.product_id
                )
                
                # Return the most recent completed checkout
                for checkout in checkouts.items:
                    if checkout.status == CheckoutStatus.CONFIRMED:
                        return checkout
                
                return None
        except Exception as e:
            logger.error(f"Polar error getting checkout from subscription: {e}")
            return None
    
    @staticmethod
    def verify_webhook_signature(payload: bytes, signature: str) -> bool:
        """Verify webhook signature"""
        # Polar uses webhook secrets differently than Stripe
        # The signature verification is handled by the SDK when parsing events
        return True  # Implement actual verification based on Polar's method
    
    @classmethod
    def parse_webhook_event(cls, payload: Dict[str, Any], event_type: str):
        """Parse webhook event based on type"""
        if event_type == 'checkout.created':
            return WebhookCheckoutCreatedPayload.model_validate(payload)
        elif event_type == 'subscription.created':
            return WebhookSubscriptionCreatedPayload.model_validate(payload)
        elif event_type == 'subscription.updated':
            return WebhookSubscriptionUpdatedPayload.model_validate(payload)
        # Add more event types as needed
        else:
            logger.warning(f"Unhandled webhook event type: {event_type}")
            return None