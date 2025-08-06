#!/usr/bin/env python
"""
Test script to verify AI tools are working correctly
Run with: docker compose -f docker-compose.dev.yml exec backend python test_tools.py
"""

import os
import sys
import django
import json

# Setup Django
sys.path.insert(0, '/app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.ai_service import AIService

def test_tools():
    """Test various AI tools"""
    print("=" * 50)
    print("Testing AI Tools Integration")
    print("=" * 50)
    
    # Initialize AI service
    service = AIService()
    
    # Check if using mock responses
    if service.use_mock:
        print("⚠️  WARNING: AI Service is using MOCK responses!")
        print(f"   GROQ_API_KEY status: {os.getenv('GROQ_API_KEY', 'NOT SET')}")
    else:
        print("✓ AI Service initialized with real API")
        print(f"   Using model: {service.model}")
    
    print("\n" + "=" * 50 + "\n")
    
    # Test 1: Grammar Check
    print("1. Testing Grammar Check:")
    test_text = "Pakistan, officially the Islamic Republic of Pakistan, is a country in South Asia. It is the fifth-most populous country, with a population of over 241.5 million, having the second-largest Muslim population as of 2023. Islamabad is the nation's capital, while Karachi is its largest city and financial centre."
    
    try:
        result = service.check_grammar(test_text)
        print(f"   ✓ Grammar check completed")
        print(f"   - Corrected text: {result['corrected_text'][:100]}...")
        print(f"   - Errors found: {len(result.get('errors', []))}")
        print(f"   - Suggestions: {len(result.get('suggestions', []))}")
        
        # Check if result contains [MOCK]
        if '[MOCK]' in str(result):
            print("   ⚠️  Result contains [MOCK] - using mock responses!")
    except Exception as e:
        print(f"   ✗ Grammar check failed: {e}")
    
    print("\n" + "-" * 50 + "\n")
    
    # Test 2: Paraphrase
    print("2. Testing Paraphrase:")
    test_text_short = "The quick brown fox jumps over the lazy dog."
    
    try:
        result = service.paraphrase(test_text_short, mode="standard")
        print(f"   ✓ Paraphrase completed")
        print(f"   - Result: {result}")
        
        if '[MOCK' in result:
            print("   ⚠️  Result contains [MOCK] - using mock responses!")
    except Exception as e:
        print(f"   ✗ Paraphrase failed: {e}")
    
    print("\n" + "-" * 50 + "\n")
    
    # Test 3: Summarize
    print("3. Testing Summarization:")
    
    try:
        result = service.summarize(test_text, length="short")
        print(f"   ✓ Summarization completed")
        print(f"   - Result: {result}")
        
        if '[MOCK' in result:
            print("   ⚠️  Result contains [MOCK] - using mock responses!")
    except Exception as e:
        print(f"   ✗ Summarization failed: {e}")
    
    print("\n" + "=" * 50)
    print("Test completed")
    print("=" * 50)

if __name__ == "__main__":
    test_tools()