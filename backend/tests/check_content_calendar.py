#!/usr/bin/env python
"""
Check if content calendar tool exists in database
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.models import Tool

def check_content_calendar():
    """Check if content calendar tool exists"""
    # Try to find the tool
    try:
        tool = Tool.objects.get(slug='content-calendar')
        print(f"✓ Content Calendar tool found!")
        print(f"  Name: {tool.name}")
        print(f"  Slug: {tool.slug}")
        print(f"  Category: {tool.category}")
        print(f"  Is Active: {tool.is_active}")
        print(f"  Is Premium: {tool.is_premium}")
        print(f"  Is Implemented: {tool.is_implemented}")
        print(f"  Description: {tool.description}")
    except Tool.DoesNotExist:
        print("✗ Content Calendar tool NOT found in database!")
        
    # List all tools
    print("\nAll tools in database:")
    all_tools = Tool.objects.all().order_by('category', 'name')
    for i, tool in enumerate(all_tools, 1):
        print(f"{i}. {tool.name} (slug: {tool.slug}, category: {tool.category}, implemented: {tool.is_implemented})")

if __name__ == '__main__':
    check_content_calendar()