from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q
from django.conf import settings
import time
import logging

from .models import Tool, ToolUsage, Document, Template, SavedResult, VideoChat, YouTubeTranscript
from .serializers import (
    ToolSerializer, ToolUsageSerializer, DocumentSerializer,
    TemplateSerializer, SavedResultSerializer,
    ParaphraseSerializer, GrammarCheckSerializer, EssayGeneratorSerializer,
    SummarizerSerializer, PlagiarismCheckSerializer, WritingImproverSerializer,
    OutlineGeneratorSerializer, TranslationSerializer, TitleGeneratorSerializer,
    ToneAnalyzerSerializer, CitationGeneratorSerializer, FlashcardGeneratorSerializer,
    QuizGeneratorSerializer, MetaDescriptionSerializer,
    VideoUploadSerializer, VideoChatSerializer, VideoChatSessionSerializer,
    YouTubeTranscriptSerializer, YouTubeTranscriptSessionSerializer, YouTubeChatSerializer
)
from research.serializers import StartResearchSerializer
from research.models import ResearchProject
from research.tasks import conduct_research_task
from .ai_service import AIService
from .youtube_service import YouTubeService
from .permissions import HasUsageQuota

logger = logging.getLogger(__name__)


class ToolListView(generics.ListAPIView):
    """List all available tools"""
    serializer_class = ToolSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        queryset = Tool.objects.filter(is_active=True)
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        return queryset


class ToolDetailView(generics.RetrieveAPIView):
    """Get details of a specific tool"""
    serializer_class = ToolSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'
    
    def get_queryset(self):
        return Tool.objects.filter(is_active=True)


