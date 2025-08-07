"""
Alternative YouTube transcript service with fallback methods
"""
import re
import json
import logging
from typing import Dict, Optional
import requests
from youtube_transcript_api import YouTubeTranscriptApi

logger = logging.getLogger(__name__)


class YouTubeAltService:
    """Alternative methods for fetching YouTube transcripts"""
    
    @staticmethod
    def get_transcript_safe(video_id: str) -> Dict:
        """
        Safely fetch transcript with multiple fallback methods
        """
        video_id = video_id.strip()
        
        # Method 1: Try standard youtube-transcript-api
        try:
            logger.info(f"Method 1: Standard API for {video_id}")
            transcript = YouTubeTranscriptApi.get_transcript(video_id)
            
            if transcript:
                text_parts = [entry['text'] for entry in transcript]
                full_text = ' '.join(text_parts)
                
                return {
                    'success': True,
                    'transcript': full_text,
                    'segments': transcript,
                    'method': 'standard_api',
                    'video_id': video_id
                }
        except Exception as e:
            logger.warning(f"Method 1 failed: {e}")
        
        # Method 2: Try with different language codes
        try:
            logger.info(f"Method 2: Try multiple languages for {video_id}")
            language_codes = ['en', 'en-US', 'en-GB', 'en-CA', 'en-AU', 'en-IN']
            
            for lang in language_codes:
                try:
                    transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=[lang])
                    if transcript:
                        text_parts = [entry['text'] for entry in transcript]
                        full_text = ' '.join(text_parts)
                        
                        return {
                            'success': True,
                            'transcript': full_text,
                            'segments': transcript,
                            'language': lang,
                            'method': 'language_specific',
                            'video_id': video_id
                        }
                except:
                    continue
                    
        except Exception as e:
            logger.warning(f"Method 2 failed: {e}")
        
        # Method 3: Try to list and fetch any available transcript
        try:
            logger.info(f"Method 3: List and fetch any transcript for {video_id}")
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            
            # Try to get ANY transcript
            for transcript in transcript_list:
                try:
                    data = transcript.fetch()
                    if data:
                        text_parts = [entry['text'] for entry in data]
                        full_text = ' '.join(text_parts)
                        
                        return {
                            'success': True,
                            'transcript': full_text,
                            'segments': data,
                            'language': transcript.language_code,
                            'is_generated': transcript.is_generated,
                            'method': 'any_available',
                            'video_id': video_id
                        }
                except Exception as fetch_error:
                    logger.warning(f"Failed to fetch {transcript.language}: {fetch_error}")
                    continue
                    
        except Exception as e:
            logger.warning(f"Method 3 failed: {e}")
        
        # Method 4: Try without specifying languages (auto-detect)
        try:
            logger.info(f"Method 4: Auto-detect language for {video_id}")
            # Get transcripts without specifying language
            transcripts = YouTubeTranscriptApi.list_transcripts(video_id)
            
            # First try manually created
            try:
                transcript = transcripts.find_manually_created_transcript()
                data = transcript.fetch()
                text_parts = [entry['text'] for entry in data]
                full_text = ' '.join(text_parts)
                
                return {
                    'success': True,
                    'transcript': full_text,
                    'segments': data,
                    'language': transcript.language_code,
                    'is_generated': False,
                    'method': 'manual_transcript',
                    'video_id': video_id
                }
            except:
                # Try auto-generated
                try:
                    transcript = transcripts.find_generated_transcript()
                    data = transcript.fetch()
                    text_parts = [entry['text'] for entry in data]
                    full_text = ' '.join(text_parts)
                    
                    return {
                        'success': True,
                        'transcript': full_text,
                        'segments': data,
                        'language': transcript.language_code,
                        'is_generated': True,
                        'method': 'generated_transcript',
                        'video_id': video_id
                    }
                except:
                    pass
                    
        except Exception as e:
            logger.warning(f"Method 4 failed: {e}")
        
        # All methods failed
        logger.error(f"All methods failed for video {video_id}")
        return {
            'success': False,
            'error': 'Unable to fetch transcript. The video may not have captions, or there may be a temporary issue with YouTube\'s API.',
            'video_id': video_id
        }
    
    @staticmethod
    def extract_video_id(url: str) -> Optional[str]:
        """Extract video ID from various YouTube URL formats"""
        patterns = [
            r'(?:youtube\.com\/watch\?v=)([\w-]+)',
            r'(?:youtu\.be\/)([\w-]+)',
            r'(?:youtube\.com\/embed\/)([\w-]+)',
            r'(?:youtube\.com\/v\/)([\w-]+)',
            r'(?:youtube\.com\/shorts\/)([\w-]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        # If no pattern matches, assume it might be just the video ID
        if re.match(r'^[\w-]+$', url) and len(url) == 11:
            return url
            
        return None