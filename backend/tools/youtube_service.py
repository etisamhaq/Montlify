"""
YouTube transcript extraction service
"""
import re
import logging
from typing import Dict, List, Optional
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import TextFormatter
try:
    from youtube_transcript_api._errors import (
        TranscriptsDisabled,
        NoTranscriptFound,
        VideoUnavailable,
    )
except ImportError:
    # Fallback for older versions
    from youtube_transcript_api import TranscriptsDisabled, NoTranscriptFound
    VideoUnavailable = Exception

logger = logging.getLogger(__name__)


class YouTubeService:
    """Service for extracting transcripts from YouTube videos"""
    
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
    
    @staticmethod
    def get_transcript(video_id: str, languages: Optional[List[str]] = None) -> Dict:
        """
        Fetch transcript for a YouTube video
        
        Args:
            video_id: YouTube video ID
            languages: List of language codes to try (e.g., ['en', 'es'])
        
        Returns:
            Dict containing transcript and metadata
        """
        # Clean the video ID
        video_id = video_id.strip()
        
        try:
            # First, try to get transcript directly with better error handling
            logger.info(f"Attempting to fetch transcript for video: {video_id}")
            
            # Set default languages if none provided
            if not languages:
                languages = ['en', 'en-US', 'en-GB']
            # Try to get transcript in specified languages or auto-detect
            if languages:
                transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
                transcript = None
                
                # Try manual transcripts first
                for lang in languages:
                    try:
                        transcript = transcript_list.find_manually_created_transcript([lang])
                        break
                    except:
                        continue
                
                # If no manual transcript, try auto-generated
                if not transcript:
                    for lang in languages:
                        try:
                            transcript = transcript_list.find_generated_transcript([lang])
                            break
                        except:
                            continue
                
                if not transcript:
                    # Fall back to any available transcript
                    transcript = transcript_list.find_transcript(['en'])
                
                transcript_data = transcript.fetch()
                language = transcript.language_code
            else:
                # Auto-detect and fetch the best available transcript
                transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
                
                transcript = None
                transcript_data = []
                language = 'en'
                
                # Try to get transcripts
                available_transcripts = list(transcript_list)
                if not available_transcripts:
                    raise Exception("No transcripts available for this video")
                
                # Prefer manually created transcripts
                try:
                    transcript = transcript_list.find_manually_created_transcript(['en'])
                except:
                    # Fall back to auto-generated
                    try:
                        transcript = transcript_list.find_generated_transcript(['en'])
                    except:
                        # Get first available transcript
                        if available_transcripts:
                            transcript = available_transcripts[0]
                
                if transcript:
                    transcript_data = transcript.fetch()
                    language = transcript.language_code
                else:
                    raise Exception("Could not find any usable transcript")
            
            # Format transcript as plain text
            formatter = TextFormatter()
            text_transcript = formatter.format_transcript(transcript_data)
            
            # Calculate total duration
            duration = 0
            if transcript_data:
                last_segment = transcript_data[-1]
                duration = last_segment['start'] + last_segment.get('duration', 0)
            
            return {
                'success': True,
                'transcript': text_transcript,
                'segments': transcript_data,
                'language': language,
                'duration': duration,
                'is_generated': transcript.is_generated if transcript else False,
                'video_id': video_id
            }
            
        except (TranscriptsDisabled, NoTranscriptFound) as e:
            logger.warning(f"No transcript available for video {video_id}: {e}")
            return {
                'success': False,
                'error': 'This video does not have captions/subtitles available. Try another video with closed captions enabled.',
                'video_id': video_id
            }
        except VideoUnavailable as e:
            logger.warning(f"Video unavailable: {video_id}: {e}")
            return {
                'success': False,
                'error': 'This video is unavailable, private, or deleted.',
                'video_id': video_id
            }
        except Exception as e:
            logger.error(f"Failed to fetch transcript for video {video_id}: {e}")
            
            error_message = str(e).lower()
            
            # Handle XML parsing errors (common issue)
            if "no element found" in error_message or "xml" in error_message:
                # This often means the video has captions but there's a temporary API issue
                return {
                    'success': False,
                    'error': 'Unable to fetch captions due to a temporary YouTube API issue. Please try again in a few moments or try a different video.',
                    'video_id': video_id
                }
            elif "Subtitles are disabled" in error_message:
                return {
                    'success': False,
                    'error': 'Subtitles are disabled for this video',
                    'video_id': video_id
                }
            elif "Video unavailable" in error_message:
                return {
                    'success': False,
                    'error': 'Video is unavailable or private',
                    'video_id': video_id
                }
            elif "No transcripts" in error_message:
                return {
                    'success': False,
                    'error': 'No transcripts available for this video',
                    'video_id': video_id
                }
            elif "Could not retrieve" in error_message:
                return {
                    'success': False,
                    'error': 'Could not retrieve transcript. The video may not have captions or they may be disabled.',
                    'video_id': video_id
                }
            else:
                return {
                    'success': False,
                    'error': f'Failed to fetch transcript: {error_message}',
                    'video_id': video_id
                }
    
    @staticmethod
    def get_transcript_with_fallback(video_id: str) -> Dict:
        """
        Try to get transcript with fallback to robust service
        """
        # Check for rate limiting in recent attempts
        error_keywords = ['429', 'too many requests', 'rate limit']
        
        # First try the standard method
        result = YouTubeService.get_transcript(video_id)
        
        # If it failed, try the robust service
        if not result['success']:
            logger.info(f"Standard method failed, trying robust service for {video_id}")
            try:
                from .youtube_robust_service import YouTubeRobustService
                robust_result = YouTubeRobustService.get_transcript_combined(video_id)
                if robust_result['success']:
                    logger.info(f"Robust method succeeded using: {robust_result.get('method')}")
                    return robust_result
            except Exception as e:
                logger.error(f"Robust method also failed: {e}")
        
        return result
    
    @staticmethod
    def get_video_info(url: str) -> Dict:
        """
        Extract video information and transcript from YouTube URL
        
        Args:
            url: YouTube video URL
        
        Returns:
            Dict containing video info and transcript
        """
        video_id = YouTubeService.extract_video_id(url)
        
        if not video_id:
            return {
                'success': False,
                'error': 'Invalid YouTube URL'
            }
        
        # Get transcript with fallback methods
        transcript_result = YouTubeService.get_transcript_with_fallback(video_id)
        
        if transcript_result['success']:
            # Add the URL to the result
            transcript_result['url'] = url
            transcript_result['video_id'] = video_id
            
            # Try to extract title from the page (optional enhancement)
            # For now, we'll use the video ID as a placeholder
            transcript_result['title'] = f"YouTube Video {video_id}"
            
        return transcript_result
    
    @staticmethod
    def search_in_transcript(transcript_segments: List[Dict], query: str) -> List[Dict]:
        """
        Search for specific text within transcript segments
        
        Args:
            transcript_segments: List of transcript segments
            query: Search query
        
        Returns:
            List of matching segments with timestamps
        """
        query_lower = query.lower()
        matches = []
        
        for segment in transcript_segments:
            if query_lower in segment.get('text', '').lower():
                matches.append({
                    'text': segment['text'],
                    'start': segment['start'],
                    'duration': segment.get('duration', 0),
                    'timestamp': YouTubeService.format_timestamp(segment['start'])
                })
        
        return matches
    
    @staticmethod
    def format_timestamp(seconds: float) -> str:
        """Convert seconds to HH:MM:SS format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds = int(seconds % 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"