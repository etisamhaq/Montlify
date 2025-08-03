#!/usr/bin/env python3
"""Simple Polar API token test"""
import os
from dotenv import load_dotenv
from polar_sdk import Polar

# Load environment variables
load_dotenv()

def test_polar_token():
    """Test if Polar token is valid"""
    token = os.getenv('POLAR_ACCESS_TOKEN')
    
    if not token:
        print("❌ POLAR_ACCESS_TOKEN not found in .env file")
        return
        
    print("🔍 Testing Polar API Token...")
    print(f"Token: {token[:10]}...{token[-4:]}")
    
    try:
        client = Polar(access_token=token)
        
        # Try to list products (basic API call)
        with client as polar:
            print("\n📦 Attempting to list products...")
            products = polar.products.list(limit=1)
            
            print("✅ Token is valid!")
            
            if products.items:
                print(f"Found {len(products.items)} product(s)")
            else:
                print("No products found (but token works)")
                
    except Exception as e:
        print(f"\n❌ Token validation failed: {e}")
        
        if "401" in str(e) or "invalid_token" in str(e):
            print("\n💡 Your token is invalid or expired. To fix this:")
            print("1. Go to https://polar.sh/settings/account")
            print("2. Click on 'Access Tokens' in the sidebar")
            print("3. Create a new Personal Access Token with these scopes:")
            print("   - products:read")
            print("   - checkouts:write") 
            print("   - customers:write")
            print("   - subscriptions:read")
            print("   - subscriptions:write")
            print("4. Copy the new token")
            print("5. Update POLAR_ACCESS_TOKEN in your .env file")
            print("\n⚠️  Make sure you're using the correct Polar environment (production vs sandbox)")
        
if __name__ == "__main__":
    test_polar_token()