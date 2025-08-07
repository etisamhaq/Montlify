#!/usr/bin/env python
"""
Test YouTube transcript tool functionality
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.models import Tool, YouTubeTranscript
from tools.youtube_service import YouTubeService
from tools.ai_service import AIService


def test_youtube_tool():
    """Test YouTube transcript tool setup"""
    
    print("=" * 60)
    print("YOUTUBE TRANSCRIPT TOOL TEST")
    print("=" * 60)
    
    # Check if tool exists
    tool = Tool.objects.filter(slug='youtube-transcript').first()
    if tool:
        print(f"✅ Tool found: {tool.name}")
        print(f"   - Category: {tool.category}")
        print(f"   - Premium: {tool.is_premium}")
        print(f"   - Implemented: {tool.is_implemented}")
        print(f"   - Active: {tool.is_active}")
    else:
        print("❌ Tool not found in database")
        print("   Run: python init_db.py")
        return
    
    # Test YouTube service
    print("\n" + "-" * 40)
    print("Testing YouTube Service...")
    print("-" * 40)
    
    youtube_service = YouTubeService()
    
    # Test URL extraction
    test_urls = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ",
        "dQw4w9WgXcQ"
    ]
    
    for url in test_urls:
        video_id = youtube_service.extract_video_id(url)
        print(f"URL: {url}")
        print(f"Extracted ID: {video_id}")
        print()
    
    # Test AI service
    print("-" * 40)
    print("Testing AI Service...")
    print("-" * 40)
    
    ai_service = AIService()
    
    # Check if methods exist
    methods = [
        'generate_youtube_summary',
        'extract_youtube_key_points', 
        'chat_with_youtube'
    ]
    
    for method in methods:
        if hasattr(ai_service, method):
            print(f"✅ Method exists: {method}")
        else:
            print(f"❌ Method missing: {method}")
    
    # Check model
    print("\n" + "-" * 40)
    print("Testing Database Model...")
    print("-" * 40)
    
    try:
        # Check if we can query the model
        count = YouTubeTranscript.objects.count()
        print(f"✅ YouTubeTranscript model accessible")
        print(f"   Current sessions: {count}")
    except Exception as e:
        print(f"❌ Model error: {e}")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)
    print("\nTo test with a real YouTube URL:")
    print("1. Ensure GROQ_API_KEY is configured in .env")
    print("2. Visit: http://localhost:3000/tools/youtube-transcript")
    print("3. Enter a YouTube URL to test")
    

if __name__ == '__main__':
    test_youtube_tool()