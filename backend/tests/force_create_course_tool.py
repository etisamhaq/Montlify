#!/usr/bin/env python
"""
Force create course outline creator tool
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

def force_create_course_tool():
    """Force create/update course outline creator tool"""
    tool_data = {
        'name': 'AI Course Outline Creator',
        'slug': 'course-outline-creator',
        'description': 'Generate comprehensive course outlines with modules, lessons, learning objectives, and assessments for any subject or skill.',
        'category': 'education',
        'icon': 'academic-cap',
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
    
    # List all tools to verify
    print("\n✓ Tool successfully saved!")
    print("\nAll education tools:")
    for t in Tool.objects.filter(category='education', is_active=True):
        print(f"- {t.name} ({t.slug})")

if __name__ == '__main__':
    force_create_course_tool()