#!/usr/bin/env python
"""
Test script to verify Polar integration
Run with: docker compose -f docker-compose.dev.yml exec backend python test_polar_integration.py
"""

import os
import sys
import django

# Setup Django
sys.path.insert(0, '/app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth import get_user_model
from payments.polar_service import PolarService
from payments.models import Subscription

User = get_user_model()

def test_polar_service():
    """Test basic Polar service functionality"""
    print("Testing Polar Service Integration...")
    
    # Initialize service
    try:
        service = PolarService()
        print("✓ Polar service initialized successfully")
    except Exception as e:
        print(f"✗ Failed to initialize Polar service: {e}")
        return False
    
    # Test customer creation (using a test user)
    try:
        # Get or create test user
        test_user, created = User.objects.get_or_create(
            email='polar_test@example.com',
            defaults={
                'first_name': 'Polar',
                'last_name': 'Test',
            }
        )
        
        if created:
            print("✓ Created test user")
        else:
            print("✓ Using existing test user")
        
        # Create customer in Polar
        customer = service.create_customer(test_user)
        print(f"✓ Created Polar customer: {customer.id}")
        
    except Exception as e:
        print(f"✗ Failed to create customer: {e}")
        return False
    
    # Test checkout session creation
    try:
        checkout = service.create_checkout_session(
            test_user,
            'prod_pro_monthly',  # This should be replaced with actual Polar product ID
            'http://localhost:3000/success'
        )
        print(f"✓ Created checkout session: {checkout['id']}")
        print(f"  Checkout URL: {checkout['url']}")
        
    except Exception as e:
        print(f"✗ Failed to create checkout session: {e}")
        print("  Note: This might fail if the product ID doesn't exist in Polar")
    
    return True

if __name__ == "__main__":
    print("=" * 50)
    print("Polar Integration Test")
    print("=" * 50)
    
    # Check environment variables
    access_token = os.getenv('POLAR_ACCESS_TOKEN')
    if not access_token:
        print("⚠️  POLAR_ACCESS_TOKEN not set in environment")
        print("   Please set this in your .env file")
    else:
        print("✓ POLAR_ACCESS_TOKEN is configured")
    
    webhook_secret = os.getenv('POLAR_WEBHOOK_SECRET')
    if not webhook_secret:
        print("⚠️  POLAR_WEBHOOK_SECRET not set in environment")
        print("   Please set this in your .env file")
    else:
        print("✓ POLAR_WEBHOOK_SECRET is configured")
    
    print("\n" + "=" * 50 + "\n")
    
    if access_token:
        test_polar_service()
    else:
        print("Cannot run tests without POLAR_ACCESS_TOKEN")
    
    print("\n" + "=" * 50)
    print("Test completed")
    print("=" * 50)