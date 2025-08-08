# Migration to remove Video-related models

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('tools', '0002_add_video_chat'),
        ('tools', '0002_add_is_implemented'),
    ]

    operations = [
        # Remove VideoChat model and related tables
        migrations.RunSQL(
            "DROP TABLE IF EXISTS video_chats CASCADE;",
            reverse_sql=migrations.RunSQL.noop,
        ),
        migrations.RunSQL(
            "DROP TABLE IF EXISTS youtube_transcripts CASCADE;",
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]