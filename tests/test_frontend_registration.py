#!/usr/bin/env python3
"""Test frontend registration by simulating the exact request"""

import requests
import json

# First, let's see what the frontend is sending
# Simulating a registration request that might be missing some fields

test_cases = [
    {
        "name": "Missing password_confirm",
        "data": {
            "email": "test2@example.com",
            "password": "TestPassword123!",
            "first_name": "Test",
            "last_name": "User"
        }
    },
    {
        "name": "Empty username",
        "data": {
            "email": "test3@example.com",
            "password": "TestPassword123!",
            "password_confirm": "TestPassword123!",
            "first_name": "Test",
            "last_name": "User",
            "username": ""
        }
    },
    {
        "name": "Complete data",
        "data": {
            "email": "test4@example.com",
            "password": "TestPassword123!",
            "password_confirm": "TestPassword123!",
            "first_name": "Test",
            "last_name": "User"
        }
    }
]

url = "http://localhost:8000/api/auth/register/"
headers = {"Content-Type": "application/json"}

for test_case in test_cases:
    print(f"\nTesting: {test_case['name']}")
    print(f"Data: {json.dumps(test_case['data'], indent=2)}")
    
    try:
        response = requests.post(url, json=test_case['data'], headers=headers)
        print(f"Status: {response.status_code}")
        
        if response.status_code != 201:
            try:
                print(f"Error: {json.dumps(response.json(), indent=2)}")
            except:
                print(f"Raw response: {response.text}")
    except Exception as e:
        print(f"Exception: {e}")
    
    print("-" * 50)