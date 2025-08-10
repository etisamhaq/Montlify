#!/usr/bin/env python
"""
Update Image Comparison Tool information
"""
import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.models import Tool

# Update the tool information
try:
    tool = Tool.objects.get(slug='image-comparison')
    tool.name = 'Image Comparison Tool'
    tool.description = 'Compare JPEG and PNG images across folders to identify identical and similar matches using advanced ML algorithms for shape, design, and geometric characteristics.'
    tool.save()
    print(f"✅ Updated tool: {tool.name}")
    print(f"   Description: {tool.description}")
except Tool.DoesNotExist:
    print("❌ Tool not found")
except Exception as e:
    print(f"❌ Error: {e}")