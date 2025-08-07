from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'tools'

router = DefaultRouter()
router.register(r'documents', views.DocumentViewSet, basename='document')
router.register(r'templates', views.TemplateViewSet, basename='template')
router.register(r'saved-results', views.SavedResultViewSet, basename='saved-result')

urlpatterns = [
    # Tool list
    path('', views.ToolListView.as_view(), name='tool_list'),
    
    # AI-powered tools (specific endpoints must come before slug pattern)
    path('paraphrase/', views.ParaphraseView.as_view(), name='paraphrase'),
    path('grammar-check/', views.GrammarCheckView.as_view(), name='grammar_check'),
    path('essay-writer/', views.EssayGeneratorView.as_view(), name='essay_writer'),
    path('summarizer/', views.SummarizerView.as_view(), name='summarizer'),
    path('plagiarism-check/', views.PlagiarismCheckView.as_view(), name='plagiarism_check'),
    path('writing-improver/', views.WritingImproverView.as_view(), name='writing_improver'),
    path('outline-generator/', views.OutlineGeneratorView.as_view(), name='outline_generator'),
    path('translator/', views.TranslationView.as_view(), name='translator'),
    path('title-generator/', views.TitleGeneratorView.as_view(), name='title_generator'),
    path('tone-analyzer/', views.ToneAnalyzerView.as_view(), name='tone_analyzer'),
    path('citation-generator/', views.CitationGeneratorView.as_view(), name='citation_generator'),
    path('flashcard-creator/', views.FlashcardGeneratorView.as_view(), name='flashcard_creator'),
    path('quiz-generator/', views.QuizGeneratorView.as_view(), name='quiz_generator'),
    path('quiz-generator/evaluate/', views.QuizEvaluationView.as_view(), name='quiz_evaluate'),
    path('research-assistant/', views.ResearchAssistantView.as_view(), name='research_assistant'),
    path('meta-description-generator/', views.MetaDescriptionGeneratorView.as_view(), name='meta_description_generator'),
    path('content-calendar/', views.ContentCalendarView.as_view(), name='content_calendar'),
    path('course-outline-creator/', views.CourseOutlineCreatorView.as_view(), name='course_outline_creator'),
    
    # Video chat
    path('video-chat/upload/', views.VideoChatUploadView.as_view(), name='video_chat_upload'),
    path('video-chat/chat/', views.VideoChatView.as_view(), name='video_chat'),
    path('video-chat/sessions/', views.VideoChatListView.as_view(), name='video_chat_list'),
    path('video-chat/sessions/<int:pk>/', views.VideoChatSessionView.as_view(), name='video_chat_session'),
    
    # YouTube transcript
    path('youtube-transcript/', views.YouTubeTranscriptView.as_view(), name='youtube_transcript'),
    path('youtube-transcript/chat/', views.YouTubeChatView.as_view(), name='youtube_chat'),
    path('youtube-transcript/sessions/', views.YouTubeSessionListView.as_view(), name='youtube_session_list'),
    path('youtube-transcript/sessions/<uuid:pk>/', views.YouTubeSessionView.as_view(), name='youtube_session'),
    
    # Usage history
    path('usage-history/', views.ToolUsageHistoryView.as_view(), name='usage_history'),
    
    # Tool detail (must come after specific endpoints)
    path('<slug:slug>/', views.ToolDetailView.as_view(), name='tool_detail'),
    
    # Include router URLs
    path('', include(router.urls)),
]