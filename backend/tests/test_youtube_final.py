#!/usr/bin/env python
"""
Final test for YouTube transcript tool
"""
import os
import sys
import django
import json

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.models import Tool, YouTubeTranscript
from tools.youtube_service import YouTubeService
from django.contrib.auth import get_user_model

User = get_user_model()


def test_youtube_tool():
    """Test YouTube transcript tool"""
    
    print("=" * 60)
    print("YOUTUBE TRANSCRIPT TOOL - FINAL TEST")
    print("=" * 60)
    
    # 1. Check database table
    print("\n1. Database Check:")
    print("-" * 40)
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'youtube_transcripts'
                );
            """)
            exists = cursor.fetchone()[0]
            if exists:
                print("✅ Table 'youtube_transcripts' exists")
                
                # Count records
                cursor.execute("SELECT COUNT(*) FROM youtube_transcripts")
                count = cursor.fetchone()[0]
                print(f"   Records in table: {count}")
            else:
                print("❌ Table 'youtube_transcripts' does not exist!")
    except Exception as e:
        print(f"❌ Database error: {e}")
    
    # 2. Check tool exists
    print("\n2. Tool Registration:")
    print("-" * 40)
    tool = Tool.objects.filter(slug='youtube-transcript').first()
    if tool:
        print(f"✅ Tool registered: {tool.name}")
        print(f"   - Active: {tool.is_active}")
        print(f"   - Implemented: {tool.is_implemented}")
    else:
        print("❌ Tool not found!")
    
    # 3. Test YouTube service
    print("\n3. YouTube Service Test:")
    print("-" * 40)
    youtube_service = YouTubeService()
    
    # Test with a known video that should have captions
    # Using a TED talk as they usually have good captions
    test_urls = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",  # Rick Roll (usually has captions)
        "https://youtu.be/dQw4w9WgXcQ",  # Short URL format
        "dQw4w9WgXcQ"  # Just ID
    ]
    
    for url in test_urls:
        video_id = youtube_service.extract_video_id(url)
        print(f"URL: {url}")
        print(f"→ Video ID: {video_id}")
    
    # 4. Test transcript extraction (with a video that likely has captions)
    print("\n4. Transcript Extraction Test:")
    print("-" * 40)
    print("Testing with a sample video...")
    
    # This is a popular video that should have captions
    test_video_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    
    try:
        result = youtube_service.get_video_info(test_video_url)
        if result['success']:
            print("✅ Transcript extracted successfully!")
            print(f"   - Video ID: {result['video_id']}")
            print(f"   - Language: {result.get('language', 'N/A')}")
            print(f"   - Duration: {result.get('duration', 0):.0f} seconds")
            print(f"   - Transcript length: {len(result.get('transcript', ''))} characters")
            print(f"   - Auto-generated: {result.get('is_generated', False)}")
        else:
            print(f"⚠️  Could not extract transcript: {result['error']}")
            print("   This is normal if the video doesn't have captions.")
    except Exception as e:
        print(f"❌ Error testing transcript: {e}")
    
    # 5. Check API endpoints
    print("\n5. API Endpoints:")
    print("-" * 40)
    endpoints = [
        "/api/tools/youtube-transcript/",
        "/api/tools/youtube-transcript/sessions/",
        "/api/tools/youtube-transcript/chat/"
    ]
    
    for endpoint in endpoints:
        print(f"   {endpoint}")
    
    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)
    print("\nNext Steps:")
    print("1. Visit: http://localhost:3000/tools/youtube-transcript")
    print("2. Try these videos with captions:")
    print("   - TED Talks: https://www.youtube.com/user/TEDtalksDirector")
    print("   - Khan Academy: https://www.youtube.com/user/khanacademy")
    print("   - Educational channels usually have good captions")
    print("\nNote: Not all YouTube videos have captions/transcripts available.")
    

if __name__ == '__main__':
    test_youtube_tool()