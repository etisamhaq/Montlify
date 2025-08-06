#!/usr/bin/env python
"""
Force create content calendar tool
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

def force_create_calendar_tool():
    """Force create/update content calendar tool"""
    tool_data = {
        'name': 'Social Media Content Calendar',
        'slug': 'content-calendar',
        'description': 'Generate a complete 30-day content calendar for all social media platforms with hooks, captions, hashtags, and optimal posting times.',
        'category': 'seo',
        'icon': 'calendar',
        'is_premium': True,
        'is_implemented': True,
        'is_active': True,
    }
    
    tool, created = Tool.objects.update_or_create(
        slug=tool_data['slug'],
        defaults=tool_data
    )
    
    if created:
        print(f"✓ Created new tool: {tool.name}")
    else:
        print(f"✓ Updated existing tool: {tool.name}")
    
    print(f"  Slug: {tool.slug}")
    print(f"  Category: {tool.category}")
    print(f"  Icon: {tool.icon}")
    print(f"  Is Active: {tool.is_active}")
    print(f"  Is Premium: {tool.is_premium}")
    print(f"  Is Implemented: {tool.is_implemented}")
    
    # Verify it can be found
    try:
        found_tool = Tool.objects.get(slug='content-calendar')
        print("\n✓ Tool successfully found in database!")
    except Tool.DoesNotExist:
        print("\n✗ ERROR: Tool still not found after creation!")

if __name__ == '__main__':
    force_create_calendar_tool()