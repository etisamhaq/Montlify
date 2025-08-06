#!/usr/bin/env python
"""Test monthly usage tracking"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from accounts.models import User
from tools.models import Tool, ToolUsage
from django.utils import timezone
import json

def test_monthly_usage():
    print("Testing Monthly Usage Tracking")
    print("=" * 80)
    
    # Get or create test user
    email = "test@example.com"
    user, created = User.objects.get_or_create(
        email=email,
        defaults={
            'first_name': 'Test',
            'last_name': 'User',
            'is_active': True
        }
    )
    
    if created:
        user.set_password('testpass123')
        user.save()
        print(f"Created test user: {email}")
    else:
        print(f"Using existing user: {email}")
    
    # Display current usage
    print(f"\nCurrent monthly usage: {user.monthly_usage_count}")
    print(f"Usage limit: {user.get_usage_limit()}")
    print(f"Can use tool: {user.can_use_tool()}")
    print(f"Last usage reset: {user.last_usage_reset}")
    
    # Simulate tool usage
    tool = Tool.objects.filter(is_active=True).first()
    if tool:
        print(f"\nSimulating usage of tool: {tool.name}")
        
        # Create usage record
        usage = ToolUsage.objects.create(
            user=user,
            tool=tool,
            input_data={'test': 'data'},
            output_data={'result': 'test result'},
            processing_time=1.5,
            tokens_used=100
        )
        
        # Increment usage
        user.increment_usage()
        tool.increment_usage()
        
        # Display updated usage
        user.refresh_from_db()
        print(f"\nAfter usage:")
        print(f"Monthly usage: {user.monthly_usage_count}")
        print(f"Total usage: {user.total_usage_count}")
        print(f"Can use tool: {user.can_use_tool()}")
    
    # Test API endpoint
    print("\n\nTesting Dashboard API:")
    print("-" * 80)
    
    from django.test import Client
    from django.contrib.auth import authenticate
    
    client = Client()
    
    # Login
    response = client.post('/api/accounts/login/', {
        'email': email,
        'password': 'testpass123'
    })
    
    if response.status_code == 200:
        print("Login successful")
        
        # Get dashboard stats
        response = client.get('/api/dashboard/stats/')
        
        if response.status_code == 200:
            data = response.json()
            stats = data.get('stats', {})
            monthly_usage = stats.get('monthly_usage', {})
            
            print(f"\nDashboard Stats:")
            print(f"Current usage: {monthly_usage.get('current', 0)}")
            print(f"Usage limit: {monthly_usage.get('limit', 0)}")
            print(f"Percentage: {monthly_usage.get('percentage', 0):.1f}%")
            print(f"Tools used: {stats.get('tools_used', {}).get('value', 0)}")
            print(f"Time saved: {stats.get('time_saved', {}).get('value', 'N/A')}")
        else:
            print(f"Dashboard API error: {response.status_code}")
            print(response.content)
    else:
        print(f"Login failed: {response.status_code}")
    
    # Test reset functionality
    print("\n\nTesting Reset Functionality:")
    print("-" * 80)
    
    print(f"Before reset: monthly_usage_count = {user.monthly_usage_count}")
    user.reset_monthly_usage()
    user.refresh_from_db()
    print(f"After reset: monthly_usage_count = {user.monthly_usage_count}")
    print(f"Last usage reset: {user.last_usage_reset}")

if __name__ == '__main__':
    test_monthly_usage()