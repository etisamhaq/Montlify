from rest_framework import serializers
from .models import Tool, ToolUsage, Document, Template, SavedResult, VideoChat, YouTubeTranscript


class ToolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tool
        fields = [
            'id', 'name', 'slug', 'description', 'category',
            'icon', 'is_active', 'is_premium', 'is_implemented', 'usage_count'
        ]
        read_only_fields = ['id', 'usage_count']


class ToolUsageSerializer(serializers.ModelSerializer):
    tool_name = serializers.CharField(source='tool.name', read_only=True)
    
    class Meta:
        model = ToolUsage
        fields = [
            'id', 'tool', 'tool_name', 'input_data', 'output_data',
            'processing_time', 'tokens_used', 'error_message', 'created_at'
        ]
        read_only_fields = ['id', 'processing_time', 'tokens_used', 'created_at']


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = [
            'id', 'title', 'content', 'document_type', 'word_count',
            'language', 'is_public', 'version', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'word_count', 'version', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        document = super().create(validated_data)
        document.calculate_word_count()
        return document


class TemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Template
        fields = [
            'id', 'name', 'slug', 'description', 'category',
            'content', 'variables', 'is_premium', 'usage_count'
        ]
        read_only_fields = ['id', 'slug', 'usage_count']


class SavedResultSerializer(serializers.ModelSerializer):
    tool_usage = ToolUsageSerializer(read_only=True)
    
    class Meta:
        model = SavedResult
        fields = [
            'id', 'tool_usage', 'title', 'notes',
            'is_favorite', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


# Tool-specific serializers
class ParaphraseSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=10000)
    mode = serializers.ChoiceField(
        choices=['standard', 'formal', 'creative', 'simple', 'expand', 'shorten'],
        default='standard'
    )


class GrammarCheckSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=10000)


class EssayGeneratorSerializer(serializers.Serializer):
    topic = serializers.CharField(max_length=500)
    length = serializers.IntegerField(min_value=100, max_value=2000, default=500)
    essay_type = serializers.ChoiceField(
        choices=['argumentative', 'descriptive', 'narrative', 'expository', 'persuasive'],
        default='argumentative'
    )


class SummarizerSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=50000)
    length = serializers.ChoiceField(
        choices=['short', 'medium', 'long', 'bullets'],
        default='medium'
    )


class PlagiarismCheckSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=50000)


class WritingImproverSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=10000)
    focus = serializers.ChoiceField(
        choices=['clarity', 'conciseness', 'engagement', 'academic', 'business'],
        default='clarity'
    )


class OutlineGeneratorSerializer(serializers.Serializer):
    topic = serializers.CharField(max_length=500)
    outline_type = serializers.ChoiceField(
        choices=['essay', 'article', 'report', 'story', 'presentation'],
        default='essay'
    )


class TranslationSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=10000)
    target_language = serializers.CharField(max_length=50)


class TitleGeneratorSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=5000)
    style = serializers.ChoiceField(
        choices=['engaging', 'academic', 'seo', 'creative', 'professional'],
        default='engaging'
    )


class ToneAnalyzerSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=10000)


class CitationGeneratorSerializer(serializers.Serializer):
    source_info = serializers.DictField(
        child=serializers.CharField(),
        help_text="Dictionary containing source information (title, author, year, url, etc.)"
    )
    style = serializers.ChoiceField(
        choices=['apa', 'mla', 'chicago', 'harvard'],
        default='apa'
    )


class FlashcardGeneratorSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=10000)
    num_cards = serializers.IntegerField(min_value=1, max_value=50, default=10)


class QuizGeneratorSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=10000)
    num_questions = serializers.IntegerField(min_value=1, max_value=20, default=5)


class MetaDescriptionSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=10000)
    keywords = serializers.ListField(
        child=serializers.CharField(max_length=50),
        allow_empty=True,
        required=False,
        help_text="List of keywords to include in the meta description"
    )
    tone = serializers.ChoiceField(
        choices=['professional', 'casual', 'urgent', 'informative', 'promotional'],
        default='professional'
    )
    target_length = serializers.IntegerField(
        min_value=120,
        max_value=160,
        default=155,
        help_text="Target character length for the meta description"
    )


class VideoUploadSerializer(serializers.Serializer):
    video = serializers.FileField(
        help_text="Video file to upload (MP4, MOV, AVI, MKV, WebM)"
    )
    whisper_model = serializers.ChoiceField(
        choices=['whisper-large-v3', 'whisper-large-v3-turbo'],
        default='whisper-large-v3-turbo',
        required=False
    )


class VideoChatSerializer(serializers.Serializer):
    session_id = serializers.CharField(help_text="Video chat session ID")
    question = serializers.CharField(max_length=1000, help_text="Question about the video")


class VideoChatSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = VideoChat
        fields = [
            'id', 'video_filename', 'video_size', 'video_duration',
            'transcript', 'language', 'chat_history', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class YouTubeTranscriptSerializer(serializers.Serializer):
    """Serializer for YouTube transcript extraction request"""
    youtube_url = serializers.URLField(
        help_text="YouTube video URL",
        required=True
    )
    languages = serializers.ListField(
        child=serializers.CharField(max_length=10),
        required=False,
        help_text="Preferred languages for transcript (e.g., ['en', 'es'])"
    )


class YouTubeTranscriptSessionSerializer(serializers.ModelSerializer):
    """Serializer for YouTube transcript session data"""
    formatted_duration = serializers.SerializerMethodField()
    
    class Meta:
        model = YouTubeTranscript
        fields = [
            'id', 'youtube_url', 'video_id', 'title', 'channel', 
            'duration', 'formatted_duration', 'transcript', 
            'language', 'is_generated', 'summary', 'key_points',
            'chat_history', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'formatted_duration']
    
    def get_formatted_duration(self, obj):
        return obj.get_formatted_duration()


class YouTubeChatSerializer(serializers.Serializer):
    """Serializer for YouTube video chat interaction"""
    session_id = serializers.UUIDField(
        help_text="YouTube transcript session ID",
        required=True
    )
    question = serializers.CharField(
        max_length=1000,
        help_text="Question about the video content",
        required=True
    )