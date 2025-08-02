"""
Tests for AI tools functionality
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock
from tools.models import Tool, ToolUsage, Document
from tools.ai_service import AIService

User = get_user_model()


class ToolsTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='TestPass123!',
            first_name='Test',
            last_name='User'
        )
        
        # Create test tools
        self.paraphrase_tool = Tool.objects.create(
            name='AI Paraphrasing Tool',
            slug='paraphrase',
            description='Test paraphrasing tool',
            category='writing',
            is_premium=False,
            is_active=True
        )
        
        self.essay_tool = Tool.objects.create(
            name='AI Essay Writer',
            slug='essay-writer',
            description='Test essay writer',
            category='writing',
            is_premium=True,
            is_active=True
        )
        
        # Authenticate user
        self.client.force_authenticate(user=self.user)
    
    def test_list_tools(self):
        """Test listing all available tools"""
        response = self.client.get('/api/tools/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(response.data[0]['slug'], 'paraphrase')
    
    def test_list_tools_by_category(self):
        """Test filtering tools by category"""
        # Create tool in different category
        Tool.objects.create(
            name='Quiz Generator',
            slug='quiz-generator',
            category='education',
            is_active=True
        )
        
        response = self.client.get('/api/tools/?category=writing')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        for tool in response.data:
            self.assertEqual(tool['category'], 'writing')
    
    @patch('tools.views.AIService')
    def test_paraphrase_tool(self, mock_ai_service):
        """Test paraphrasing tool functionality"""
        # Mock AI service response
        mock_instance = MagicMock()
        mock_instance.paraphrase.return_value = "This is the paraphrased text"
        mock_ai_service.return_value = mock_instance
        
        data = {
            'text': 'This is the original text',
            'mode': 'standard'
        }
        
        response = self.client.post('/api/tools/paraphrase/', data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('result', response.data)
        self.assertIn('usage_id', response.data)
        self.assertIn('processing_time', response.data)
        
        # Verify usage was recorded
        usage = ToolUsage.objects.get(id=response.data['usage_id'])
        self.assertEqual(usage.user, self.user)
        self.assertEqual(usage.tool, self.paraphrase_tool)
        
        # Verify user usage count increased
        self.user.refresh_from_db()
        self.assertEqual(self.user.monthly_usage_count, 1)
    
    def test_premium_tool_free_user(self):
        """Test free user cannot access premium tools"""
        data = {
            'topic': 'Climate Change',
            'length': 500,
            'essay_type': 'argumentative'
        }
        
        response = self.client.post('/api/tools/essay-writer/', data)
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn('requires a Pro subscription', response.data['detail'])
    
    def test_premium_tool_pro_user(self):
        """Test pro user can access premium tools"""
        # Upgrade user to pro
        self.user.subscription_tier = 'pro'
        self.user.is_pro = True
        self.user.save()
        
        with patch('tools.views.AIService') as mock_ai_service:
            mock_instance = MagicMock()
            mock_instance.generate_essay.return_value = "Generated essay content"
            mock_ai_service.return_value = mock_instance
            
            data = {
                'topic': 'Climate Change',
                'length': 500,
                'essay_type': 'argumentative'
            }
            
            response = self.client.post('/api/tools/essay-writer/', data)
            
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertIn('result', response.data)
    
    def test_usage_limit_free_user(self):
        """Test free user usage limit enforcement"""
        # Set user near limit
        self.user.monthly_usage_count = 99
        self.user.save()
        
        with patch('tools.views.AIService') as mock_ai_service:
            mock_instance = MagicMock()
            mock_instance.paraphrase.return_value = "Paraphrased text"
            mock_ai_service.return_value = mock_instance
            
            # First request should succeed (usage = 100)
            response = self.client.post('/api/tools/paraphrase/', {
                'text': 'Test text',
                'mode': 'standard'
            })
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            
            # Second request should fail (would be 101)
            response = self.client.post('/api/tools/paraphrase/', {
                'text': 'Test text 2',
                'mode': 'standard'
            })
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
            self.assertIn('usage limit', response.data['detail'])


class DocumentTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='TestPass123!'
        )
        self.client.force_authenticate(user=self.user)
        
        # Create test document
        self.document = Document.objects.create(
            user=self.user,
            title='Test Document',
            content='This is test content',
            tool_used='paraphrase'
        )
    
    def test_list_user_documents(self):
        """Test user can list their documents"""
        response = self.client.get('/api/tools/documents/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['title'], 'Test Document')
    
    def test_create_document(self):
        """Test user can create a document"""
        data = {
            'title': 'New Document',
            'content': 'New content',
            'tool_used': 'essay-writer'
        }
        
        response = self.client.post('/api/tools/documents/', data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Document.objects.count(), 2)
    
    def test_update_document(self):
        """Test user can update their document"""
        data = {
            'title': 'Updated Title',
            'content': 'Updated content'
        }
        
        response = self.client.patch(f'/api/tools/documents/{self.document.id}/', data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.document.refresh_from_db()
        self.assertEqual(self.document.title, 'Updated Title')
    
    def test_delete_document(self):
        """Test user can delete their document"""
        response = self.client.delete(f'/api/tools/documents/{self.document.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Document.objects.count(), 0)
    
    def test_user_cannot_access_others_documents(self):
        """Test user cannot access other users' documents"""
        other_user = User.objects.create_user(
            email='other@example.com',
            password='OtherPass123!'
        )
        other_document = Document.objects.create(
            user=other_user,
            title='Other Document',
            content='Other content'
        )
        
        response = self.client.get(f'/api/tools/documents/{other_document.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class AIServiceTestCase(TestCase):
    def setUp(self):
        self.ai_service = AIService()
    
    @patch('tools.ai_service.Groq')
    def test_paraphrase(self, mock_groq):
        """Test AI paraphrasing functionality"""
        # Mock Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock(message=MagicMock(content="Paraphrased text"))]
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        ai_service = AIService()
        result = ai_service.paraphrase("Original text", mode="standard")
        
        self.assertEqual(result, "Paraphrased text")
        mock_client.chat.completions.create.assert_called_once()
    
    @patch('tools.ai_service.Groq')
    def test_grammar_check(self, mock_groq):
        """Test AI grammar checking functionality"""
        # Mock Groq client
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices = [MagicMock(message=MagicMock(content='''
        {
            "corrected_text": "This is the corrected text.",
            "errors": ["Missing period"],
            "suggestions": ["Add punctuation"]
        }
        '''))]
        mock_client.chat.completions.create.return_value = mock_completion
        mock_groq.return_value = mock_client
        
        ai_service = AIService()
        result = ai_service.check_grammar("This is the text")
        
        self.assertIsInstance(result, dict)
        self.assertIn('corrected_text', result)
        self.assertIn('errors', result)
        self.assertIn('suggestions', result)