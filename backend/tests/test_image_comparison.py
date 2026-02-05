#!/usr/bin/env python
"""
Test script for Image Comparison Tool
"""
import os
import sys
import django
import tempfile
import shutil
from PIL import Image
import numpy as np
import hashlib

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.image_comparison_service import ImageComparisonService, ComparisonType


def create_test_images():
    """Create test JPEG images for comparison"""
    temp_dir = tempfile.mkdtemp()
    
    # Create folders
    folder_a = os.path.join(temp_dir, 'folder_a')
    folder_b = os.path.join(temp_dir, 'folder_b')
    folder_c = os.path.join(temp_dir, 'folder_c')
    
    os.makedirs(folder_a)
    os.makedirs(folder_b)
    os.makedirs(folder_c)
    
    # Create test images for Folder A (source images)
    folder_a_paths = []
    for i in range(3):
        # Create a simple image with a colored rectangle
        img = Image.new('RGB', (200, 200), color=(255, 255, 255))
        pixels = img.load()
        
        # Draw a colored rectangle
        color = ((i * 80) % 255, (i * 120) % 255, (i * 160) % 255)
        for x in range(50, 150):
            for y in range(50, 150):
                pixels[x, y] = color
        
        path = os.path.join(folder_a, f'image_a_{i}.jpg')
        img.save(path, 'JPEG')
        folder_a_paths.append(path)
    
    # Create identical copies in Folder B (for identical matching)
    folder_b_paths = []
    # Copy first image from A to B (identical)
    shutil.copy(folder_a_paths[0], os.path.join(folder_b, 'image_b_0.jpg'))
    folder_b_paths.append(os.path.join(folder_b, 'image_b_0.jpg'))
    
    # Create a different image in B
    img = Image.new('RGB', (200, 200), color=(200, 200, 200))
    pixels = img.load()
    for x in range(75, 125):
        for y in range(75, 125):
            pixels[x, y] = (255, 0, 0)
    path = os.path.join(folder_b, 'image_b_1.jpg')
    img.save(path, 'JPEG')
    folder_b_paths.append(path)
    
    # Create similar images in Folder C (for similarity matching)
    folder_c_paths = []
    for i in range(3):
        # Create images with similar shapes but different colors/positions
        img = Image.new('RGB', (200, 200), color=(255, 255, 255))
        pixels = img.load()
        
        # Draw similar rectangles with variations
        offset = i * 10
        color = ((i * 60 + 50) % 255, (i * 90 + 50) % 255, (i * 120 + 50) % 255)
        for x in range(50 + offset, 150 + offset):
            for y in range(50 + offset, 150 + offset):
                if x < 200 and y < 200:
                    pixels[x, y] = color
        
        path = os.path.join(folder_c, f'image_c_{i}.jpg')
        img.save(path, 'JPEG')
        folder_c_paths.append(path)
    
    return temp_dir, folder_a_paths, folder_b_paths, folder_c_paths


