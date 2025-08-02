#!/usr/bin/env python3
"""Test dashboard functionality"""

import requests
import json
from datetime import datetime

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
    
    # Test dashboard endpoints
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    # 1. Test Dashboard Stats
    print("\n1. Testing Dashboard Stats:")
    stats_url = "http://localhost:8000/api/dashboard/stats/"
    stats_response = requests.get(stats_url, headers=headers)
    
    if stats_response.status_code == 200:
        stats = stats_response.json()
        print("Stats retrieved successfully!")
        print(f"  Monthly Usage: {stats['stats']['monthly_usage']['current']}/{stats['stats']['monthly_usage']['limit']}")
        print(f"  Documents Created: {stats['stats']['documents_created']['value']}")
        print(f"  Tools Used: {stats['stats']['tools_used']['value']}")
        print(f"  Time Saved: {stats['stats']['time_saved']['value']}")
        print(f"  Popular Tools: {len(stats['popularTools'])} tools")
        print(f"  Recent Tools: {len(stats['recentTools'])} tools")
    else:
        print(f"Stats failed: {stats_response.status_code}")
        print(stats_response.text)
    
    # 2. Test User Activity
    print("\n2. Testing User Activity:")
    activity_url = "http://localhost:8000/api/dashboard/activity/?limit=5"
    activity_response = requests.get(activity_url, headers=headers)
    
    if activity_response.status_code == 200:
        activity = activity_response.json()
        print("Activity retrieved successfully!")
        print(f"  Total activities: {activity['count']}")
        print(f"  Retrieved: {len(activity['results'])} activities")
        for act in activity['results'][:3]:
            print(f"  - {act['tool']['name']} ({act['created_at']})")
    else:
        print(f"Activity failed: {activity_response.status_code}")
        print(activity_response.text)
    
    # 3. Test Analytics
    print("\n3. Testing Analytics:")
    analytics_url = "http://localhost:8000/api/dashboard/analytics/?period=7d"
    analytics_response = requests.get(analytics_url, headers=headers)
    
    if analytics_response.status_code == 200:
        analytics = analytics_response.json()
        print("Analytics retrieved successfully!")
        print(f"  Period: {analytics['period']}")
        print(f"  Total Usage: {analytics['metrics']['total_usage']}")
        print(f"  Success Rate: {analytics['metrics']['success_rate']}%")
        print(f"  Daily Average: {analytics['metrics']['avg_daily_usage']}")
        print(f"  Data points: {len(analytics['usage_by_date'])} days")
    else:
        print(f"Analytics failed: {analytics_response.status_code}")
        print(analytics_response.text)
        
else:
    print(f"Login failed: {response.status_code}")
    print(response.text)