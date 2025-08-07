# Generated migration for YouTubeTranscript model

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('tools', '0002_add_video_chat'),
    ]

    operations = [
        migrations.CreateModel(
            name='YouTubeTranscript',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('youtube_url', models.URLField(max_length=500)),
                ('video_id', models.CharField(db_index=True, max_length=50)),
                ('title', models.CharField(blank=True, max_length=500)),
                ('channel', models.CharField(blank=True, max_length=200)),
                ('duration', models.FloatField(blank=True, help_text='Duration in seconds', null=True)),
                ('transcript', models.TextField()),
                ('transcript_segments', models.JSONField(default=list, help_text='Timestamped segments')),
                ('language', models.CharField(default='en', max_length=10)),
                ('is_generated', models.BooleanField(default=False, help_text='Whether transcript is auto-generated')),
                ('summary', models.TextField(blank=True)),
                ('key_points', models.JSONField(default=list, help_text='List of key points')),
                ('chat_history', models.JSONField(default=list)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('tool', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to='tools.tool')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='youtube_transcripts', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'youtube_transcripts',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='youtubetranscript',
            index=models.Index(fields=['user', 'created_at'], name='youtube_tra_user_id_c7d4a7_idx'),
        ),
        migrations.AddIndex(
            model_name='youtubetranscript',
            index=models.Index(fields=['video_id'], name='youtube_tra_video_i_8c9f3a_idx'),
        ),
    ]