def test_image_comparison_service():
    """Test the image comparison service"""
    print("=" * 60)
    print("Testing Image Comparison Service")
    print("=" * 60)
    
    # Create test images
    temp_dir, folder_a_paths, folder_b_paths, folder_c_paths = create_test_images()
    
    try:
        # Initialize service
        service = ImageComparisonService()
        print("✓ Service initialized successfully")
        
        # Test file hash computation
        print("\n1. Testing file hash computation...")
        hash1 = service.compute_file_hash(folder_a_paths[0])
        hash2 = service.compute_file_hash(folder_b_paths[0])  # Identical copy
        hash3 = service.compute_file_hash(folder_b_paths[1])  # Different image
        
        assert hash1 == hash2, "Identical files should have same hash"
        assert hash1 != hash3, "Different files should have different hashes"
        print(f"✓ File hashing works correctly")
        
        # Test perceptual hash
        print("\n2. Testing perceptual hash...")
        phash1 = service.compute_perceptual_hash(folder_a_paths[0])
        phash2 = service.compute_perceptual_hash(folder_b_paths[0])
        print(f"✓ Perceptual hashes computed: {phash1[:16]}...")
        
        # Test deep feature extraction
        print("\n3. Testing deep feature extraction...")
        features = service.extract_deep_features(folder_a_paths[0])
        assert features.shape[0] > 0, "Features should be extracted"
        print(f"✓ Extracted {features.shape[0]} deep features")
        
        # Test geometric feature extraction
        print("\n4. Testing geometric feature extraction...")
        geo_features = service.extract_geometric_features(folder_a_paths[0])
        assert 'num_keypoints' in geo_features, "Should extract keypoints"
        assert 'aspect_ratio' in geo_features, "Should compute aspect ratio"
        print(f"✓ Extracted geometric features: {geo_features['num_keypoints']} keypoints")
        
        # Test color histogram
        print("\n5. Testing color histogram...")
        hist = service.compute_color_histogram(folder_a_paths[0])
        assert hist.shape[0] == 768, "Histogram should have 768 bins (256*3)"
        print(f"✓ Computed color histogram with {hist.shape[0]} bins")
        
        # Test identical matching
        print("\n6. Testing identical matching...")
        identical_matches = service.find_identical_matches(folder_a_paths, folder_b_paths)
        assert len(identical_matches) > 0, "Should find at least one identical match"
        print(f"✓ Found {len(identical_matches)} identical matches")
        for match in identical_matches:
            print(f"  - {os.path.basename(match.source_image)} → {os.path.basename(match.target_image)}: {match.similarity_score:.2f}")
        
        # Test similar matching
        print("\n7. Testing similar matching...")
        similar_matches = service.find_similar_matches(folder_a_paths, folder_c_paths, similarity_threshold=0.3)
        print(f"✓ Found {len(similar_matches)} similar matches")
        for match in similar_matches[:3]:  # Show top 3
            print(f"  - {os.path.basename(match.source_image)} → {os.path.basename(match.target_image)}: {match.similarity_score:.2f}")
        
        # Test complete comparison
        print("\n8. Testing complete comparison...")
        result = service.compare_images(folder_a_paths, folder_b_paths, folder_c_paths)
        
        assert result['success'] == True, "Comparison should succeed"
        assert 'identical_matches' in result, "Should have identical matches"
        assert 'similar_matches' in result, "Should have similar matches"
        assert 'statistics' in result, "Should have statistics"
        
        print("✓ Complete comparison successful")
        print(f"\nStatistics:")
        print(f"  - Images in Folder A: {result['statistics']['images_in_folder_a']}")
        print(f"  - Images in Folder B: {result['statistics']['images_in_folder_b']}")
        print(f"  - Images in Folder C: {result['statistics']['images_in_folder_c']}")
        print(f"  - Total identical matches: {result['statistics']['total_identical']}")
        print(f"  - Total similar matches: {result['statistics']['total_similar']}")
        
        print("\n" + "=" * 60)
        print("✅ All tests passed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        # Clean up
        shutil.rmtree(temp_dir)
        print("\nTest images cleaned up")


def test_api_endpoint():
    """Test the API endpoint"""
    print("\n" + "=" * 60)
    print("Testing API Endpoint")
    print("=" * 60)
    
    from django.test import Client
    from django.core.files.uploadedfile import SimpleUploadedFile
    
    client = Client()
    
    # Create test images
    temp_dir, folder_a_paths, folder_b_paths, folder_c_paths = create_test_images()
    
    try:
        # Prepare form data
        data = {
            'similarity_threshold': '0.7'
        }
        
        # Add images as uploaded files
        files = {}
        
        for i, path in enumerate(folder_a_paths):
            with open(path, 'rb') as f:
                files[f'folder_a'] = SimpleUploadedFile(
                    f'image_a_{i}.jpg',
                    f.read(),
                    content_type='image/jpeg'
                )
        
        for i, path in enumerate(folder_b_paths):
            with open(path, 'rb') as f:
                files[f'folder_b'] = SimpleUploadedFile(
                    f'image_b_{i}.jpg',
                    f.read(),
                    content_type='image/jpeg'
                )
        
        for i, path in enumerate(folder_c_paths):
            with open(path, 'rb') as f:
                files[f'folder_c'] = SimpleUploadedFile(
                    f'image_c_{i}.jpg',
                    f.read(),
                    content_type='image/jpeg'
                )
        
        # Make request
        print("Making API request to /api/tools/image-comparison/compare/")
        response = client.post('/api/tools/image-comparison/compare/', data=data, files=files)
        
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("✓ API endpoint working correctly")
                print(f"  - Found {len(result.get('identical_matches', []))} identical matches")
                print(f"  - Found {len(result.get('similar_matches', []))} similar matches")
            else:
                print(f"❌ API returned error: {result.get('error')}")
        else:
            print(f"❌ API returned status {response.status_code}")
            print(f"Response: {response.content}")
    
    except Exception as e:
        print(f"❌ API test failed: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        # Clean up
        shutil.rmtree(temp_dir)


if __name__ == '__main__':
    print("Starting Image Comparison Tool Tests\n")
    
    # Test the service directly
    test_image_comparison_service()
    
    # Test the API endpoint
    # Note: This requires the Django server to be running
    # test_api_endpoint()
    
    print("\n✅ All tests completed!")