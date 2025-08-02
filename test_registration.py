#!/usr/bin/env python3
"""Test user registration"""

import requests
import json

# Test data
test_user = {
    "email": "testuser@example.com",
    "password": "TestPassword123!",
    "password_confirm": "TestPassword123!",
    "first_name": "Test",
    "last_name": "User"
}

# Make registration request
url = "http://localhost:8000/api/auth/register/"
headers = {"Content-Type": "application/json"}

try:
    response = requests.post(url, json=test_user, headers=headers)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response Headers: {dict(response.headers)}")
    
    if response.status_code == 201:
        data = response.json()
        print(f"\nRegistration successful!")
        print(f"User: {data.get('user', {})}")
        print(f"Message: {data.get('message', '')}")
        if 'tokens' in data:
            print(f"Access Token: {data['tokens']['access'][:50]}...")
    else:
        print(f"\nRegistration failed!")
        try:
            error_data = response.json()
            print(f"Error: {json.dumps(error_data, indent=2)}")
        except:
            print(f"Raw response: {response.text}")
            
except Exception as e:
    print(f"Error: {e}")