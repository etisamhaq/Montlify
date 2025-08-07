from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
import json

User = get_user_model()


class Tool(models.Model):
    TOOL_CATEGORIES = (
        ('writing', 'Writing Tools'),
        ('education', 'Education Tools'),
        ('seo', 'SEO Tools'),
        ('utility', 'Utility Tools'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=TOOL_CATEGORIES)
    icon = models.CharField(max_length=50, help_text="Icon class name")
    
    is_active = models.BooleanField(default=True)
    is_premium = models.BooleanField(default=False)
    is_implemented = models.BooleanField(default=True, help_text="Whether the tool has been implemented")
    
    # Configuration
    config = models.JSONField(default=dict, blank=True)
    
    # Stats
    usage_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tools'
        ordering = ['category', 'name']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['category']),
        ]
    
    def __str__(self):
        return self.name
    
    def increment_usage(self):
        self.usage_count += 1
        self.save(update_fields=['usage_count'])


class ToolUsage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tool_usages')
    tool = models.ForeignKey(Tool, on_delete=models.CASCADE, related_name='usages')
    
    # Input/Output
    input_data = models.JSONField()
    output_data = models.JSONField(null=True, blank=True)
    
    # Metadata
    processing_time = models.FloatField(null=True, blank=True, help_text="Processing time in seconds")
    tokens_used = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tool_usages'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['tool', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.tool.name} - {self.created_at}"


class Document(models.Model):
    DOCUMENT_TYPES = (
        ('text', 'Text'),
        ('essay', 'Essay'),
        ('article', 'Article'),
        ('report', 'Report'),
        ('email', 'Email'),
        ('other', 'Other'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='documents')
    
    title = models.CharField(max_length=500)
    content = models.TextField()
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES, default='text')
    
    # Metadata
    word_count = models.IntegerField(default=0)
    language = models.CharField(max_length=10, default='en')
    is_public = models.BooleanField(default=False)
    
    # Related tool usage
    tool_usage = models.ForeignKey(ToolUsage, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Version control
    version = models.IntegerField(default=1)
    parent_document = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='versions')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'documents'
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', 'updated_at']),
            models.Index(fields=['document_type']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.user.email}"
    
    def calculate_word_count(self):
        self.word_count = len(self.content.split())
        self.save(update_fields=['word_count'])
    
    def create_version(self):
        new_version = Document.objects.create(
            user=self.user,
            title=self.title,
            content=self.content,
            document_type=self.document_type,
            word_count=self.word_count,
            language=self.language,
            is_public=self.is_public,
            version=self.version + 1,
            parent_document=self if not self.parent_document else self.parent_document
        )
        return new_version


class Template(models.Model):
    TEMPLATE_CATEGORIES = (
        ('business', 'Business'),
        ('academic', 'Academic'),
        ('creative', 'Creative'),
        ('marketing', 'Marketing'),
        ('personal', 'Personal'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=TEMPLATE_CATEGORIES)
    
    # Template content with placeholders
    content = models.TextField()
    variables = models.JSONField(default=list, help_text="List of variable names in the template")
    
    # Metadata
    is_premium = models.BooleanField(default=False)
    usage_count = models.IntegerField(default=0)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'templates'
        ordering = ['category', 'name']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['category']),
        ]
    
    def __str__(self):
        return self.name
    
    def increment_usage(self):
        self.usage_count += 1
        self.save(update_fields=['usage_count'])


class SavedResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_results')
    tool_usage = models.ForeignKey(ToolUsage, on_delete=models.CASCADE)
    
    title = models.CharField(max_length=500)
    notes = models.TextField(blank=True)
    is_favorite = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'saved_results'
        ordering = ['-created_at']
        unique_together = ['user', 'tool_usage']
    
    def __str__(self):
        return f"{self.title} - {self.user.email}"


class VideoChat(models.Model):
    """Store video chat sessions"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='video_chats')
    tool = models.ForeignKey(Tool, on_delete=models.SET_NULL, null=True)
    
    # Video information
    video_filename = models.CharField(max_length=255)
    video_file_path = models.CharField(max_length=500)
    video_size = models.BigIntegerField(help_text="File size in bytes")
    video_duration = models.FloatField(null=True, blank=True, help_text="Duration in seconds")
    
    # Transcription data
    transcript = models.TextField()
    language = models.CharField(max_length=10, default='en')
    transcription_model = models.CharField(max_length=50, default='whisper-large-v3-turbo')
    
    # Chat data
    chat_history = models.JSONField(default=list)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'video_chats'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
        ]
    
    def __str__(self):
        return f"Video Chat: {self.video_filename} - {self.user.email}"
    
    def add_message(self, role: str, content: str):
        """Add a message to the chat history"""
        self.chat_history.append({
            'role': role,
            'content': content,
            'timestamp': timezone.now().isoformat()
        })
        self.save(update_fields=['chat_history', 'updated_at'])


class YouTubeTranscript(models.Model):
    """Store YouTube video transcript sessions"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='youtube_transcripts', null=True, blank=True)
    tool = models.ForeignKey(Tool, on_delete=models.SET_NULL, null=True)
    
    # YouTube video information
    youtube_url = models.URLField(max_length=500)
    video_id = models.CharField(max_length=50, db_index=True)
    title = models.CharField(max_length=500, blank=True)
    channel = models.CharField(max_length=200, blank=True)
    duration = models.FloatField(null=True, blank=True, help_text="Duration in seconds")
    
    # Transcript data
    transcript = models.TextField()
    transcript_segments = models.JSONField(default=list, help_text="Timestamped segments")
    language = models.CharField(max_length=10, default='en')
    is_generated = models.BooleanField(default=False, help_text="Whether transcript is auto-generated")
    
    # AI-generated content
    summary = models.TextField(blank=True)
    key_points = models.JSONField(default=list, help_text="List of key points")
    
    # Chat data
    chat_history = models.JSONField(default=list)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'youtube_transcripts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['video_id']),
        ]
    
    def __str__(self):
        user_email = self.user.email if self.user else "Anonymous"
        return f"YouTube: {self.title or self.video_id} - {user_email}"
    
    def add_chat_message(self, role: str, content: str):
        """Add a message to the chat history"""
        self.chat_history.append({
            'role': role,
            'content': content,
            'timestamp': timezone.now().isoformat()
        })
        self.save(update_fields=['chat_history', 'updated_at'])
    
    def get_formatted_duration(self):
        """Get duration in HH:MM:SS format"""
        if not self.duration:
            return "Unknown"
        
        hours = int(self.duration // 3600)
        minutes = int((self.duration % 3600) // 60)
        seconds = int(self.duration % 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"