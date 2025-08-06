#!/usr/bin/env python
"""Test tools API"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.models import Tool
from django.test import Client
import json

def test_tools():
    print("Testing Tools API and Database")
    print("=" * 80)
    
    # Check database
    print("\n1. Tools in Database:")
    print("-" * 80)
    all_tools = Tool.objects.all().order_by('category', 'name')
    for tool in all_tools:
        print(f"{tool.name:<35} | {tool.slug:<28} | Impl: {tool.is_implemented:<5} | Active: {tool.is_active}")
    
    print(f"\nTotal: {all_tools.count()} tools")
    print(f"Implemented: {Tool.objects.filter(is_implemented=True).count()}")
    print(f"Coming Soon: {Tool.objects.filter(is_implemented=False).count()}")
    
    # Check specific tools
    print("\n2. Checking specific tools:")
    print("-" * 80)
    for slug in ['video-chat', 'meta-description-generator', 'email-writer']:
        tool = Tool.objects.filter(slug=slug).first()
        if tool:
            print(f"✓ {slug}: exists (implemented={tool.is_implemented})")
        else:
            print(f"✗ {slug}: NOT FOUND")
    
    # Test API
    print("\n3. Testing API Response:")
    print("-" * 80)
    client = Client()
    response = client.get('/api/tools/')
    
    if response.status_code == 200:
        tools = response.json()
        print(f"API returned {len(tools)} tools")
        
        # Check for specific tools in API response
        api_slugs = [t['slug'] for t in tools]
        print(f"\nTools in API: {', '.join(sorted(api_slugs))}")
        
        # Check is_implemented field in API
        print("\nSample API responses:")
        for tool in tools[:3]:
            print(f"  - {tool['name']}: is_implemented={tool.get('is_implemented', 'MISSING')}")
    else:
        print(f"API Error: {response.status_code}")

if __name__ == '__main__':
    test_tools()