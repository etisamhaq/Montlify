#!/usr/bin/env python
"""
Test script for PNG image support in Image Comparison Tool
"""
import os
import sys
import django
import tempfile
import shutil
from PIL import Image
import numpy as np

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.image_comparison_service_lite import ImageComparisonServiceLite


def create_test_images_png():
    """Create test PNG images for comparison"""
    temp_dir = tempfile.mkdtemp()
    
    # Create folders
    folder_a = os.path.join(temp_dir, 'folder_a')
    folder_b = os.path.join(temp_dir, 'folder_b')
    folder_c = os.path.join(temp_dir, 'folder_c')
    
    os.makedirs(folder_a)
    os.makedirs(folder_b)
    os.makedirs(folder_c)
    
    # Create test PNG images for Folder A
    folder_a_paths = []
    for i in range(2):
        # Create a simple image with transparency
        img = Image.new('RGBA', (200, 200), color=(255, 255, 255, 0))
        pixels = img.load()
        
        # Draw a colored rectangle with transparency
        color = ((i * 80) % 255, (i * 120) % 255, (i * 160) % 255, 200)
        for x in range(50, 150):
            for y in range(50, 150):
                pixels[x, y] = color
        
        path = os.path.join(folder_a, f'image_a_{i}.png')
        img.save(path, 'PNG')
        folder_a_paths.append(path)
    
    # Create JPEG images for mixed format testing
    img_jpeg = Image.new('RGB', (200, 200), color=(255, 255, 255))
    pixels_jpeg = img_jpeg.load()
    for x in range(60, 140):
        for y in range(60, 140):
            pixels_jpeg[x, y] = (100, 150, 200)
    path_jpeg = os.path.join(folder_a, 'image_a_jpeg.jpg')
    img_jpeg.save(path_jpeg, 'JPEG')
    folder_a_paths.append(path_jpeg)
    
    # Create identical copy in Folder B (PNG)
    folder_b_paths = []
    shutil.copy(folder_a_paths[0], os.path.join(folder_b, 'image_b_0.png'))
    folder_b_paths.append(os.path.join(folder_b, 'image_b_0.png'))
    
    # Create different PNG in B
    img = Image.new('RGBA', (200, 200), color=(200, 200, 200, 255))
    pixels = img.load()
    for x in range(75, 125):
        for y in range(75, 125):
            pixels[x, y] = (255, 0, 0, 255)
    path = os.path.join(folder_b, 'image_b_1.png')
    img.save(path, 'PNG')
    folder_b_paths.append(path)
    
    # Create similar PNG images in Folder C
    folder_c_paths = []
    for i in range(2):
        img = Image.new('RGBA', (200, 200), color=(255, 255, 255, 255))
        pixels = img.load()
        
        # Similar rectangles with variations
        offset = i * 10
        color = ((i * 60 + 50) % 255, (i * 90 + 50) % 255, (i * 120 + 50) % 255, 255)
        for x in range(50 + offset, min(150 + offset, 200)):
            for y in range(50 + offset, min(150 + offset, 200)):
                if x < 200 and y < 200:
                    pixels[x, y] = color
        
        path = os.path.join(folder_c, f'image_c_{i}.png')
        img.save(path, 'PNG')
        folder_c_paths.append(path)
    
    return temp_dir, folder_a_paths, folder_b_paths, folder_c_paths


def test_png_support():
    """Test PNG image support in the comparison service"""
    print("=" * 60)
    print("Testing PNG Image Support")
    print("=" * 60)
    
    # Create test images
    temp_dir, folder_a_paths, folder_b_paths, folder_c_paths = create_test_images_png()
    
    try:
        # Initialize service
        service = ImageComparisonServiceLite()
        print("✓ Service initialized successfully")
        
        # Test with PNG images
        print("\n1. Testing PNG image processing...")
        for path in folder_a_paths:
            ext = os.path.splitext(path)[1]
            file_hash = service.compute_file_hash(path)
            phash = service.compute_perceptual_hash(path)
            print(f"  ✓ Processed {os.path.basename(path)} ({ext}): hash={file_hash[:8]}..., phash={phash[:8]}...")
        
        # Test identical matching with PNG
        print("\n2. Testing identical matching with PNG images...")
        identical_matches = service.find_identical_matches(folder_a_paths, folder_b_paths)
        print(f"✓ Found {len(identical_matches)} identical matches")
        for match in identical_matches:
            print(f"  - {os.path.basename(match.source_image)} → {os.path.basename(match.target_image)}: {match.similarity_score:.2f}")
        
        # Test similar matching with PNG
        print("\n3. Testing similar matching with PNG images...")
        similar_matches = service.find_similar_matches(folder_a_paths, folder_c_paths, similarity_threshold=0.3)
        print(f"✓ Found {len(similar_matches)} similar matches")
        for match in similar_matches[:3]:
            print(f"  - {os.path.basename(match.source_image)} → {os.path.basename(match.target_image)}: {match.similarity_score:.2f}")
        
        # Test complete comparison with mixed formats
        print("\n4. Testing complete comparison with mixed JPEG/PNG...")
        result = service.compare_images(folder_a_paths, folder_b_paths, folder_c_paths)
        
        assert result['success'] == True, "Comparison should succeed"
        print("✓ Mixed format comparison successful")
        print(f"\nStatistics:")
        print(f"  - Images in Folder A: {result['statistics']['images_in_folder_a']} (PNG + JPEG)")
        print(f"  - Images in Folder B: {result['statistics']['images_in_folder_b']} (PNG)")
        print(f"  - Images in Folder C: {result['statistics']['images_in_folder_c']} (PNG)")
        print(f"  - Total identical matches: {result['statistics']['total_identical']}")
        print(f"  - Total similar matches: {result['statistics']['total_similar']}")
        
        print("\n" + "=" * 60)
        print("✅ PNG support test passed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        # Clean up
        shutil.rmtree(temp_dir)
        print("\nTest images cleaned up")


if __name__ == '__main__':
    print("Starting PNG Support Test\n")
    test_png_support()
    print("\n✅ All PNG tests completed!")