#!/usr/bin/env python
"""
Test the Content Calendar tool
"""
import os
import sys
import django
import json

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.ai_service import AIService

def test_content_calendar():
    """Test the content calendar generation"""
    ai_service = AIService()
    
    # Test business descriptions
    test_cases = [
        "Organic coffee shop focusing on sustainability and community",
        "Digital marketing agency specializing in B2B SaaS companies",
        "Fitness coaching service for busy professionals",
    ]
    
    for business_desc in test_cases:
        print(f"\n{'='*60}")
        print(f"Testing: {business_desc}")
        print('='*60)
        
        try:
            result = ai_service.generate_content_calendar(business_desc)
            
            if 'error' in result:
                print(f"Error: {result['error']}")
                continue
            
            # Display business overview
            print(f"\nBusiness Name: {result.get('business_name', 'N/A')}")
            print(f"Business Type: {result.get('business_type', 'N/A')}")
            print(f"Target Audience: {result.get('target_audience', 'N/A')}")
            print(f"Content Themes: {', '.join(result.get('content_themes', []))}")
            
            # Display first 3 days as sample
            calendar = result.get('calendar', [])
            print(f"\nShowing first 3 days of {len(calendar)} total days:")
            
            for day in calendar[:3]:
                print(f"\n--- Day {day['day']} ---")
                print(f"Hook: {day['hook']}")
                print(f"Caption: {day['caption'][:100]}...")
                print(f"Hashtags: {' '.join(day['hashtags'][:5])}")
                print(f"Design: {day['design_prompt']}")
                print("Posting Times:")
                for platform, time in day['posting_times'].items():
                    print(f"  {platform}: {time}")
                    
        except Exception as e:
            print(f"Test failed: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    print("Testing Content Calendar Tool")
    test_content_calendar()