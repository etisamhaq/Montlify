#!/usr/bin/env python
"""Test the robust YouTube service"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.youtube_robust_service import YouTubeRobustService

video_id = "LPZh9BOjkQs"  # Your video

print(f"Testing video: {video_id}")
print("=" * 60)

# Test each method individually
print("\n1. Testing PyTube method...")
print("-" * 40)
result = YouTubeRobustService.get_transcript_pytube(video_id)
if result['success']:
    print(f"✅ SUCCESS with PyTube!")
    print(f"   Transcript length: {len(result['transcript'])} chars")
    print(f"   Title: {result.get('title', 'N/A')}")
else:
    print(f"❌ Failed: {result.get('error')}")

print("\n2. Testing Retry method...")
print("-" * 40)
result = YouTubeRobustService.get_transcript_with_retry(video_id, max_retries=2)
if result['success']:
    print(f"✅ SUCCESS with Retry!")
    print(f"   Transcript length: {len(result['transcript'])} chars")
else:
    print(f"❌ Failed: {result.get('error')}")

print("\n3. Testing Manual extraction...")
print("-" * 40)
result = YouTubeRobustService.get_transcript_manual(video_id)
if result['success']:
    print(f"✅ SUCCESS with Manual!")
    print(f"   Transcript length: {len(result['transcript'])} chars")
else:
    print(f"❌ Failed: {result.get('error')}")

print("\n4. Testing Combined method...")
print("-" * 40)
result = YouTubeRobustService.get_transcript_combined(video_id)
if result['success']:
    print(f"✅ FINAL SUCCESS using {result['method']}!")
    print(f"   Transcript preview: {result['transcript'][:200]}...")
else:
    print(f"❌ All methods failed")

print("\n" + "=" * 60)
print("Note: If all methods fail, YouTube may be blocking the server IP.")
print("This is common on cloud/VPS servers. Consider:")
print("1. Using a proxy/VPN")
print("2. Running locally")
print("3. Using YouTube Data API v3 with an API key")