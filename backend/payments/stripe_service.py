import stripe
from django.conf import settings
from django.utils import timezone
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

stripe.api_key = settings.STRIPE_SECRET_KEY


class StripeService:
    # Stripe price IDs for subscription plans
    PRICE_IDS = {
        'pro_monthly': 'price_pro_monthly',  # $5/month
    }
    
    @classmethod
    def create_customer(cls, user):
        """Create a Stripe customer for a user"""
        try:
            customer = stripe.Customer.create(
                email=user.email,
                name=user.get_full_name(),
                metadata={
                    'user_id': str(user.id),
                }
            )
            
            # Save customer ID to user
            user.stripe_customer_id = customer.id
            user.save(update_fields=['stripe_customer_id'])
            
            return customer
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating customer: {e}")
            raise
    
    @classmethod
    def get_or_create_customer(cls, user):
        """Get existing Stripe customer or create new one"""
        if user.stripe_customer_id:
            try:
                return stripe.Customer.retrieve(user.stripe_customer_id)
            except stripe.error.StripeError:
                logger.warning(f"Failed to retrieve customer {user.stripe_customer_id}, creating new one")
        
        return cls.create_customer(user)
    
    @classmethod
    def create_setup_intent(cls, user):
        """Create a setup intent for saving payment methods"""
        customer = cls.get_or_create_customer(user)
        
        try:
            setup_intent = stripe.SetupIntent.create(
                customer=customer.id,
                metadata={
                    'user_id': str(user.id),
                }
            )
            return setup_intent
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating setup intent: {e}")
            raise
    
    @classmethod
    def create_subscription(cls, user, price_id, payment_method_id):
        """Create a subscription for a user"""
        customer = cls.get_or_create_customer(user)
        
        try:
            # Attach payment method to customer
            stripe.PaymentMethod.attach(
                payment_method_id,
                customer=customer.id,
            )
            
            # Set as default payment method
            stripe.Customer.modify(
                customer.id,
                invoice_settings={
                    'default_payment_method': payment_method_id,
                }
            )
            
            # Create subscription
            subscription = stripe.Subscription.create(
                customer=customer.id,
                items=[{'price': price_id}],
                payment_behavior='default_incomplete',
                expand=['latest_invoice.payment_intent'],
                metadata={
                    'user_id': str(user.id),
                }
            )
            
            return subscription
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating subscription: {e}")
            raise
    
    @classmethod
    def cancel_subscription(cls, subscription_id, cancel_immediately=False):
        """Cancel a subscription"""
        try:
            if cancel_immediately:
                return stripe.Subscription.delete(subscription_id)
            else:
                return stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True
                )
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error canceling subscription: {e}")
            raise
    
    @classmethod
    def resume_subscription(cls, subscription_id):
        """Resume a canceled subscription"""
        try:
            return stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=False
            )
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error resuming subscription: {e}")
            raise
    
    @classmethod
    def update_payment_method(cls, user, payment_method_id):
        """Update default payment method for a user"""
        customer = cls.get_or_create_customer(user)
        
        try:
            # Attach payment method to customer
            stripe.PaymentMethod.attach(
                payment_method_id,
                customer=customer.id,
            )
            
            # Set as default payment method
            stripe.Customer.modify(
                customer.id,
                invoice_settings={
                    'default_payment_method': payment_method_id,
                }
            )
            
            return True
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error updating payment method: {e}")
            raise
    
    @classmethod
    def get_payment_methods(cls, user):
        """Get all payment methods for a user"""
        customer = cls.get_or_create_customer(user)
        
        try:
            payment_methods = stripe.PaymentMethod.list(
                customer=customer.id,
                type='card'
            )
            return payment_methods.data
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error getting payment methods: {e}")
            raise
    
    @classmethod
    def create_payment_intent(cls, user, amount, currency='usd', description=''):
        """Create a payment intent for one-time payment"""
        customer = cls.get_or_create_customer(user)
        
        try:
            payment_intent = stripe.PaymentIntent.create(
                amount=int(amount * 100),  # Convert to cents
                currency=currency,
                customer=customer.id,
                description=description,
                metadata={
                    'user_id': str(user.id),
                }
            )
            return payment_intent
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating payment intent: {e}")
            raise
    
    @classmethod
    def get_invoices(cls, user, limit=10):
        """Get invoices for a user"""
        if not user.stripe_customer_id:
            return []
        
        try:
            invoices = stripe.Invoice.list(
                customer=user.stripe_customer_id,
                limit=limit
            )
            return invoices.data
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error getting invoices: {e}")
            return []
    
    @classmethod
    def construct_webhook_event(cls, payload, sig_header):
        """Construct and verify webhook event"""
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
            return event
        except ValueError:
            logger.error("Invalid webhook payload")
            raise
        except stripe.error.SignatureVerificationError:
            logger.error("Invalid webhook signature")
            raise