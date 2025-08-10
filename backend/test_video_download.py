#!/usr/bin/env python
"""
Test script for YouTube video downloader
"""
import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.video_download_service import VideoDownloadService


def test_video_info():
    """Test getting video information"""
    service = VideoDownloadService()
    
    # Test URL that was having issues
    test_url = "https://www.youtube.com/watch?v=tQHAwV9B8hQ"
    
    print("Testing video info extraction...")
    print(f"URL: {test_url}")
    print("-" * 60)
    
    try:
        info = service.get_video_info(test_url)
        
        if 'error' in info:
            print(f"❌ Error: {info['error']}")
            return False
        
        print(f"✓ Title: {info.get('title', 'Unknown')}")
        print(f"✓ Duration: {info.get('duration', 0)} seconds")
        print(f"✓ Uploader: {info.get('uploader', 'Unknown')}")
        print(f"✓ Available formats: {len(info.get('formats', []))}")
        
        for fmt in info.get('formats', [])[:3]:
            print(f"  - {fmt.get('quality')}: {fmt.get('ext')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_video_download():
    """Test downloading a video"""
    service = VideoDownloadService()
    
    # Use a short video for testing
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Roll (short video)
    
    print("\nTesting video download...")
    print(f"URL: {test_url}")
    print("-" * 60)
    
    try:
        # Try downloading at 360p for faster test
        result = service.download_video(test_url, quality='360p', format='mp4')
        
        if not result.get('success'):
            print(f"❌ Download failed: {result.get('error')}")
            return False
        
        print(f"✓ Download successful!")
        print(f"✓ File: {result.get('file_name')}")
        print(f"✓ Size: {result.get('file_size', 0) / 1024 / 1024:.2f} MB")
        print(f"✓ Format: {result.get('format')}")
        print(f"✓ Quality: {result.get('quality')}")
        
        # Clean up the test file
        if result.get('file_path') and os.path.exists(result['file_path']):
            os.remove(result['file_path'])
            print("✓ Test file cleaned up")
        
        return True
        
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    print("="*60)
    print("YouTube Video Downloader Test")
    print("="*60)
    
    # Test info extraction
    info_success = test_video_info()
    
    # Test download
    download_success = test_video_download()
    
    print("\n" + "="*60)
    if info_success and download_success:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed")
    print("="*60)