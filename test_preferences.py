#!/usr/bin/env python3
"""Test preferences update functionality"""

import requests
import json

# First, login to get auth token
login_data = {
    "email": "newuser@example.com",
    "password": "StrongPassword123!@#"
}

login_url = "http://localhost:8000/api/auth/login/"
response = requests.post(login_url, json=login_data)

if response.status_code == 200:
    tokens = response.json()['tokens']
    access_token = tokens['access']
    print("Login successful!")
    
    # Test updating preferences
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    # Update dark mode and language
    update_data = {
        "dark_mode": True,
        "preferred_language": "es"
    }
    
    update_url = "http://localhost:8000/api/auth/profile/"
    update_response = requests.patch(update_url, json=update_data, headers=headers)
    
    print(f"\nUpdate status: {update_response.status_code}")
    if update_response.status_code == 200:
        updated_user = update_response.json()
        print("Updated preferences:")
        print(f"  Dark mode: {updated_user.get('dark_mode')}")
        print(f"  Language: {updated_user.get('preferred_language')}")
    else:
        print(f"Update failed: {update_response.text}")
        
else:
    print(f"Login failed: {response.status_code}")
    print(response.text)