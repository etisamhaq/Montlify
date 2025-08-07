#!/usr/bin/env python
"""Simple test for youtube-transcript-api"""

try:
    from youtube_transcript_api import YouTubeTranscriptApi
    print("✅ youtube-transcript-api imported successfully")
    
    # Test with a known video that has captions
    video_id = "oHg5SJYRHA0"  # Another well-known video
    
    print(f"\nTesting with video ID: {video_id}")
    print("-" * 40)
    
    try:
        # List available transcripts
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
        
        print("Available transcripts:")
        for transcript in transcript_list:
            print(f"  - {transcript.language} ({transcript.language_code})")
            print(f"    Generated: {transcript.is_generated}")
            print(f"    Translatable: {transcript.is_translatable}")
        
        # Try to get the transcript
        transcript_data = YouTubeTranscriptApi.get_transcript(video_id)
        print(f"\n✅ Successfully fetched transcript!")
        print(f"   Segments: {len(transcript_data)}")
        
        # Show first segment
        if transcript_data:
            first = transcript_data[0]
            print(f"\nFirst segment:")
            print(f"  Start: {first['start']:.2f}s")
            print(f"  Text: {first['text'][:100]}...")
            
    except Exception as e:
        print(f"❌ Error fetching transcript: {e}")
        print(f"   Error type: {type(e).__name__}")
        
except ImportError as e:
    print(f"❌ Failed to import youtube-transcript-api: {e}")

print("\nNote: Some videos may not have transcripts available.")
print("Try videos from educational channels like TED, Khan Academy, etc.")