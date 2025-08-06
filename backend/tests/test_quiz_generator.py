#!/usr/bin/env python
"""Test Quiz Generator functionality"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from tools.ai_service import AIService
from tools.models import Tool
from django.test import Client
import json

def test_quiz_generator():
    print("Testing Quiz Generator Tool")
    print("=" * 80)
    
    # Test AI Service directly
    print("\n1. Testing AI Service generate_quiz method:")
    print("-" * 80)
    
    ai_service = AIService()
    
    test_content = """
    Machine Learning Fundamentals

    Machine learning is a subset of artificial intelligence that focuses on the development of algorithms and statistical models that enable computer systems to improve their performance on a specific task through experience. Unlike traditional programming where explicit instructions are provided, machine learning systems learn patterns from data.

    There are three main types of machine learning:

    1. Supervised Learning: The algorithm learns from labeled training data. Examples include classification (predicting categories) and regression (predicting continuous values).

    2. Unsupervised Learning: The algorithm finds patterns in unlabeled data. Common techniques include clustering (grouping similar items) and dimensionality reduction.

    3. Reinforcement Learning: The algorithm learns through interaction with an environment, receiving rewards or penalties for its actions.

    Key concepts in machine learning include:
    - Training data: The dataset used to train the model
    - Features: The input variables used for prediction
    - Model: The mathematical representation learned from data
    - Overfitting: When a model performs well on training data but poorly on new data
    - Cross-validation: A technique to assess model performance
    """
    
    # Test quiz generation
    print("\nGenerating quiz questions...")
    try:
        questions = ai_service.generate_quiz(test_content, num_questions=3)
        print(f"Generated {len(questions)} questions:")
        for i, q in enumerate(questions, 1):
            print(f"\nQuestion {i}: {q['question']}")
            for j, option in enumerate(q['options']):
                print(f"  {chr(65+j)}. {option}")
            print(f"  Correct answer: {chr(65 + q['correct_answer'])}")
            print(f"  Explanation: {q['explanation']}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test API endpoint
    print("\n\n2. Testing API Endpoint:")
    print("-" * 80)
    
    client = Client()
    
    # Check if tool exists
    tool = Tool.objects.filter(slug='quiz-generator').first()
    if tool:
        print(f"Tool found: {tool.name} (implemented={tool.is_implemented})")
    else:
        print("ERROR: Quiz Generator tool not found in database!")
        return
    
    # Test quiz generation via API
    test_data = {
        'text': test_content,
        'num_questions': 3
    }
    
    response = client.post(
        '/api/tools/quiz-generator/',
        data=json.dumps(test_data),
        content_type='application/json'
    )
    
    print(f"\nAPI Response Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        quiz_questions = data.get('result', [])
        print(f"Generated {len(quiz_questions)} questions via API")
        
        # Test quiz evaluation
        if quiz_questions:
            print("\n\n3. Testing Quiz Evaluation:")
            print("-" * 80)
            
            # Simulate user answers (some correct, some wrong)
            user_answers = [0, 1, 2]  # Answer indices
            
            eval_data = {
                'questions': quiz_questions,
                'user_answers': user_answers
            }
            
            eval_response = client.post(
                '/api/tools/quiz-generator/evaluate/',
                data=json.dumps(eval_data),
                content_type='application/json'
            )
            
            print(f"Evaluation API Response Status: {eval_response.status_code}")
            
            if eval_response.status_code == 200:
                eval_result = eval_response.json().get('result', {})
                print(f"\nQuiz Results:")
                print(f"Score: {eval_result.get('score', 0):.1f}%")
                print(f"Correct answers: {eval_result.get('correct_answers', 0)}/{eval_result.get('total_questions', 0)}")
                print(f"Feedback: {eval_result.get('feedback', 'N/A')}")
                
                print("\nDetailed Results:")
                for result in eval_result.get('question_results', []):
                    print(f"  Question {result['question_index'] + 1}: {'✓' if result['is_correct'] else '✗'}")
            else:
                print(f"Evaluation Error: {eval_response.content}")
    else:
        print(f"Error: {response.content}")
    
    # Test with different content
    print("\n\n4. Testing with Different Content:")
    print("-" * 80)
    
    history_content = """
    The Renaissance Period
    
    The Renaissance was a period of cultural, artistic, political, and economic rebirth following the Middle Ages. 
    It began in Italy in the 14th century and lasted until the 17th century. This period marked the transition 
    from the medieval to the modern world.
    
    Key features included renewed interest in classical learning, humanism, artistic innovation, and scientific advancement.
    Major figures included Leonardo da Vinci, Michelangelo, and Galileo Galilei.
    """
    
    response = client.post(
        '/api/tools/quiz-generator/',
        data=json.dumps({'text': history_content, 'num_questions': 2}),
        content_type='application/json'
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"Successfully generated {len(data.get('result', []))} questions about Renaissance")
    else:
        print(f"Error: {response.status_code}")

if __name__ == '__main__':
    test_quiz_generator()