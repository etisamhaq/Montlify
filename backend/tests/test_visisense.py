#!/usr/bin/env python3
"""Test VisiSense AI functionality"""

import requests
import base64
from PIL import Image, ImageDraw, ImageFont
import io

# Create a test image with text
def create_test_image():
    # Create an image with white background
    img = Image.new('RGB', (800, 400), color='white')
    draw = ImageDraw.Draw(img)
    
    # Add some text to the image
    # Simple text without Unicode for testing
    lines = [
        "Welcome to VisiSense AI!",
        "",
        "This is a test image with multiple lines of text.",
        "Here we can test the OCR capabilities.",
        "",
        "Features:",
        "- Extract text from images",
        "- Multi-language support",
        "- AI-powered analysis",
        "- Real-time Q&A",
        "",
        "Test numbers: 123, 456, 789",
        "Email: test@example.com"
    ]
    
    # Draw each line separately
    y_position = 50
    for line in lines:
        draw.text((50, y_position), line, fill='black')
        y_position += 25
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    img_str = base64.b64encode(buffer.getvalue()).decode()
    
    return f"data:image/png;base64,{img_str}"

def test_visisense_api():
    """Test the VisiSense API endpoint"""
    
    # Create test image
    print("Creating test image...")
    image_data = create_test_image()
    
    # Test the analyze endpoint
    url = "http://localhost:8000/api/tools/visisense-ai/analyze/"
    
    payload = {
        "image": image_data,
        "question": "What features are mentioned in this image?",
        "language": "eng"
    }
    
    print("Sending request to VisiSense API...")
    try:
        response = requests.post(url, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ SUCCESS! VisiSense API is working!\n")
            print("Response:")
            print("-" * 50)
            
            if 'result' in result:
                res = result['result']
                if res.get('success'):
                    print(f"Extracted Text:\n{res.get('extracted_text', 'N/A')[:200]}...")
                    print(f"\nDetected Language: {res.get('detected_language', 'N/A')}")
                    print(f"Word Count: {res.get('word_count', 'N/A')}")
                    print(f"\nAI Analysis:\n{res.get('analysis', 'N/A')[:300]}...")
                else:
                    print(f"Error: {res.get('error', 'Unknown error')}")
            
            print("-" * 50)
            print(f"Processing Time: {result.get('processing_time', 'N/A')} seconds")
        else:
            print(f"\n❌ Error: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("VISISENSE AI TEST")
    print("=" * 60)
    test_visisense_api()
    print("\nTest complete!")