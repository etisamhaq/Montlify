#!/usr/bin/env python
"""
Setup and verify YouTube Transcript tool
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
from django.contrib.auth import get_user_model

User = get_user_model()


def setup_youtube_tool():
    """Ensure YouTube Transcript tool is properly set up"""
    
    print("=" * 60)
    print("SETTING UP YOUTUBE TRANSCRIPT TOOL")
    print("=" * 60)
    
    # Create or update the tool
    tool, created = Tool.objects.update_or_create(
        slug='youtube-transcript',
        defaults={
            'name': 'YouTube Transcript & Summary',
            'description': 'Extract transcripts from YouTube videos and get AI-powered summaries, key points, and interactive chat about the video content.',
            'category': 'utility',
            'icon': 'play-circle',
            'is_premium': True,
            'is_implemented': True,
            'is_active': True
        }
    )
    
    if created:
        print(f"✅ Created new tool: {tool.name}")
    else:
        print(f"✅ Updated existing tool: {tool.name}")
    
    print(f"\nTool Details:")
    print(f"  - ID: {tool.id}")
    print(f"  - Slug: {tool.slug}")
    print(f"  - Category: {tool.category}")
    print(f"  - Icon: {tool.icon}")
    print(f"  - Premium: {tool.is_premium}")
    print(f"  - Implemented: {tool.is_implemented}")
    print(f"  - Active: {tool.is_active}")
    print(f"  - Usage Count: {tool.usage_count}")
    
    # Verify all tools
    print("\n" + "-" * 40)
    print("All Active Tools:")
    print("-" * 40)
    
    tools = Tool.objects.filter(is_active=True, is_implemented=True).order_by('category', 'name')
    for t in tools:
        marker = "→" if t.slug == 'youtube-transcript' else " "
        print(f"{marker} [{t.category}] {t.name} ({t.slug})")
    
    print("\n" + "=" * 60)
    print("SETUP COMPLETE!")
    print("=" * 60)
    print("\n📌 Next Steps:")
    print("1. Restart the frontend if needed:")
    print("   docker compose -f docker-compose.dev.yml restart frontend")
    print("\n2. Access the tool at:")
    print("   http://localhost:3000/tools/youtube-transcript")
    print("\n3. Test with a YouTube URL like:")
    print("   https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    

if __name__ == '__main__':
    setup_youtube_tool()