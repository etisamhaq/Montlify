#!/usr/bin/env python3
"""Debug Polar token issue"""
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Set Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

# Import Django and setup
import django
django.setup()

from django.conf import settings
from payments.polar_service import PolarService
from polar_sdk import Polar

def debug_polar_token():
    print("=== Polar Token Debug ===")
    
    # Check environment
    env_token = os.getenv('POLAR_ACCESS_TOKEN')
    settings_token = settings.POLAR_ACCESS_TOKEN
    
    print(f"\n1. Environment token: {env_token[:10]}...{env_token[-4:] if env_token else 'NOT SET'}")
    print(f"2. Settings token: {settings_token[:10]}...{settings_token[-4:] if settings_token else 'NOT SET'}")
    
    # Test direct API call
    print("\n3. Testing direct API call...")
    try:
        client = Polar(access_token=settings_token)
        with client as polar:
            # Try to list products
            products = polar.products.list(limit=1)
            print(f"✅ Direct API call successful! Found {len(products.items)} products")
            if products.items:
                print(f"   Product: {products.items[0].name}")
    except Exception as e:
        print(f"❌ Direct API call failed: {e}")
    
    # Test through PolarService
    print("\n4. Testing through PolarService...")
    try:
        service = PolarService()
        # Check the token being used
        print(f"   Service token: {service.client.access_token[:10]}...{service.client.access_token[-4:]}")
    except Exception as e:
        print(f"❌ PolarService initialization failed: {e}")
    
    # Check .env file
    print("\n5. Checking .env file...")
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        with open(env_path, 'r') as f:
            for line in f:
                if line.startswith('POLAR_ACCESS_TOKEN'):
                    token_in_file = line.split('=', 1)[1].strip()
                    print(f"   .env file token: {token_in_file[:10]}...{token_in_file[-4:]}")
                    break
    else:
        print("   .env file not found!")
        
    print("\n6. Django running environment:")
    print(f"   DEBUG: {settings.DEBUG}")
    print(f"   Current working directory: {os.getcwd()}")

if __name__ == "__main__":
    debug_polar_token()