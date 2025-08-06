#!/usr/bin/env python
"""Test Title Generator functionality"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.ai_service import AIService
from tools.models import Tool
from django.test import Client
import json

def test_title_generator():
    print("Testing Title Generator Tool")
    print("=" * 80)
    
    # Test AI Service directly
    print("\n1. Testing AI Service generate_title method:")
    print("-" * 80)
    
    ai_service = AIService()
    
    test_content = """
    Artificial Intelligence is revolutionizing the way we work and live. 
    From autonomous vehicles to personalized medicine, AI is transforming 
    every industry. This comprehensive guide explores the latest developments 
    in machine learning, neural networks, and deep learning technologies.
    """
    
    styles = ['engaging', 'academic', 'seo', 'creative', 'professional']
    
    for style in styles:
        print(f"\nStyle: {style}")
        try:
            titles = ai_service.generate_title(test_content, style)
            for i, title in enumerate(titles, 1):
                print(f"  {i}. {title}")
        except Exception as e:
            print(f"  Error: {e}")
    
    # Test API endpoint
    print("\n\n2. Testing API Endpoint:")
    print("-" * 80)
    
    client = Client()
    
    # Check if tool exists
    tool = Tool.objects.filter(slug='title-generator').first()
    if tool:
        print(f"Tool found: {tool.name} (implemented={tool.is_implemented})")
    else:
        print("ERROR: Title Generator tool not found in database!")
        return
    
    # Test the API
    test_data = {
        'content': test_content,
        'style': 'engaging'
    }
    
    response = client.post(
        '/api/tools/title-generator/',
        data=json.dumps(test_data),
        content_type='application/json'
    )
    
    print(f"\nAPI Response Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Generated {len(data.get('result', []))} titles:")
        for i, title in enumerate(data.get('result', []), 1):
            print(f"  {i}. {title}")
    else:
        print(f"Error: {response.content}")
    
    # Test different styles via API
    print("\n\n3. Testing Different Styles via API:")
    print("-" * 80)
    
    for style in ['seo', 'creative']:
        print(f"\nStyle: {style}")
        response = client.post(
            '/api/tools/title-generator/',
            data=json.dumps({'content': test_content, 'style': style}),
            content_type='application/json'
        )
        
        if response.status_code == 200:
            titles = response.json().get('result', [])
            print(f"  Generated {len(titles)} titles")
            if titles:
                print(f"  First title: {titles[0]}")
        else:
            print(f"  Error: {response.status_code}")

if __name__ == '__main__':
    test_title_generator()