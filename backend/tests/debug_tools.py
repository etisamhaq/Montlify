#!/usr/bin/env python
"""Debug tools endpoint"""
import os
import sys
import django
import json

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.models import Tool
from tools.serializers import ToolSerializer
from rest_framework.test import APIRequestFactory
from tools.views import ToolListView

def debug_tools_endpoint():
    print("Debugging Tools Endpoint")
    print("=" * 80)
    
    # Create a mock request
    factory = APIRequestFactory()
    request = factory.get('/api/tools/')
    
    # Get the view
    view = ToolListView()
    view.request = request
    
    # Get queryset
    queryset = view.get_queryset()
    print(f"\n1. Queryset count: {queryset.count()}")
    print("Tools in queryset:")
    for tool in queryset:
        print(f"  - {tool.name} ({tool.slug}): active={tool.is_active}, implemented={tool.is_implemented}")
    
    # Serialize the data
    serializer = ToolSerializer(queryset, many=True)
    data = serializer.data
    
    print(f"\n2. Serialized data count: {len(data)}")
    print("\nFirst 3 serialized tools:")
    for tool in data[:3]:
        print(f"  - {tool['name']}: is_implemented={tool.get('is_implemented', 'MISSING')}")
    
    # Check specific tools
    print("\n3. Checking specific tools in response:")
    slugs_in_response = [t['slug'] for t in data]
    for slug in ['video-chat', 'meta-description-generator', 'email-writer']:
        if slug in slugs_in_response:
            tool_data = next(t for t in data if t['slug'] == slug)
            print(f"  ✓ {slug}: Found (implemented={tool_data.get('is_implemented')})")
        else:
            print(f"  ✗ {slug}: NOT IN RESPONSE")
    
    # Check database directly
    print("\n4. Direct database check:")
    for slug in ['video-chat', 'meta-description-generator']:
        tool = Tool.objects.filter(slug=slug).first()
        if tool:
            print(f"  {slug}: exists in DB (active={tool.is_active}, implemented={tool.is_implemented})")
        else:
            print(f"  {slug}: NOT IN DATABASE")

if __name__ == '__main__':
    debug_tools_endpoint()