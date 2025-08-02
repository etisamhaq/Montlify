#!/usr/bin/env python
"""
Initialize database with sample data
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth import get_user_model
from tools.models import Tool, Template

User = get_user_model()


def create_tools():
    """Create initial tools"""
    tools = [
        {
            'name': 'AI Paraphrasing Tool',
            'slug': 'paraphrase',
            'description': 'Rewrite any text instantly with multiple modes including formal, creative, and simple styles.',
            'category': 'writing',
            'icon': 'pencil-square',
            'is_premium': False,
        },
        {
            'name': 'Grammar & Style Checker',
            'slug': 'grammar-check',
            'description': 'Fix grammar errors and improve your writing style with AI-powered suggestions.',
            'category': 'writing',
            'icon': 'check-badge',
            'is_premium': False,
        },
        {
            'name': 'AI Essay Writer',
            'slug': 'essay-writer',
            'description': 'Generate well-structured essays on any topic with proper introduction, body, and conclusion.',
            'category': 'writing',
            'icon': 'document-text',
            'is_premium': True,
        },
        {
            'name': 'Text Summarizer',
            'slug': 'summarizer',
            'description': 'Condense long texts into concise summaries while preserving key information.',
            'category': 'education',
            'icon': 'document-text',
            'is_premium': False,
        },
        {
            'name': 'Plagiarism Checker',
            'slug': 'plagiarism-check',
            'description': 'Check your text for potential plagiarism and ensure originality.',
            'category': 'writing',
            'icon': 'magnifying-glass',
            'is_premium': True,
        },
        {
            'name': 'Writing Improver',
            'slug': 'writing-improver',
            'description': 'Enhance your writing with focus on clarity, engagement, or professional tone.',
            'category': 'writing',
            'icon': 'sparkles',
            'is_premium': False,
        },
        {
            'name': 'Content Outline Generator',
            'slug': 'outline-generator',
            'description': 'Create detailed outlines for essays, articles, reports, and presentations.',
            'category': 'writing',
            'icon': 'chart-bar',
            'is_premium': False,
        },
        {
            'name': 'Language Translator',
            'slug': 'translator',
            'description': 'Translate text between 20+ languages while preserving context and meaning.',
            'category': 'utility',
            'icon': 'language',
            'is_premium': False,
        },
        {
            'name': 'Title Generator',
            'slug': 'title-generator',
            'description': 'Generate catchy titles for your content with various styles.',
            'category': 'writing',
            'icon': 'sparkles',
            'is_premium': False,
        },
        {
            'name': 'Tone Analyzer',
            'slug': 'tone-analyzer',
            'description': 'Analyze the tone and emotion of your text with detailed insights.',
            'category': 'writing',
            'icon': 'chart-bar',
            'is_premium': True,
        },
        {
            'name': 'Citation Generator',
            'slug': 'citation-generator',
            'description': 'Generate accurate citations in APA, MLA, Chicago, and Harvard styles.',
            'category': 'education',
            'icon': 'academic-cap',
            'is_premium': False,
        },
        {
            'name': 'Flashcard Creator',
            'slug': 'flashcard-creator',
            'description': 'Convert your study material into interactive flashcards.',
            'category': 'education',
            'icon': 'academic-cap',
            'is_premium': False,
        },
        {
            'name': 'Quiz Generator',
            'slug': 'quiz-generator',
            'description': 'Create multiple-choice quizzes from any text content.',
            'category': 'education',
            'icon': 'academic-cap',
            'is_premium': True,
        },
    ]
    
    for tool_data in tools:
        Tool.objects.get_or_create(
            slug=tool_data['slug'],
            defaults=tool_data
        )
    
    print(f"Created {len(tools)} tools")


def create_templates():
    """Create initial templates"""
    templates = [
        {
            'name': 'Business Email Template',
            'slug': 'business-email',
            'description': 'Professional email template for business communication',
            'category': 'business',
            'content': '''Subject: {subject}

Dear {recipient_name},

I hope this email finds you well.

{main_content}

Best regards,
{sender_name}
{sender_title}
{company_name}''',
            'variables': ['subject', 'recipient_name', 'main_content', 'sender_name', 'sender_title', 'company_name'],
        },
        {
            'name': 'Essay Introduction',
            'slug': 'essay-introduction',
            'description': 'Standard introduction template for academic essays',
            'category': 'academic',
            'content': '''In recent years, {topic} has become increasingly important in {field}. This essay will examine {main_argument} by analyzing {point1}, {point2}, and {point3}. Through this analysis, it will be demonstrated that {thesis_statement}.''',
            'variables': ['topic', 'field', 'main_argument', 'point1', 'point2', 'point3', 'thesis_statement'],
        },
        {
            'name': 'Cover Letter',
            'slug': 'cover-letter',
            'description': 'Professional cover letter template for job applications',
            'category': 'business',
            'content': '''Dear Hiring Manager,

I am writing to express my strong interest in the {position} role at {company}. With my {years} years of experience in {field}, I am confident that I would be a valuable addition to your team.

{experience_paragraph}

{skills_paragraph}

I am excited about the opportunity to contribute to {company} and would welcome the chance to discuss how my skills and experience align with your needs.

Thank you for considering my application.

Sincerely,
{your_name}''',
            'variables': ['position', 'company', 'years', 'field', 'experience_paragraph', 'skills_paragraph', 'your_name'],
        },
    ]
    
    for template_data in templates:
        Template.objects.get_or_create(
            slug=template_data['slug'],
            defaults=template_data
        )
    
    print(f"Created {len(templates)} templates")


def create_superuser():
    """Create a superuser if it doesn't exist"""
    if not User.objects.filter(email='admin@aiwritingplatform.com').exists():
        User.objects.create_superuser(
            email='admin@aiwritingplatform.com',
            password='admin123',
            first_name='Admin',
            last_name='User'
        )
        print("Created superuser: admin@aiwritingplatform.com / admin123")


if __name__ == '__main__':
    print("Initializing database...")
    create_tools()
    create_templates()
    create_superuser()
    print("Database initialization complete!")