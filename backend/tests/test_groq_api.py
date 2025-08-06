#!/usr/bin/env python
"""
Test GROQ API configuration
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.conf import settings
from tools.ai_service import AIService

def test_groq_api():
    """Test GROQ API configuration"""
    print("Testing GROQ API configuration...")
    print(f"GROQ_API_KEY configured: {'Yes' if settings.GROQ_API_KEY and settings.GROQ_API_KEY != 'your_groq_api_key_here' else 'No'}")
    print(f"GROQ_MODEL: {settings.GROQ_MODEL}")
    
    ai_service = AIService()
    print(f"AI Service using mock: {ai_service.use_mock}")
    
    if ai_service.use_mock:
        print("\n⚠️  WARNING: AI service is using mock responses!")
        print("Please configure your GROQ_API_KEY in the .env file")
        return
    
    # Try a simple test
    try:
        print("\nTesting simple completion...")
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'Hello, API is working!' in JSON format: {\"message\": \"...\"}"}
        ]
        response = ai_service._generate_completion(messages, temperature=0.1, max_tokens=50)
        print(f"Response: {response}")
        print("\n✅ GROQ API is working correctly!")
    except Exception as e:
        print(f"\n❌ GROQ API Error: {e}")

if __name__ == '__main__':
    test_groq_api()