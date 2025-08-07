#!/usr/bin/env python
"""Debug YouTube transcript API issues"""

import sys
import traceback
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound

# The video ID you're trying
video_id = "LPZh9BOjkQs"

print(f"Testing video: https://www.youtube.com/watch?v={video_id}")
print("=" * 60)

try:
    # Method 1: Direct get_transcript
    print("\nMethod 1: Direct get_transcript")
    print("-" * 40)
    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
        print(f"✅ Success! Got {len(transcript)} segments")
    except Exception as e:
        print(f"❌ Failed: {e}")
        print(f"   Error type: {type(e).__name__}")
        
    # Method 2: List transcripts first
    print("\nMethod 2: List transcripts")
    print("-" * 40)
    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        print("Available transcripts:")
        
        for transcript in transcript_list:
            print(f"  - Language: {transcript.language} ({transcript.language_code})")
            print(f"    Auto-generated: {transcript.is_generated}")
            print(f"    Translatable: {transcript.is_translatable}")
            
            # Try to fetch this transcript
            try:
                data = transcript.fetch()
                print(f"    ✅ Can fetch: {len(data)} segments")
            except Exception as fetch_error:
                print(f"    ❌ Cannot fetch: {fetch_error}")
                
    except Exception as e:
        print(f"❌ Failed to list: {e}")
        print(f"   Error type: {type(e).__name__}")
        
    # Method 3: Try with different parameters
    print("\nMethod 3: Try with cookies/proxies disabled")
    print("-" * 40)
    try:
        # Try without cookies
        transcript = YouTubeTranscriptApi.get_transcript(
            video_id,
            cookies=None,
            proxies=None
        )
        print(f"✅ Success! Got {len(transcript)} segments")
    except Exception as e:
        print(f"❌ Failed: {e}")
        
except Exception as e:
    print(f"\n❌ Unexpected error: {e}")
    traceback.print_exc()

print("\n" + "=" * 60)
print("DIAGNOSIS:")
print("-" * 60)
print("The 'no element found' error typically means:")
print("1. YouTube's API returned empty/malformed XML")
print("2. The video might be region-restricted")
print("3. YouTube might be rate-limiting requests")
print("4. The youtube-transcript-api library might need updating")
print("\nTry:")
print("1. Update the library: pip install --upgrade youtube-transcript-api")
print("2. Use a different video")
print("3. Try again in a few minutes (rate limiting)")