class BaseToolView(APIView):
    """Base view for AI tool endpoints"""
    permission_classes = [permissions.AllowAny]  # Temporarily allow anonymous for testing
    tool_slug = None
    
    def get_tool(self):
        return get_object_or_404(Tool, slug=self.tool_slug, is_active=True)
    
    def handle_ai_error(self, error, tool_name):
        """Standardized error handling for AI service errors"""
        error_message = str(error)
        logger.error(f"{tool_name} error: {error}")
        
        # Provide specific error messages for common issues
        if "GROQ API key is not configured" in error_message:
            return Response(
                {'error': 'The AI service is not configured. Please contact support or configure your GROQ API key.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        elif "Invalid GROQ API key" in error_message:
            return Response(
                {'error': 'Invalid API key. Please check your GROQ API key configuration.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        elif "rate limit" in error_message.lower():
            return Response(
                {'error': 'API rate limit exceeded. Please try again in a few moments.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        elif "API key" in error_message or "not configured" in error_message:
            return Response(
                {'error': error_message},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        return Response(
            {'error': f'Failed to process {tool_name}. Please try again later.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    def check_permissions(self, request):
        super().check_permissions(request)
        tool = self.get_tool()
        
        # Check if tool is premium and user has access
        # Temporarily disabled - all tools are free for now
        # if tool.is_premium and (not request.user.is_authenticated or not request.user.is_pro):
        #     self.permission_denied(
        #         request,
        #         message="This tool requires a Pro subscription"
        #     )
    
    def create_usage_record(self, user, tool, input_data, output_data, processing_time, error_message=""):
        """Create a usage record and update user quota"""
        if not user.is_authenticated:
            # For anonymous users, skip usage tracking
            return None
            
        usage = ToolUsage.objects.create(
            user=user,
            tool=tool,
            input_data=input_data,
            output_data=output_data if not error_message else None,
            processing_time=processing_time,
            error_message=error_message,
            tokens_used=len(str(input_data)) + len(str(output_data or ""))  # Simple estimation
        )
        
        # Update user usage
        user.increment_usage()
        tool.increment_usage()
        
        return usage


class ParaphraseView(BaseToolView):
    """Paraphrase text with different modes"""
    tool_slug = 'paraphrase'
    
    def post(self, request):
        serializer = ParaphraseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.paraphrase(
                text=serializer.validated_data['text'],
                mode=serializer.validated_data['mode']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'paraphrased_text': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data=None,
                processing_time=processing_time,
                error_message=str(e)
            )
            return self.handle_ai_error(e, "paraphrase")


class GrammarCheckView(BaseToolView):
    """Check grammar and provide corrections"""
    tool_slug = 'grammar-check'
    
    def post(self, request):
        serializer = GrammarCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.check_grammar(
                text=serializer.validated_data['text']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data=result,
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            return self.handle_ai_error(e, "grammar check")


class EssayGeneratorView(BaseToolView):
    """Generate essays on given topics"""
    tool_slug = 'essay-writer'
    
    def post(self, request):
        serializer = EssayGeneratorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.generate_essay(
                topic=serializer.validated_data['topic'],
                length=serializer.validated_data['length'],
                essay_type=serializer.validated_data['essay_type']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'essay': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Essay generation error: {e}")
            return Response(
                {'error': 'Failed to generate essay'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SummarizerView(BaseToolView):
    """Summarize text content"""
    tool_slug = 'summarizer'
    
    def post(self, request):
        serializer = SummarizerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.summarize(
                text=serializer.validated_data['text'],
                length=serializer.validated_data['length']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'summary': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Summarization error: {e}")
            return Response(
                {'error': 'Failed to summarize text'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DocumentViewSet(ModelViewSet):
    """CRUD operations for user documents"""
    serializer_class = DocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Document.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def create_version(self, request, pk=None):
        """Create a new version of a document"""
        document = self.get_object()
        new_version = document.create_version()
        serializer = self.get_serializer(new_version)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def public(self, request):
        """Get public documents"""
        queryset = Document.objects.filter(is_public=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class TemplateViewSet(ModelViewSet):
    """CRUD operations for templates"""
    serializer_class = TemplateSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        queryset = Template.objects.all()
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        return queryset
    
    def perform_create(self, serializer):
        if self.request.user.is_authenticated:
            serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def use(self, request, pk=None):
        """Use a template"""
        template = self.get_object()
        template.increment_usage()
        return Response({'message': 'Template usage recorded'})


class SavedResultViewSet(ModelViewSet):
    """CRUD operations for saved results"""
    serializer_class = SavedResultSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = SavedResult.objects.filter(user=self.request.user)
        is_favorite = self.request.query_params.get('is_favorite')
        if is_favorite:
            queryset = queryset.filter(is_favorite=True)
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ToolUsageHistoryView(generics.ListAPIView):
    """Get user's tool usage history"""
    serializer_class = ToolUsageSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = ToolUsage.objects.filter(user=self.request.user)
        tool_id = self.request.query_params.get('tool_id')
        if tool_id:
            queryset = queryset.filter(tool_id=tool_id)
        return queryset


# Additional tool views
class PlagiarismCheckView(BaseToolView):
    tool_slug = 'plagiarism-check'
    
    def post(self, request):
        serializer = PlagiarismCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.check_plagiarism(
                text=serializer.validated_data['text']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data=result,
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Plagiarism check error: {e}")
            return Response(
                {'error': 'Failed to check plagiarism'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class WritingImproverView(BaseToolView):
    tool_slug = 'writing-improver'
    
    def post(self, request):
        serializer = WritingImproverSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.improve_writing(
                text=serializer.validated_data['text'],
                focus=serializer.validated_data['focus']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'improved_text': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Writing improvement error: {e}")
            return Response(
                {'error': 'Failed to improve writing'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class OutlineGeneratorView(BaseToolView):
    tool_slug = 'outline-generator'
    
    def post(self, request):
        serializer = OutlineGeneratorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.generate_outline(
                topic=serializer.validated_data['topic'],
                outline_type=serializer.validated_data['outline_type']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'outline': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Outline generation error: {e}")
            return Response(
                {'error': 'Failed to generate outline'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TranslationView(BaseToolView):
    tool_slug = 'translator'
    
    def post(self, request):
        serializer = TranslationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.translate(
                text=serializer.validated_data['text'],
                target_language=serializer.validated_data['target_language']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'translated_text': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Translation error: {e}")
            return Response(
                {'error': 'Failed to translate text'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TitleGeneratorView(BaseToolView):
    tool_slug = 'title-generator'
    
    def post(self, request):
        serializer = TitleGeneratorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.generate_title(
                content=serializer.validated_data['content'],
                style=serializer.validated_data['style']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'titles': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Title generation error: {e}")
            return Response(
                {'error': 'Failed to generate titles'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ToneAnalyzerView(BaseToolView):
    tool_slug = 'tone-analyzer'
    
    def post(self, request):
        serializer = ToneAnalyzerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.analyze_tone(
                text=serializer.validated_data['text']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data=result,
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Tone analysis error: {e}")
            return Response(
                {'error': 'Failed to analyze tone'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CitationGeneratorView(BaseToolView):
    tool_slug = 'citation-generator'
    
    def post(self, request):
        serializer = CitationGeneratorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.generate_citation(
                source_info=serializer.validated_data['source_info'],
                style=serializer.validated_data['style']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'citation': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Citation generation error: {e}")
            return Response(
                {'error': 'Failed to generate citation'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class FlashcardGeneratorView(BaseToolView):
    tool_slug = 'flashcard-creator'
    
    def post(self, request):
        serializer = FlashcardGeneratorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.create_flashcards(
                text=serializer.validated_data['text'],
                num_cards=serializer.validated_data.get('num_cards', 10)
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'flashcards': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Flashcard generation error: {e}")
            return Response(
                {'error': 'Failed to generate flashcards'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class QuizGeneratorView(BaseToolView):
    tool_slug = 'quiz-generator'
    
    def post(self, request):
        serializer = QuizGeneratorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.generate_quiz(
                text=serializer.validated_data['text'],
                num_questions=serializer.validated_data.get('num_questions', 5)
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data={'quiz': result},
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Quiz generation error: {e}")
            return Response(
                {'error': 'Failed to generate quiz'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class QuizEvaluationView(BaseToolView):
    """Evaluate quiz answers"""
    tool_slug = 'quiz-generator'
    
    def post(self, request):
        # Validate input
        questions = request.data.get('questions', [])
        user_answers = request.data.get('user_answers', [])
        
        if not questions or not isinstance(questions, list):
            return Response(
                {'error': 'Invalid questions format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not isinstance(user_answers, list):
            return Response(
                {'error': 'Invalid answers format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.evaluate_quiz(questions, user_answers)
            processing_time = time.time() - start_time
            
            # Record usage
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data={'num_questions': len(questions), 'num_answers': len(user_answers)},
                output_data=result,
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Quiz evaluation error: {e}")
            return Response(
                {'error': 'Failed to evaluate quiz'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ResearchAssistantView(BaseToolView):
    """Smart Research Assistant tool"""
    tool_slug = 'research-assistant'
    
    def post(self, request):
        serializer = StartResearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        
        # Create research project
        project = ResearchProject.objects.create(
            user=request.user,
            title=f"Research: {serializer.validated_data['topic'][:50]}",
            topic=serializer.validated_data['topic'],
            depth_level=serializer.validated_data['depth_level'],
            max_sources=serializer.validated_data.get('max_sources', 10),
            include_academic=serializer.validated_data.get('include_academic', True),
            include_news=serializer.validated_data.get('include_news', True),
            include_web=serializer.validated_data.get('include_web', True),
        )
        
        # Start research asynchronously
        conduct_research_task.delay(project.id)
        
        # Track usage
        usage = self.create_usage_record(
            user=request.user,
            tool=tool,
            input_data=serializer.validated_data,
            output_data={'project_id': str(project.id)},
            processing_time=0  # Async processing
        )
        
        return Response({
            'project_id': str(project.id),
            'status': 'processing',
            'message': 'Your research has started. Check back in a few minutes for results.',
            'usage_id': usage.id if usage else None,
        }, status=status.HTTP_202_ACCEPTED)


class MetaDescriptionGeneratorView(BaseToolView):
    """Generate SEO-optimized meta descriptions"""
    tool_slug = 'meta-description-generator'
    
    def post(self, request):
        serializer = MetaDescriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        start_time = time.time()
        try:
            result = ai_service.generate_meta_description(
                content=serializer.validated_data['content'],
                keywords=serializer.validated_data.get('keywords'),
                tone=serializer.validated_data['tone'],
                target_length=serializer.validated_data['target_length']
            )
            processing_time = time.time() - start_time
            
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data=serializer.validated_data,
                output_data=result,
                processing_time=processing_time
            )
            
            return Response({
                'result': result,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Meta description generation error: {e}")
            return Response(
                {'error': 'Failed to generate meta descriptions'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class VideoChatUploadView(BaseToolView):
    """Upload and transcribe video for chat"""
    tool_slug = 'video-chat'
    
    def post(self, request):
        import os
        import tempfile
        from django.core.files.storage import default_storage
        
        serializer = VideoUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        
        video_file = serializer.validated_data['video']
        whisper_model = serializer.validated_data.get('whisper_model', 'whisper-large-v3-turbo')
        
        # Validate file extension
        file_ext = os.path.splitext(video_file.name)[1].lower()
        if file_ext not in settings.ALLOWED_VIDEO_EXTENSIONS:
            return Response(
                {'error': f'Invalid file format. Allowed formats: {", ".join(settings.ALLOWED_VIDEO_EXTENSIONS)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate file size
        if video_file.size > settings.MAX_VIDEO_SIZE:
            return Response(
                {'error': f'File too large. Maximum size: {settings.MAX_VIDEO_SIZE // (1024*1024)}MB'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        start_time = time.time()
        
        try:
            # Create a temporary file to store the uploaded video
            with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
                for chunk in video_file.chunks():
                    tmp_file.write(chunk)
                tmp_file_path = tmp_file.name
            
            # Transcribe the video
            transcription_result = ai_service.transcribe_video(tmp_file_path, model=whisper_model)
            
            # Create video chat session
            video_chat = VideoChat.objects.create(
                user=request.user,
                tool=tool,
                video_filename=video_file.name,
                video_file_path=tmp_file_path,  # In production, store in proper media storage
                video_size=video_file.size,
                video_duration=transcription_result.get('duration'),
                transcript=transcription_result['transcript'],
                language=transcription_result.get('language', 'en'),
                transcription_model=whisper_model
            )
            
            processing_time = time.time() - start_time
            
            # Create usage record
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data={'filename': video_file.name, 'size': video_file.size},
                output_data={'session_id': str(video_chat.id), 'transcript_length': len(transcription_result['transcript'])},
                processing_time=processing_time
            )
            
            # Clean up temp file after successful processing
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)
            
            serializer = VideoChatSessionSerializer(video_chat)
            return Response({
                'result': serializer.data,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            # Clean up temp file on error
            if 'tmp_file_path' in locals() and os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)
            
            logger.error(f"Video upload/transcription error: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class VideoChatView(BaseToolView):
    """Chat with video content"""
    tool_slug = 'video-chat'
    
    def post(self, request):
        serializer = VideoChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        ai_service = AIService()
        
        try:
            # Get video chat session
            video_chat = VideoChat.objects.get(
                id=serializer.validated_data['session_id'],
                user=request.user
            )
        except VideoChat.DoesNotExist:
            return Response(
                {'error': 'Video chat session not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        start_time = time.time()
        
        try:
            # Get the user's question
            question = serializer.validated_data['question']
            
            # Generate response using AI
            response = ai_service.chat_with_video(
                transcript=video_chat.transcript,
                user_question=question,
                chat_history=video_chat.chat_history
            )
            
            # Update chat history
            video_chat.add_message('user', question)
            video_chat.add_message('assistant', response)
            
            processing_time = time.time() - start_time
            
            return Response({
                'result': {
                    'response': response,
                    'session_id': str(video_chat.id),
                    'chat_history': video_chat.chat_history
                },
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"Video chat error: {e}")
            return Response(
                {'error': 'Failed to process chat message'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class VideoChatSessionView(generics.RetrieveAPIView):
    """Get video chat session details"""
    serializer_class = VideoChatSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return VideoChat.objects.filter(user=self.request.user)


class VideoChatListView(generics.ListAPIView):
    """List user's video chat sessions"""
    serializer_class = VideoChatSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return VideoChat.objects.filter(user=self.request.user)


class ContentCalendarView(BaseToolView):
    """Generate 30-day social media content calendar"""
    tool_slug = 'content-calendar'
    
    def post(self, request):
        from rest_framework import serializers
        
        # Define serializer inline for simplicity
        class ContentCalendarSerializer(serializers.Serializer):
            business_description = serializers.CharField(
                required=True,
                help_text="One-line description of your business"
            )
        
        serializer = ContentCalendarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        start_time = time.time()
        
        try:
            business_description = serializer.validated_data['business_description']
            
            # Generate content calendar using AI
            result = ai_service.generate_content_calendar(business_description)
            
            processing_time = time.time() - start_time
            
            # Create usage record if user is authenticated
            if request.user.is_authenticated:
                self.create_usage_record(
                    user=request.user,
                    tool=tool,
                    input_data={'business_description': business_description},
                    output_data=result,
                    processing_time=processing_time
                )
            
            return Response({
                'result': result,
                'processing_time': processing_time
            })
            
        except Exception as e:
            return self.handle_ai_error(e, "Content Calendar Generation")


class YouTubeTranscriptView(BaseToolView):
    """Process YouTube video URL and extract transcript with AI analysis"""
    tool_slug = 'youtube-transcript'
    
    def post(self, request):
        serializer = YouTubeTranscriptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        youtube_service = YouTubeService()
        
        youtube_url = serializer.validated_data['youtube_url']
        languages = serializer.validated_data.get('languages', ['en'])
        
        start_time = time.time()
        
        try:
            # Extract video information and transcript
            video_info = youtube_service.get_video_info(youtube_url)
            
            if not video_info['success']:
                return Response(
                    {'error': video_info['error']},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Generate AI content
            transcript = video_info['transcript']
            summary = ai_service.generate_youtube_summary(transcript, video_info.get('title', ''))
            key_points = ai_service.extract_youtube_key_points(transcript)
            
            # Create YouTube transcript session (handle anonymous users)
            youtube_session = YouTubeTranscript.objects.create(
                user=request.user if request.user.is_authenticated else None,
                tool=tool,
                youtube_url=youtube_url,
                video_id=video_info['video_id'],
                title=video_info.get('title', f"YouTube Video {video_info['video_id']}"),
                channel=video_info.get('channel', ''),
                duration=video_info.get('duration'),
                transcript=transcript,
                transcript_segments=video_info.get('segments', []),
                language=video_info.get('language', 'en'),
                is_generated=video_info.get('is_generated', False),
                summary=summary,
                key_points=key_points
            )
            
            processing_time = time.time() - start_time
            
            # Create usage record
            usage = self.create_usage_record(
                user=request.user,
                tool=tool,
                input_data={'url': youtube_url},
                output_data={
                    'session_id': str(youtube_session.id),
                    'transcript_length': len(transcript),
                    'key_points_count': len(key_points)
                },
                processing_time=processing_time
            )
            
            # Return the session data
            session_serializer = YouTubeTranscriptSessionSerializer(youtube_session)
            return Response({
                'result': session_serializer.data,
                'usage_id': usage.id if usage else None,
                'processing_time': processing_time
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.error(f"YouTube transcript error: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class YouTubeChatView(BaseToolView):
    """Chat with YouTube video content"""
    tool_slug = 'youtube-transcript'
    
    def post(self, request):
        serializer = YouTubeChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        ai_service = AIService()
        
        try:
            # Get YouTube transcript session
            youtube_session = YouTubeTranscript.objects.get(
                id=serializer.validated_data['session_id'],
                user=request.user
            )
        except YouTubeTranscript.DoesNotExist:
            return Response(
                {'error': 'YouTube transcript session not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        start_time = time.time()
        
        try:
            # Get the user's question
            question = serializer.validated_data['question']
            
            # Generate response using AI
            response = ai_service.chat_with_youtube(
                transcript=youtube_session.transcript,
                user_question=question,
                chat_history=youtube_session.chat_history
            )
            
            # Update chat history
            youtube_session.add_chat_message('user', question)
            youtube_session.add_chat_message('assistant', response)
            
            processing_time = time.time() - start_time
            
            return Response({
                'result': {
                    'response': response,
                    'session_id': str(youtube_session.id),
                    'chat_history': youtube_session.chat_history
                },
                'processing_time': processing_time
            })
            
        except Exception as e:
            logger.error(f"YouTube chat error: {e}")
            return Response(
                {'error': 'Failed to process chat message'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class YouTubeSessionView(generics.RetrieveAPIView):
    """Get YouTube transcript session details"""
    serializer_class = YouTubeTranscriptSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return YouTubeTranscript.objects.filter(user=self.request.user)


class YouTubeSessionListView(generics.ListAPIView):
    """List user's YouTube transcript sessions"""
    serializer_class = YouTubeTranscriptSessionSerializer
    permission_classes = [permissions.AllowAny]  # Allow anonymous for now
    
    def get_queryset(self):
        if self.request.user.is_authenticated:
            return YouTubeTranscript.objects.filter(user=self.request.user)
        else:
            # Return empty queryset for anonymous users
            return YouTubeTranscript.objects.none()


class CourseOutlineCreatorView(BaseToolView):
    """Generate comprehensive course outlines"""
    tool_slug = 'course-outline-creator'
    
    def post(self, request):
        from rest_framework import serializers
        
        # Define serializer for course outline input
        class CourseOutlineSerializer(serializers.Serializer):
            topic = serializers.CharField(
                required=True,
                help_text="Course topic or subject"
            )
            target_audience = serializers.CharField(
                required=True,
                help_text="Target audience for the course"
            )
            duration = serializers.CharField(
                required=True,
                help_text="Course duration (e.g., '8 weeks', '3 months')"
            )
            level = serializers.ChoiceField(
                choices=['beginner', 'intermediate', 'advanced'],
                required=True,
                help_text="Course difficulty level"
            )
            format = serializers.ChoiceField(
                choices=['video', 'text', 'mixed', 'workshop'],
                required=True,
                help_text="Course delivery format"
            )
            learning_goals = serializers.CharField(
                required=False,
                allow_blank=True,
                help_text="Specific learning goals (optional)"
            )
            prerequisites = serializers.CharField(
                required=False,
                allow_blank=True,
                help_text="Course prerequisites (optional)"
            )
        
        serializer = CourseOutlineSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        tool = self.get_tool()
        ai_service = AIService()
        start_time = time.time()
        
        try:
            # Generate course outline using AI
            result = ai_service.generate_course_outline(
                topic=serializer.validated_data['topic'],
                target_audience=serializer.validated_data['target_audience'],
                duration=serializer.validated_data['duration'],
                level=serializer.validated_data['level'],
                format=serializer.validated_data['format'],
                learning_goals=serializer.validated_data.get('learning_goals', ''),
                prerequisites=serializer.validated_data.get('prerequisites', '')
            )
            
            processing_time = time.time() - start_time
            
            # Create usage record if user is authenticated
            if request.user.is_authenticated:
                self.create_usage_record(
                    user=request.user,
                    tool=tool,
                    input_data=serializer.validated_data,
                    output_data=result,
                    processing_time=processing_time
                )
            
            return Response({
                'result': result,
                'processing_time': processing_time
            })
            
        except Exception as e:
            return self.handle_ai_error(e, "Course Outline Generation")