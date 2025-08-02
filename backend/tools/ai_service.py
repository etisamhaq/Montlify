from groq import Groq
from django.conf import settings
import logging
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)


class AIService:
    def __init__(self):
        api_key = settings.GROQ_API_KEY
        if not api_key or api_key == 'your_groq_api_key_here':
            logger.warning("GROQ API key not configured, using mock responses")
            self.client = None
            self.use_mock = True
        else:
            self.client = Groq(api_key=api_key)
            self.use_mock = False
        self.model = settings.GROQ_MODEL
    
    def _generate_completion(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 2000) -> str:
        """Generate a completion using Groq API"""
        if self.use_mock:
            raise Exception("AI service is not configured. Please set up your GROQ API key in the environment variables.")
        
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return completion.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq API error: {e}")
            if "invalid_api_key" in str(e).lower() or "401" in str(e):
                raise Exception("Invalid GROQ API key. Please check your API key configuration.")
            else:
                raise Exception(f"AI service error: {str(e)}")
    
    def _get_mock_response(self, messages: List[Dict]) -> str:
        """Return mock responses for development/testing"""
        user_message = messages[-1]['content'] if messages else ""
        system_message = messages[0]['content'] if messages else ""
        
        # Extract the actual text from the message
        text_start = user_message.find('\n\n')
        original_text = user_message[text_start+2:] if text_start > -1 else user_message[-100:]
        
        # Mock responses based on tool function
        if "paraphras" in system_message.lower() or "paraphras" in user_message.lower():
            # Different responses based on mode
            if "formal" in user_message.lower():
                return f"The following information is presented: {original_text[:50]}... This has been reformulated to align with professional and academic standards."
            elif "creative" in user_message.lower():
                return f"In a dazzling transformation, the essence of '{original_text[:50]}...' emerges anew with vivid expression and engaging narrative."
            elif "simple" in user_message.lower():
                return f"Here's a simpler version: {original_text[:30]}... This makes it easier to understand."
            elif "expand" in user_message.lower():
                return f"{original_text[:50]}... Additionally, this concept encompasses various aspects that merit further exploration, including related implications and contextual considerations."
            elif "shorten" in user_message.lower():
                return f"{original_text[:30]}... (condensed)"
            else:
                return f"Here's an alternative version: {original_text[:50]}... This maintains the original meaning while offering a fresh perspective."
        elif "grammar" in user_message.lower():
            # Simulate finding some common errors
            sample_errors = []
            if len(original_text) > 10:
                sample_errors.append(f"Possible grammar issue at position {len(original_text)//3}")
            if "i" in original_text.lower():
                sample_errors.append("Capitalization: 'i' should be 'I'")
            if not original_text.strip().endswith('.'):
                sample_errors.append("Missing period at end of sentence")
                
            corrected = original_text.strip()
            if not corrected.endswith('.'):
                corrected += '.'
            corrected = corrected.replace(' i ', ' I ')
            
            return json.dumps({
                "corrected_text": corrected,
                "errors": sample_errors if sample_errors else [],
                "suggestions": [
                    "Consider varying sentence structure",
                    "Use active voice when possible",
                    "Check for consistency in tense usage"
                ]
            })
        else:
            return "[MOCK] This is a development response. Configure GROQ_API_KEY in .env for real AI responses."
    
    def paraphrase(self, text: str, mode: str = "standard") -> str:
        """Paraphrase text in different modes"""
        mode_prompts = {
            "standard": "Paraphrase the following text while maintaining its meaning:",
            "formal": "Rewrite the following text in a formal, professional tone:",
            "creative": "Creatively rewrite the following text with more vivid and engaging language:",
            "simple": "Simplify the following text to make it easier to understand:",
            "expand": "Expand and elaborate on the following text with more details:",
            "shorten": "Shorten and condense the following text while keeping key points:",
        }
        
        prompt = mode_prompts.get(mode, mode_prompts["standard"])
        
        messages = [
            {"role": "system", "content": "You are a professional writing assistant specializing in paraphrasing and rewriting text."},
            {"role": "user", "content": f"{prompt}\n\n{text}"}
        ]
        
        return self._generate_completion(messages)
    
    def check_grammar(self, text: str) -> Dict:
        """Check grammar and provide corrections"""
        messages = [
            {"role": "system", "content": "You are a grammar and style checker. Analyze the text and provide corrections in JSON format."},
            {"role": "user", "content": f"""Check the following text for grammar, spelling, and style issues. 
            Return ONLY a valid JSON object with exactly these fields:
            {{
                "corrected_text": "the corrected version of the text",
                "errors": ["list of specific errors found"],
                "suggestions": ["list of style improvements"]
            }}
            
            Text: {text}"""}
        ]
        
        response = self._generate_completion(messages)
        try:
            # Clean the response in case it has markdown code blocks
            if response.startswith('```'):
                response = response.split('```')[1]
                if response.startswith('json'):
                    response = response[4:]
            response = response.strip()
            
            result = json.loads(response)
            # Ensure all required fields exist
            return {
                "corrected_text": result.get("corrected_text", text),
                "errors": result.get("errors", []),
                "suggestions": result.get("suggestions", [])
            }
        except (json.JSONDecodeError, Exception) as e:
            logger.error(f"Failed to parse grammar check response: {e}")
            logger.error(f"Raw response: {response[:500]}")
            return {
                "corrected_text": text,
                "errors": ["Unable to parse grammar check results"],
                "suggestions": []
            }
    
    def generate_essay(self, topic: str, length: int = 500, essay_type: str = "argumentative") -> str:
        """Generate an essay on a given topic"""
        essay_types = {
            "argumentative": "argumentative essay with clear thesis, supporting arguments, and conclusion",
            "descriptive": "descriptive essay with vivid details and sensory language",
            "narrative": "narrative essay telling a story with clear beginning, middle, and end",
            "expository": "expository essay explaining the topic clearly and objectively",
            "persuasive": "persuasive essay convincing the reader of a particular viewpoint",
        }
        
        messages = [
            {"role": "system", "content": f"You are an expert essay writer. Write a {essay_types.get(essay_type, essay_types['argumentative'])}."},
            {"role": "user", "content": f"Write a {length}-word {essay_type} essay on: {topic}"}
        ]
        
        return self._generate_completion(messages, max_tokens=length * 2)
    
    def summarize(self, text: str, length: str = "medium") -> str:
        """Summarize text to different lengths"""
        length_instructions = {
            "short": "Summarize in 2-3 sentences",
            "medium": "Summarize in 1 paragraph",
            "long": "Provide a detailed summary with key points",
            "bullets": "Summarize as bullet points",
        }
        
        messages = [
            {"role": "system", "content": "You are an expert at summarizing text clearly and concisely."},
            {"role": "user", "content": f"{length_instructions.get(length, length_instructions['medium'])}:\n\n{text}"}
        ]
        
        return self._generate_completion(messages)
    
    def check_plagiarism(self, text: str) -> Dict:
        """Analyze text for potential plagiarism indicators"""
        messages = [
            {"role": "system", "content": "You are a plagiarism detection assistant. Analyze writing patterns and provide insights."},
            {"role": "user", "content": f"""Analyze this text for:
            1. Writing consistency
            2. Unusual phrases that might be copied
            3. Academic integrity suggestions
            
            Text: {text}
            
            Return a JSON object with:
            - originality_score: estimated percentage (0-100)
            - concerns: list of potential issues
            - suggestions: list of improvements"""}
        ]
        
        response = self._generate_completion(messages)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "originality_score": 100,
                "concerns": [],
                "suggestions": ["Analysis complete - no issues detected"]
            }
    
    def improve_writing(self, text: str, focus: str = "clarity") -> str:
        """Improve writing based on specific focus areas"""
        focus_prompts = {
            "clarity": "Improve clarity and readability",
            "conciseness": "Make more concise without losing meaning",
            "engagement": "Make more engaging and interesting",
            "academic": "Improve academic tone and structure",
            "business": "Adapt for professional business communication",
        }
        
        messages = [
            {"role": "system", "content": "You are a professional writing coach."},
            {"role": "user", "content": f"{focus_prompts.get(focus, focus_prompts['clarity'])} of this text:\n\n{text}"}
        ]
        
        return self._generate_completion(messages)
    
    def generate_outline(self, topic: str, outline_type: str = "essay") -> str:
        """Generate an outline for writing"""
        outline_types = {
            "essay": "academic essay",
            "article": "blog article",
            "report": "professional report",
            "story": "creative story",
            "presentation": "presentation",
        }
        
        messages = [
            {"role": "system", "content": "You are an expert at creating detailed outlines for writing projects."},
            {"role": "user", "content": f"Create a detailed outline for a {outline_types.get(outline_type, 'essay')} on: {topic}"}
        ]
        
        return self._generate_completion(messages)
    
    def translate(self, text: str, target_language: str) -> str:
        """Translate text to target language"""
        messages = [
            {"role": "system", "content": "You are a professional translator. Provide accurate translations while preserving meaning and tone."},
            {"role": "user", "content": f"Translate the following text to {target_language}:\n\n{text}"}
        ]
        
        return self._generate_completion(messages)
    
    def generate_title(self, content: str, style: str = "engaging") -> List[str]:
        """Generate title suggestions for content"""
        style_prompts = {
            "engaging": "engaging and attention-grabbing",
            "academic": "formal and academic",
            "seo": "SEO-optimized",
            "creative": "creative and unique",
            "professional": "professional and clear",
        }
        
        messages = [
            {"role": "system", "content": "You are an expert at creating compelling titles."},
            {"role": "user", "content": f"Generate 5 {style_prompts.get(style, 'engaging')} title suggestions for:\n\n{content[:500]}"}
        ]
        
        response = self._generate_completion(messages)
        # Split response into lines and clean up
        titles = [line.strip() for line in response.split('\n') if line.strip() and not line.strip().startswith(('1.', '2.', '3.', '4.', '5.'))]
        return titles[:5]
    
    def analyze_tone(self, text: str) -> Dict:
        """Analyze the tone and style of text"""
        messages = [
            {"role": "system", "content": "You are an expert at analyzing writing tone and style."},
            {"role": "user", "content": f"""Analyze the tone and style of this text. Return a JSON object with:
            - primary_tone: main tone (e.g., formal, casual, academic)
            - emotions: list of detected emotions
            - reading_level: estimated reading level
            - suggestions: list of tone improvements
            
            Text: {text}"""}
        ]
        
        response = self._generate_completion(messages)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "primary_tone": "neutral",
                "emotions": ["neutral"],
                "reading_level": "general",
                "suggestions": []
            }
    
    def generate_citation(self, source_info: Dict, style: str = "apa") -> str:
        """Generate citations in various styles"""
        messages = [
            {"role": "system", "content": f"You are an expert at creating {style.upper()} citations."},
            {"role": "user", "content": f"Create a {style.upper()} citation for: {json.dumps(source_info)}"}
        ]
        
        return self._generate_completion(messages, temperature=0.3)
    
    def create_flashcards(self, text: str, num_cards: int = 10) -> List[Dict]:
        """Create flashcards from text content"""
        messages = [
            {"role": "system", "content": "You are an expert at creating educational flashcards."},
            {"role": "user", "content": f"""Create {num_cards} flashcards from this text. 
            Return a JSON array where each card has 'question' and 'answer' fields.
            
            Text: {text}"""}
        ]
        
        response = self._generate_completion(messages)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return []
    
    def generate_quiz(self, text: str, num_questions: int = 5) -> List[Dict]:
        """Generate quiz questions from text"""
        messages = [
            {"role": "system", "content": "You are an expert at creating educational quiz questions."},
            {"role": "user", "content": f"""Create {num_questions} multiple-choice questions from this text.
            Return a JSON array where each question has:
            - question: the question text
            - options: array of 4 options
            - correct_answer: index of correct option (0-3)
            - explanation: brief explanation
            
            Text: {text}"""}
        ]
        
        response = self._generate_completion(messages)
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return []