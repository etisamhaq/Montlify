#!/usr/bin/env python3
"""Test registration with valid password"""

import requests
import json

# Test with a strong password
test_user = {
    "email": "newuser@example.com",
    "password": "StrongPassword123!@#",
    "password_confirm": "StrongPassword123!@#",
    "first_name": "New",
    "last_name": "User",
    "username": "newuser"
}

url = "http://localhost:8000/api/auth/register/"
headers = {"Content-Type": "application/json"}

print("Testing registration with strong password...")
print(f"Data: {json.dumps(test_user, indent=2)}")

try:
    response = requests.post(url, json=test_user, headers=headers)
    print(f"\nStatus Code: {response.status_code}")
    
    if response.status_code == 201:
        data = response.json()
        print("\nRegistration successful!")
        print(f"User: {data.get('user', {}).get('email')}")
        print(f"Message: {data.get('message', '')}")
    else:
        print("\nRegistration failed!")
        try:
            error_data = response.json()
            print(f"Error: {json.dumps(error_data, indent=2)}")
        except:
            print(f"Raw response: {response.text}")
            
except Exception as e:
    print(f"Error: {e}")