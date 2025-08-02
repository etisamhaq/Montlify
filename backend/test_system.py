#!/usr/bin/env python
"""
Comprehensive test script to verify system is production-ready
Run with: docker compose -f docker-compose.dev.yml exec backend python test_system.py
"""

import os
import sys
import django
import json
import requests
from datetime import datetime

# Setup Django
sys.path.insert(0, '/app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.test import Client
from tools.models import Tool
from payments.models import Subscription
from tools.ai_service import AIService

User = get_user_model()

class SystemTester:
    def __init__(self):
        self.client = Client()
        self.api_url = "http://localhost:8000/api"
        self.test_results = {
            'passed': 0,
            'failed': 0,
            'warnings': 0,
            'details': []
        }
    
    def print_header(self, title):
        print("\n" + "=" * 60)
        print(f" {title}")
        print("=" * 60)
    
    def print_test(self, name, status, message=""):
        icon = "✓" if status == "pass" else "✗" if status == "fail" else "⚠"
        print(f"{icon} {name}: {message}")
        
        if status == "pass":
            self.test_results['passed'] += 1
        elif status == "fail":
            self.test_results['failed'] += 1
        else:
            self.test_results['warnings'] += 1
        
        self.test_results['details'].append({
            'test': name,
            'status': status,
            'message': message
        })
    
    def test_database_connection(self):
        """Test database connectivity"""
        self.print_header("1. Database Connection")
        
        try:
            from django.db import connection
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                self.print_test("Database connection", "pass", "Connected to PostgreSQL")
        except Exception as e:
            self.print_test("Database connection", "fail", str(e))
    
    def test_redis_connection(self):
        """Test Redis connectivity"""
        self.print_header("2. Redis Connection")
        
        try:
            from django.core.cache import cache
            cache.set('test_key', 'test_value', 60)
            value = cache.get('test_key')
            if value == 'test_value':
                self.print_test("Redis connection", "pass", "Connected to Redis")
            else:
                self.print_test("Redis connection", "fail", "Could not retrieve test value")
        except Exception as e:
            self.print_test("Redis connection", "fail", str(e))
    
    def test_user_registration(self):
        """Test user registration flow"""
        self.print_header("3. User Registration")
        
        test_email = f"test_{datetime.now().timestamp()}@example.com"
        
        try:
            response = requests.post(f'{self.api_url}/auth/register/', json={
                'email': test_email,
                'password': 'TestPassword123!',
                'password_confirm': 'TestPassword123!'
            })
            
            if response.status_code == 201:
                self.print_test("User registration", "pass", f"User created: {test_email}")
                return response.json().get('email')
            else:
                self.print_test("User registration", "fail", f"Status: {response.status_code}, Response: {response.text}")
                return None
        except Exception as e:
            self.print_test("User registration", "fail", str(e))
            return None
    
    def test_user_login(self, email=None):
        """Test user login"""
        self.print_header("4. User Login")
        
        if not email:
            email = "test@example.com"
        
        try:
            response = requests.post(f'{self.api_url}/auth/login/', json={
                'email': email,
                'password': 'TestPassword123!'
            })
            
            if response.status_code == 200:
                data = response.json()
                if 'access' in data:
                    self.print_test("User login", "pass", "JWT tokens received")
                    return data['access']
                else:
                    self.print_test("User login", "fail", "No access token in response")
            else:
                self.print_test("User login", "fail", f"Status: {response.status_code}, Response: {response.text}")
        except Exception as e:
            self.print_test("User login", "fail", str(e))
        
        return None
    
    def test_tools_api(self):
        """Test tools API endpoints"""
        self.print_header("5. Tools API")
        
        try:
            # Test tools list
            response = requests.get(f'{self.api_url}/tools/')
            if response.status_code == 200:
                data = response.json()
                
                # Handle paginated response
                if 'results' in data:
                    tools = data['results']
                    self.print_test("Tools list API", "pass", f"Found {data.get('count', len(tools))} tools")
                else:
                    tools = data if isinstance(data, list) else []
                    self.print_test("Tools list API", "pass", f"Found {len(tools)} tools")
                
                # Check for specific tools
                if isinstance(tools, list) and len(tools) > 0:
                    tool_slugs = [tool['slug'] for tool in tools if isinstance(tool, dict)]
                else:
                    tool_slugs = []
                    self.print_test("Tools format", "warning", f"Tools type: {type(tools)}, length: {len(tools) if hasattr(tools, '__len__') else 'N/A'}")
                expected_tools = [
                    'paraphrase', 'grammar-check', 'essay-writer', 
                    'summarizer', 'research-assistant'
                ]
                
                for expected in expected_tools:
                    if expected in tool_slugs:
                        self.print_test(f"Tool '{expected}'", "pass", "Available")
                    else:
                        self.print_test(f"Tool '{expected}'", "fail", "Not found")
            else:
                self.print_test("Tools list API", "fail", f"Status: {response.status_code}")
        except Exception as e:
            self.print_test("Tools list API", "fail", str(e))
    
    def test_ai_service(self):
        """Test AI service functionality"""
        self.print_header("6. AI Service")
        
        try:
            service = AIService()
            
            # Check API key
            if service.use_mock:
                self.print_test("AI Service", "warning", "Using MOCK responses (no API key)")
            else:
                self.print_test("AI Service", "pass", f"Initialized with model: {service.model}")
            
            # Test grammar check
            result = service.check_grammar("This are a test.")
            if '[MOCK]' not in str(result):
                self.print_test("Grammar check", "pass", "Real API response received")
            else:
                self.print_test("Grammar check", "warning", "Mock response returned")
                
        except Exception as e:
            self.print_test("AI Service", "fail", str(e))
    
    def test_payment_integration(self):
        """Test payment integration"""
        self.print_header("7. Payment Integration")
        
        try:
            from django.conf import settings
            from payments.polar_service import PolarService
            service = PolarService()
            
            # Check if Polar is configured
            if hasattr(service, 'client') and service.client:
                self.print_test("Polar SDK", "pass", "Initialized")
                
                # Check if API key is configured
                if hasattr(settings, 'POLAR_ACCESS_TOKEN') and settings.POLAR_ACCESS_TOKEN:
                    self.print_test("Polar API key", "pass", "Configured")
                    
                    # Test products list
                    try:
                        products = service.list_products()
                        if products:
                            self.print_test("Polar products", "pass", f"Found {len(products)} products")
                        else:
                            self.print_test("Polar products", "warning", "No products found")
                    except Exception as e:
                        self.print_test("Polar products", "warning", f"Could not list products: {str(e)}")
                else:
                    self.print_test("Polar API key", "warning", "Not configured - payments disabled")
            else:
                self.print_test("Polar SDK", "warning", "Not initialized")
                
        except Exception as e:
            self.print_test("Payment integration", "fail", str(e))
    
    def test_research_assistant(self):
        """Test Research Assistant setup"""
        self.print_header("8. Research Assistant")
        
        try:
            # Check if research models are accessible
            from research.models import ResearchProject
            self.print_test("Research models", "pass", "Imported successfully")
            
            # Check if research tool exists
            tool = Tool.objects.filter(slug='research-assistant').first()
            if tool:
                self.print_test("Research tool", "pass", f"Found: {tool.name}")
            else:
                self.print_test("Research tool", "fail", "Not found in database")
                
        except ImportError as e:
            self.print_test("Research Assistant", "warning", f"Import error: {e}")
        except Exception as e:
            self.print_test("Research Assistant", "fail", str(e))
    
    def test_celery_setup(self):
        """Test Celery worker setup"""
        self.print_header("9. Celery Worker")
        
        try:
            from celery import current_app
            
            # Check if Celery is configured
            if current_app:
                self.print_test("Celery app", "pass", "Configured")
                
                # Try to inspect active workers
                inspector = current_app.control.inspect()
                stats = inspector.stats()
                
                if stats:
                    self.print_test("Celery workers", "pass", f"Active workers: {len(stats)}")
                else:
                    self.print_test("Celery workers", "warning", "No active workers found")
            else:
                self.print_test("Celery app", "fail", "Not configured")
                
        except Exception as e:
            self.print_test("Celery setup", "fail", str(e))
    
    def test_static_files(self):
        """Test static files serving"""
        self.print_header("10. Static Files")
        
        try:
            from django.conf import settings
            
            self.print_test("STATIC_URL", "pass", settings.STATIC_URL)
            self.print_test("STATIC_ROOT", "pass", settings.STATIC_ROOT)
            
            if os.path.exists(settings.STATIC_ROOT):
                self.print_test("Static directory", "pass", "Exists")
            else:
                self.print_test("Static directory", "warning", "Not found - run collectstatic")
                
        except Exception as e:
            self.print_test("Static files", "fail", str(e))
    
    def print_summary(self):
        """Print test summary"""
        self.print_header("Test Summary")
        
        total = self.test_results['passed'] + self.test_results['failed'] + self.test_results['warnings']
        
        print(f"\nTotal tests: {total}")
        print(f"✓ Passed: {self.test_results['passed']}")
        print(f"✗ Failed: {self.test_results['failed']}")
        print(f"⚠ Warnings: {self.test_results['warnings']}")
        
        if self.test_results['failed'] == 0:
            print("\n🎉 All critical tests passed! System is ready for production.")
        else:
            print(f"\n❌ {self.test_results['failed']} tests failed. Please fix these issues.")
        
        if self.test_results['warnings'] > 0:
            print(f"\n⚠️  {self.test_results['warnings']} warnings detected. Consider addressing these.")
    
    def run_all_tests(self):
        """Run all system tests"""
        print("\n" + "=" * 60)
        print(" AI Writing Platform - System Test Suite")
        print(" Running comprehensive tests...")
        print("=" * 60)
        
        self.test_database_connection()
        self.test_redis_connection()
        
        # Test user flow
        email = self.test_user_registration()
        self.test_user_login(email)
        
        self.test_tools_api()
        self.test_ai_service()
        self.test_payment_integration()
        self.test_research_assistant()
        self.test_celery_setup()
        self.test_static_files()
        
        self.print_summary()


if __name__ == "__main__":
    tester = SystemTester()
    tester.run_all_tests()