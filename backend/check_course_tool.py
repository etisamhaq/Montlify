#!/usr/bin/env python
"""
Check if course outline creator tool exists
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

def check_course_tool():
    """Check if course outline creator tool exists"""
    # Try to find the tool
    try:
        tool = Tool.objects.get(slug='course-outline-creator')
        print(f"✓ Course Outline Creator tool found!")
        print(f"  Name: {tool.name}")
        print(f"  Slug: {tool.slug}")
        print(f"  Category: {tool.category}")
        print(f"  Is Active: {tool.is_active}")
        print(f"  Is Premium: {tool.is_premium}")
        print(f"  Is Implemented: {tool.is_implemented}")
        print(f"  Icon: {tool.icon}")
        print(f"  Description: {tool.description}")
    except Tool.DoesNotExist:
        print("✗ Course Outline Creator tool NOT found in database!")
        
    # List all education tools
    print("\nAll education tools in database:")
    edu_tools = Tool.objects.filter(category='education').order_by('name')
    for i, tool in enumerate(edu_tools, 1):
        print(f"{i}. {tool.name} (slug: {tool.slug}, implemented: {tool.is_implemented}, active: {tool.is_active})")

if __name__ == '__main__':
    check_course_tool()