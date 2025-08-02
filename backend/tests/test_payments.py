"""
Tests for payment and subscription functionality
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock
from payments.models import Payment, Subscription
from payments.stripe_service import StripeService
import stripe

User = get_user_model()


class PaymentTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='TestPass123!',
            first_name='Test',
            last_name='User'
        )
        self.client.force_authenticate(user=self.user)
        
        # Mock Stripe
        self.stripe_patcher = patch('payments.stripe_service.stripe')
        self.mock_stripe = self.stripe_patcher.start()
    
    def tearDown(self):
        self.stripe_patcher.stop()
    
    @patch('payments.views.StripeService')
    def test_create_subscription(self, mock_stripe_service):
        """Test creating a subscription"""
        # Mock Stripe service
        mock_instance = MagicMock()
        mock_instance.create_subscription.return_value = {
            'id': 'sub_test123',
            'status': 'active',
            'current_period_end': 1234567890,
            'client_secret': None
        }
        mock_stripe_service.return_value = mock_instance
        
        data = {
            'price_id': 'price_pro_monthly',
            'payment_method_id': 'pm_test123'
        }
        
        response = self.client.post('/api/payments/subscription/create/', data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['id'], 'sub_test123')
        self.assertEqual(response.data['status'], 'active')
        
        # Verify user was upgraded
        self.user.refresh_from_db()
        self.assertEqual(self.user.subscription_tier, 'pro')
        self.assertTrue(self.user.is_pro)
        self.assertEqual(self.user.stripe_subscription_id, 'sub_test123')
    
    @patch('payments.views.StripeService')
    def test_create_subscription_requires_payment(self, mock_stripe_service):
        """Test subscription that requires payment confirmation"""
        # Mock Stripe service
        mock_instance = MagicMock()
        mock_instance.create_subscription.return_value = {
            'id': 'sub_test123',
            'status': 'incomplete',
            'current_period_end': 1234567890,
            'client_secret': 'pi_test_secret'
        }
        mock_stripe_service.return_value = mock_instance
        
        data = {
            'price_id': 'price_pro_monthly',
            'payment_method_id': 'pm_test123'
        }
        
        response = self.client.post('/api/payments/subscription/create/', data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['client_secret'], 'pi_test_secret')
        
        # User should not be upgraded yet
        self.user.refresh_from_db()
        self.assertEqual(self.user.subscription_tier, 'free')
    
    @patch('payments.views.StripeService')
    def test_cancel_subscription(self, mock_stripe_service):
        """Test canceling a subscription"""
        # Setup user with subscription
        self.user.stripe_subscription_id = 'sub_test123'
        self.user.subscription_tier = 'pro'
        self.user.is_pro = True
        self.user.save()
        
        # Mock Stripe service
        mock_instance = MagicMock()
        mock_instance.cancel_subscription.return_value = {
            'id': 'sub_test123',
            'status': 'canceled',
            'canceled_at': 1234567890
        }
        mock_stripe_service.return_value = mock_instance
        
        response = self.client.post('/api/payments/subscription/cancel/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify user was downgraded
        self.user.refresh_from_db()
        self.assertEqual(self.user.subscription_tier, 'free')
        self.assertFalse(self.user.is_pro)
        self.assertIsNone(self.user.stripe_subscription_id)
    
    def test_get_subscription_status(self):
        """Test getting subscription status"""
        # Setup user with subscription
        self.user.subscription_tier = 'pro'
        self.user.is_pro = True
        self.user.save()
        
        Subscription.objects.create(
            user=self.user,
            stripe_subscription_id='sub_test123',
            status='active',
            current_period_end='2024-12-31'
        )
        
        response = self.client.get('/api/payments/subscription/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'active')
        self.assertEqual(response.data['current_period_end'], '2024-12-31')
    
    def test_get_usage_quota(self):
        """Test getting usage quota"""
        # Test free user
        response = self.client.get('/api/payments/usage-quota/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['monthly_limit'], 100)
        self.assertEqual(response.data['current_usage'], 0)
        self.assertEqual(response.data['is_pro'], False)
        
        # Test with some usage
        self.user.monthly_usage_count = 50
        self.user.save()
        
        response = self.client.get('/api/payments/usage-quota/')
        self.assertEqual(response.data['current_usage'], 50)
        self.assertEqual(response.data['remaining'], 50)
    
    def test_payment_history(self):
        """Test getting payment history"""
        # Create test payments
        Payment.objects.create(
            user=self.user,
            stripe_payment_intent_id='pi_test1',
            amount=300,
            currency='usd',
            status='succeeded',
            description='Pro subscription'
        )
        
        Payment.objects.create(
            user=self.user,
            stripe_payment_intent_id='pi_test2',
            amount=300,
            currency='usd',
            status='succeeded',
            description='Pro subscription'
        )
        
        response = self.client.get('/api/payments/history/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)
        self.assertEqual(response.data['results'][0]['amount'], 300)


class StripeWebhookTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.webhook_url = '/api/payments/stripe-webhook/'
        self.user = User.objects.create_user(
            email='test@example.com',
            password='TestPass123!',
            stripe_customer_id='cus_test123'
        )
    
    @patch('payments.views.stripe.Webhook.construct_event')
    def test_webhook_subscription_created(self, mock_construct_event):
        """Test handling subscription created webhook"""
        # Mock webhook event
        mock_event = {
            'type': 'customer.subscription.created',
            'data': {
                'object': {
                    'id': 'sub_test123',
                    'customer': 'cus_test123',
                    'status': 'active',
                    'items': {
                        'data': [{
                            'price': {
                                'id': 'price_pro_monthly',
                                'product': 'prod_test123'
                            }
                        }]
                    },
                    'current_period_end': 1234567890
                }
            }
        }
        mock_construct_event.return_value = mock_event
        
        response = self.client.post(
            self.webhook_url,
            data='test_payload',
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE='test_signature'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify user was upgraded
        self.user.refresh_from_db()
        self.assertEqual(self.user.subscription_tier, 'pro')
        self.assertTrue(self.user.is_pro)
        self.assertEqual(self.user.stripe_subscription_id, 'sub_test123')
        
        # Verify subscription record was created
        subscription = Subscription.objects.get(user=self.user)
        self.assertEqual(subscription.stripe_subscription_id, 'sub_test123')
        self.assertEqual(subscription.status, 'active')
    
    @patch('payments.views.stripe.Webhook.construct_event')
    def test_webhook_subscription_deleted(self, mock_construct_event):
        """Test handling subscription deleted webhook"""
        # Setup user with subscription
        self.user.stripe_subscription_id = 'sub_test123'
        self.user.subscription_tier = 'pro'
        self.user.is_pro = True
        self.user.save()
        
        Subscription.objects.create(
            user=self.user,
            stripe_subscription_id='sub_test123',
            status='active'
        )
        
        # Mock webhook event
        mock_event = {
            'type': 'customer.subscription.deleted',
            'data': {
                'object': {
                    'id': 'sub_test123',
                    'customer': 'cus_test123',
                    'status': 'canceled'
                }
            }
        }
        mock_construct_event.return_value = mock_event
        
        response = self.client.post(
            self.webhook_url,
            data='test_payload',
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE='test_signature'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify user was downgraded
        self.user.refresh_from_db()
        self.assertEqual(self.user.subscription_tier, 'free')
        self.assertFalse(self.user.is_pro)
        self.assertIsNone(self.user.stripe_subscription_id)
        
        # Verify subscription was updated
        subscription = Subscription.objects.get(stripe_subscription_id='sub_test123')
        self.assertEqual(subscription.status, 'canceled')