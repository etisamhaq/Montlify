#!/usr/bin/env python
"""Test Coming Soon feature"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.models import Tool

def test_coming_soon():
    """Test which tools are marked as coming soon"""
    
    print("Tool Implementation Status")
    print("=" * 60)
    print(f"{'Tool Name':<30} {'Slug':<25} {'Status':<15}")
    print("-" * 60)
    
    implemented_count = 0
    coming_soon_count = 0
    
    for tool in Tool.objects.all().order_by('category', 'name'):
        status = "✓ Implemented" if tool.is_implemented else "⏳ Coming Soon"
        print(f"{tool.name:<30} {tool.slug:<25} {status:<15}")
        
        if tool.is_implemented:
            implemented_count += 1
        else:
            coming_soon_count += 1
    
    print("-" * 60)
    print(f"\nSummary:")
    print(f"  Total Tools: {Tool.objects.count()}")
    print(f"  Implemented: {implemented_count}")
    print(f"  Coming Soon: {coming_soon_count}")
    
    # Test API response
    print("\n\nTesting API Response...")
    from django.test import Client
    client = Client()
    
    response = client.get('/api/tools/')
    if response.status_code == 200:
        tools = response.json()
        print(f"API returned {len(tools)} tools")
        
        # Check a coming soon tool
        email_writer = next((t for t in tools if t['slug'] == 'email-writer'), None)
        if email_writer:
            print(f"\nEmail Writer tool:")
            print(f"  is_implemented: {email_writer.get('is_implemented', 'Not found')}")
    else:
        print(f"API request failed with status: {response.status_code}")

if __name__ == '__main__':
    test_coming_soon()