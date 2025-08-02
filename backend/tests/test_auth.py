"""
Tests for authentication endpoints
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class AuthenticationTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = '/api/auth/register/'
        self.login_url = '/api/auth/login/'
        self.refresh_url = '/api/auth/refresh/'
        self.user_url = '/api/auth/user/'
        
        # Test user data
        self.test_user_data = {
            'email': 'test@example.com',
            'password': 'TestPass123!',
            'first_name': 'Test',
            'last_name': 'User'
        }
    
    def test_user_registration(self):
        """Test user can register successfully"""
        response = self.client.post(self.register_url, self.test_user_data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['email'], self.test_user_data['email'])
        
        # Verify user was created
        user = User.objects.get(email=self.test_user_data['email'])
        self.assertTrue(user.check_password(self.test_user_data['password']))
        self.assertEqual(user.subscription_tier, 'free')
    
    def test_user_registration_duplicate_email(self):
        """Test registration with duplicate email fails"""
        # Create user first
        User.objects.create_user(**self.test_user_data)
        
        # Try to register with same email
        response = self.client.post(self.register_url, self.test_user_data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_user_login(self):
        """Test user can login successfully"""
        # Create user
        user = User.objects.create_user(**self.test_user_data)
        
        # Login
        login_data = {
            'email': self.test_user_data['email'],
            'password': self.test_user_data['password']
        }
        response = self.client.post(self.login_url, login_data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertIn('user', response.data)
    
    def test_user_login_invalid_credentials(self):
        """Test login with invalid credentials fails"""
        # Create user
        User.objects.create_user(**self.test_user_data)
        
        # Try to login with wrong password
        login_data = {
            'email': self.test_user_data['email'],
            'password': 'WrongPassword123'
        }
        response = self.client.post(self.login_url, login_data)
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_token_refresh(self):
        """Test token refresh works"""
        # Create user and get tokens
        user = User.objects.create_user(**self.test_user_data)
        refresh = RefreshToken.for_user(user)
        
        # Refresh token
        response = self.client.post(self.refresh_url, {'refresh': str(refresh)})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
    
    def test_get_user_authenticated(self):
        """Test authenticated user can get their profile"""
        # Create user
        user = User.objects.create_user(**self.test_user_data)
        
        # Authenticate
        self.client.force_authenticate(user=user)
        
        # Get user profile
        response = self.client.get(self.user_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], user.email)
        self.assertEqual(response.data['subscription_tier'], 'free')
    
    def test_get_user_unauthenticated(self):
        """Test unauthenticated user cannot get profile"""
        response = self.client.get(self.user_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_update_user_profile(self):
        """Test user can update their profile"""
        # Create and authenticate user
        user = User.objects.create_user(**self.test_user_data)
        self.client.force_authenticate(user=user)
        
        # Update profile
        update_data = {
            'first_name': 'Updated',
            'last_name': 'Name',
            'bio': 'This is my bio'
        }
        response = self.client.patch(self.user_url, update_data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify changes
        user.refresh_from_db()
        self.assertEqual(user.first_name, 'Updated')
        self.assertEqual(user.last_name, 'Name')
        self.assertEqual(user.bio, 'This is my bio')


class PasswordResetTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.password_reset_url = '/api/auth/password-reset/'
        self.password_reset_confirm_url = '/api/auth/password-reset-confirm/'
        
        # Create test user
        self.user = User.objects.create_user(
            email='test@example.com',
            password='OldPassword123!',
            first_name='Test',
            last_name='User'
        )
    
    def test_password_reset_request(self):
        """Test password reset email is sent"""
        response = self.client.post(self.password_reset_url, {'email': self.user.email})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('message', response.data)
    
    def test_password_reset_invalid_email(self):
        """Test password reset with invalid email"""
        response = self.client.post(self.password_reset_url, {'email': 'nonexistent@example.com'})
        
        # Should still return 200 to prevent email enumeration
        self.assertEqual(response.status_code, status.HTTP_200_OK)