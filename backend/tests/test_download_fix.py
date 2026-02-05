#!/usr/bin/env python
"""
Test video download with fixed format selection
"""
import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.video_download_service import VideoDownloadService


def test_download():
    """Test downloading a video with the fixed service"""
    service = VideoDownloadService()
    
    # Test URL - use a short video
    test_url = "https://www.youtube.com/watch?v=zQ19kktbt-k"
    
    print("Testing video download with fixed format selection...")
    print("=" * 60)
    print(f"URL: {test_url}")
    print("-" * 60)
    
    # First get info to see what's available
    print("\n1. Getting video info...")
    info = service.get_video_info(test_url)
    
    if 'error' in info:
        print(f"❌ Error getting info: {info['error']}")
        return False
    
    print(f"✓ Title: {info.get('title', 'Unknown')}")
    print(f"✓ Duration: {info.get('duration', 0)} seconds")
    print(f"✓ Available formats: {len(info.get('formats', []))}")
    
    # Try downloading with default settings (no quality specified)
    print("\n2. Attempting download with auto quality...")
    result = service.download_video(test_url, quality='best', format='mp4')
    
    if not result.get('success'):
        print(f"❌ Download failed: {result.get('error')}")
        return False
    
    print(f"✓ Download successful!")
    print(f"✓ File: {result.get('file_name')}")
    print(f"✓ Size: {result.get('file_size', 0) / 1024 / 1024:.2f} MB")
    print(f"✓ Format: {result.get('format')}")
    
    # Clean up
    if result.get('file_path') and os.path.exists(result['file_path']):
        os.remove(result['file_path'])
        print("✓ Test file cleaned up")
    
    return True


if __name__ == '__main__':
    print("="*60)
    print("Video Download Fix Test")
    print("="*60)
    
    success = test_download()
    
    print("\n" + "="*60)
    if success:
        print("✅ Download test passed!")
    else:
        print("❌ Download test failed")
    print("="*60)