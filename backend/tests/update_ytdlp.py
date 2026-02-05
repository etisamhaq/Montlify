#!/usr/bin/env python
"""
Update yt-dlp to the latest version
"""
import subprocess
import sys

print("Updating yt-dlp to the latest version...")
print("="*60)

try:
    # Update yt-dlp
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        print("✅ yt-dlp updated successfully!")
        print(result.stdout)
    else:
        print("❌ Failed to update yt-dlp")
        print(result.stderr)
        
    # Check version
    result = subprocess.run(
        [sys.executable, "-m", "pip", "show", "yt-dlp"],
        capture_output=True,
        text=True
    )
    
    for line in result.stdout.split('\n'):
        if line.startswith('Version:'):
            print(f"\nCurrent {line}")
            
except Exception as e:
    print(f"Error: {e}")

print("="*60)