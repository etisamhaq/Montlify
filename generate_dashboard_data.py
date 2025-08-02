#!/usr/bin/env python3
"""Generate some tool usage data for dashboard testing"""

import requests
import json
import time

# First, login to get auth token
login_data = {
    "email": "newuser@example.com",
    "password": "StrongPassword123!@#"
}

login_url = "http://localhost:8000/api/auth/login/"
response = requests.post(login_url, json=login_data)

if response.status_code == 200:
    tokens = response.json()['tokens']
    access_token = tokens['access']
    print("Login successful!")
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    # Use different tools to generate activity
    tools_to_use = [
        {
            "url": "http://localhost:8000/api/tools/paraphrase/",
            "data": {
                "text": "This is a test sentence that needs to be paraphrased.",
                "mode": "standard"
            }
        },
        {
            "url": "http://localhost:8000/api/tools/grammar-check/",
            "data": {
                "text": "This are a test sentence with grammer mistakes."
            }
        },
        {
            "url": "http://localhost:8000/api/tools/summarizer/",
            "data": {
                "text": "Artificial Intelligence (AI) has rapidly evolved from a futuristic concept to a practical technology that permeates various aspects of our daily lives. From virtual assistants like Siri and Alexa to recommendation systems on Netflix and Amazon, AI technologies are becoming increasingly sophisticated and ubiquitous. Machine learning, a subset of AI, enables computers to learn from data without being explicitly programmed, leading to breakthroughs in areas such as natural language processing, computer vision, and predictive analytics.",
                "length": "short"
            }
        },
        {
            "url": "http://localhost:8000/api/tools/citation-generator/",
            "data": {
                "source_info": {
                    "type": "book",
                    "authors": "Smith, John D.",
                    "title": "The Future of AI",
                    "year": "2024",
                    "publisher": "Tech Publications",
                    "city": "New York"
                },
                "style": "apa"
            }
        },
        {
            "url": "http://localhost:8000/api/tools/flashcard-creator/",
            "data": {
                "text": "The solar system consists of the Sun and the celestial objects that orbit it. There are eight planets: Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus, and Neptune. The inner planets (Mercury, Venus, Earth, and Mars) are rocky, while the outer planets (Jupiter, Saturn, Uranus, and Neptune) are gas giants. The asteroid belt lies between Mars and Jupiter.",
                "num_cards": 5
            }
        }
    ]
    
    print("\nGenerating tool usage data...")
    for i, tool in enumerate(tools_to_use, 1):
        print(f"\n{i}. Using {tool['url'].split('/')[-2]} tool...")
        tool_response = requests.post(tool['url'], json=tool['data'], headers=headers)
        
        if tool_response.status_code == 200:
            result = tool_response.json()
            print(f"   Success! Processing time: {result.get('processing_time', 0):.2f}s")
            print(f"   Usage ID: {result.get('usage_id', 'N/A')}")
        else:
            print(f"   Failed: {tool_response.status_code}")
            print(f"   Error: {tool_response.text}")
        
        # Small delay between requests
        time.sleep(0.5)
    
    print("\n\nNow checking updated dashboard stats...")
    time.sleep(1)
    
    # Check updated stats
    stats_url = "http://localhost:8000/api/dashboard/stats/"
    stats_response = requests.get(stats_url, headers=headers)
    
    if stats_response.status_code == 200:
        stats = stats_response.json()
        print("\nUpdated Dashboard Stats:")
        print(f"  Monthly Usage: {stats['stats']['monthly_usage']['current']}/{stats['stats']['monthly_usage']['limit']}")
        print(f"  Tools Used: {stats['stats']['tools_used']['value']}")
        print(f"  Time Saved: {stats['stats']['time_saved']['value']}")
        print(f"  Popular Tools: {[t['name'] for t in stats['popularTools']]}")
        print(f"  Recent Activity: {len(stats['recentTools'])} tools used")
        
else:
    print(f"Login failed: {response.status_code}")
    print(response.text)