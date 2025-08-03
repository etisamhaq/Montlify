#!/usr/bin/env python
"""Test Polar API token"""
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from polar_sdk import Polar
from django.conf import settings

def test_polar_token():
    """Test if Polar token is valid"""
    print("🔍 Testing Polar API Token...")
    print(f"Token: {settings.POLAR_ACCESS_TOKEN[:10]}...{settings.POLAR_ACCESS_TOKEN[-4:]}")
    
    try:
        client = Polar(access_token=settings.POLAR_ACCESS_TOKEN)
        
        # Try to list products (basic API call)
        with client as polar:
            print("\n📦 Attempting to list products...")
            products = polar.products.list(limit=1)
            
            if products.items:
                print("✅ Token is valid! Found products:")
                for product in products.items:
                    print(f"  - {product.name} (${product.prices[0].amount_currency/100})")
            else:
                print("✅ Token is valid but no products found")
                
            # Try to get organization info
            print("\n🏢 Getting organization info...")
            # This might fail if the endpoint is different
            
    except Exception as e:
        print(f"\n❌ Token validation failed: {e}")
        print("\n💡 To fix this:")
        print("1. Go to https://polar.sh/settings")
        print("2. Navigate to 'Access Tokens' or 'API Keys'")
        print("3. Create a new token with these scopes:")
        print("   - products:read")
        print("   - checkouts:write")
        print("   - customers:write")
        print("   - subscriptions:read")
        print("4. Update POLAR_ACCESS_TOKEN in your .env file")
        
if __name__ == "__main__":
    test_polar_token()