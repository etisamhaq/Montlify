#!/usr/bin/env python
"""
Simple test for yt-dlp to diagnose format issues
"""
import yt_dlp

# Test URL
url = "https://www.youtube.com/watch?v=tQHAwV9B8hQ"

print("Testing yt-dlp with minimal options...")
print("=" * 60)

# Minimal options - let yt-dlp handle everything
opts = {
    'quiet': False,  # Show output for debugging
    'no_warnings': False,
    'skip_download': True,  # Just get info, don't download
}

print(f"URL: {url}")
print("-" * 60)

try:
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        
        print(f"✓ Video Title: {info.get('title', 'Unknown')}")
        print(f"✓ Duration: {info.get('duration', 0)} seconds")
        print(f"✓ Uploader: {info.get('uploader', 'Unknown')}")
        
        # Show available formats
        if 'formats' in info:
            print(f"\n✓ Available formats: {len(info['formats'])}")
            # Show first 5 formats
            for i, fmt in enumerate(info['formats'][:5]):
                print(f"  Format {i+1}:")
                print(f"    - ID: {fmt.get('format_id')}")
                print(f"    - Extension: {fmt.get('ext')}")
                print(f"    - Resolution: {fmt.get('resolution', 'N/A')}")
                print(f"    - Note: {fmt.get('format_note', 'N/A')}")
        
        print("\n✅ yt-dlp is working correctly!")
        
except Exception as e:
    print(f"\n❌ Error: {str(e)}")
    import traceback
    traceback.print_exc()

print("=" * 60)