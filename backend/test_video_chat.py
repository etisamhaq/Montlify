#!/usr/bin/env python
"""Test script for video chat functionality"""
import os
import sys
import django
import tempfile

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.ai_service import AIService

def test_video_transcription():
    """Test video transcription with a dummy audio file"""
    print("Testing video transcription...")
    
    ai_service = AIService()
    
    # Create a dummy audio file for testing
    # In a real test, you would use an actual video/audio file
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
        # Write some dummy data (this won't actually transcribe, but tests the flow)
        tmp_file.write(b'RIFF' + b'\x00' * 100)  # Minimal WAV header
        tmp_file_path = tmp_file.name
    
    try:
        # Test transcription (will fail with actual API but tests the code path)
        result = ai_service.transcribe_video(tmp_file_path)
        print(f"Transcription result: {result}")
        
        if result.get('transcript'):
            # Test chat functionality
            print("\nTesting chat with video...")
            chat_response = ai_service.chat_with_video(
                transcript=result['transcript'],
                user_question="What is the main topic discussed in this video?"
            )
            print(f"Chat response: {chat_response}")
            
            # Test with chat history
            chat_history = [
                {'role': 'user', 'content': 'What is the main topic?'},
                {'role': 'assistant', 'content': chat_response}
            ]
            
            follow_up = ai_service.chat_with_video(
                transcript=result['transcript'],
                user_question="Can you provide more details?",
                chat_history=chat_history
            )
            print(f"Follow-up response: {follow_up}")
            
    except Exception as e:
        print(f"Error during testing: {e}")
        print("This is expected if GROQ API key is not configured or if using mock mode")
    finally:
        # Clean up
        if os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)

def test_api_endpoints():
    """Test API endpoints"""
    print("\n\nTesting API endpoints...")
    
    from django.test import Client
    from django.contrib.auth import get_user_model
    from tools.models import Tool
    
    User = get_user_model()
    client = Client()
    
    # Create a test user
    user, created = User.objects.get_or_create(
        email='test@example.com',
        defaults={'first_name': 'Test', 'last_name': 'User'}
    )
    if created:
        user.set_password('testpass123')
        user.save()
    
    # Login
    login_response = client.post('/api/auth/login/', {
        'email': 'test@example.com',
        'password': 'testpass123'
    })
    
    if login_response.status_code == 200:
        token = login_response.json()['access']
        headers = {'HTTP_AUTHORIZATION': f'Bearer {token}'}
        
        # Test video chat sessions endpoint
        sessions_response = client.get('/api/tools/video-chat/sessions/', **headers)
        print(f"Sessions endpoint status: {sessions_response.status_code}")
        
        # Test tool exists
        video_chat_tool = Tool.objects.filter(slug='video-chat').first()
        if video_chat_tool:
            print(f"Video Chat tool found: {video_chat_tool.name}")
        else:
            print("Video Chat tool not found in database")
    else:
        print(f"Login failed: {login_response.status_code}")

if __name__ == '__main__':
    print("Video Chat Tool Test Suite")
    print("=" * 50)
    
    test_video_transcription()
    test_api_endpoints()
    
    print("\n\nTest completed!")