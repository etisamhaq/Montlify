"""
YouTube service with proxy support to bypass rate limiting
"""
import os
import time
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class YouTubeProxyService:
    """
    YouTube transcript service with proxy and rate limit handling
    """
    
    @staticmethod
    def get_transcript_with_proxy(video_id: str) -> Dict:
        """
        Get transcript using proxy to avoid rate limiting
        """
        try:
            from youtube_transcript_api import YouTubeTranscriptApi
            
            # Configure proxy if available
            proxies = None
            if os.getenv('HTTP_PROXY'):
                proxies = {
                    'http': os.getenv('HTTP_PROXY'),
                    'https': os.getenv('HTTPS_PROXY', os.getenv('HTTP_PROXY'))
                }
                logger.info(f"Using proxy: {proxies}")
            
            # Add headers to appear more like a browser
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            }
            
            # Wait a bit to avoid rate limiting
            time.sleep(2)
            
            # Try to get transcript
            transcript = YouTubeTranscriptApi.get_transcript(
                video_id,
                proxies=proxies,
                cookies=None  # Don't use cookies to appear as new session
            )
            
            if transcript:
                text_parts = [entry['text'] for entry in transcript]
                full_text = ' '.join(text_parts)
                
                return {
                    'success': True,
                    'transcript': full_text,
                    'segments': transcript,
                    'method': 'proxy-method',
                    'video_id': video_id
                }
                
        except Exception as e:
            logger.error(f"Proxy method failed: {e}")
            
            # Check if it's rate limiting
            if "429" in str(e) or "Too Many Requests" in str(e):
                return {
                    'success': False,
                    'error': 'YouTube is temporarily blocking requests from this server. Please try again in 15-30 minutes, or consider using a VPN/proxy.',
                    'video_id': video_id,
                    'rate_limited': True
                }
        
        return {
            'success': False,
            'error': 'Failed to fetch transcript',
            'video_id': video_id
        }
    
    @staticmethod
    def get_transcript_with_cooldown(video_id: str) -> Dict:
        """
        Get transcript with cooldown period to avoid rate limiting
        """
        # Check if we recently made a request (implement caching)
        cache_key = f"youtube_request_{video_id}"
        
        # Add 10 second cooldown between requests
        time.sleep(10)
        
        try:
            # Try the request
            from youtube_transcript_api import YouTubeTranscriptApi
            
            transcript = YouTubeTranscriptApi.get_transcript(video_id)
            
            if transcript:
                text_parts = [entry['text'] for entry in transcript]
                full_text = ' '.join(text_parts)
                
                return {
                    'success': True,
                    'transcript': full_text,
                    'segments': transcript,
                    'method': 'cooldown-method',
                    'video_id': video_id
                }
                
        except Exception as e:
            if "429" in str(e):
                wait_time = 60  # Wait 1 minute
                return {
                    'success': False,
                    'error': f'Rate limited. Please wait {wait_time} seconds before trying again.',
                    'video_id': video_id,
                    'rate_limited': True,
                    'retry_after': wait_time
                }
        
        return {
            'success': False,
            'error': 'Failed to fetch transcript',
            'video_id': video_id
        }