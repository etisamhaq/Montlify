"""
Robust YouTube transcript service with multiple fallback methods
"""
import re
import time
import logging
from typing import Dict, Optional, List
import xml.etree.ElementTree as ET
import requests

logger = logging.getLogger(__name__)


class YouTubeRobustService:
    """
    Robust YouTube transcript fetcher with multiple methods and rate limiting handling
    """
    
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
        
        if re.match(r'^[\w-]+$', url) and len(url) == 11:
            return url
            
        return None
    
    @staticmethod
    def get_transcript_pytube(video_id: str) -> Dict:
        """
        Method 1: Try using pytube to get captions
        """
        try:
            from pytube import YouTube
            
            logger.info(f"Trying pytube method for {video_id}")
            
            # Create YouTube object
            yt = YouTube(f"https://www.youtube.com/watch?v={video_id}")
            
            # Try to get captions
            if yt.captions:
                # Prefer English captions
                caption = None
                
                # Try different English variants
                for lang_code in ['en', 'a.en', 'en-US', 'en-GB']:
                    if lang_code in yt.captions:
                        caption = yt.captions[lang_code]
                        break
                
                # If no English, get first available
                if not caption and yt.captions:
                    caption = list(yt.captions.values())[0]
                
                if caption:
                    # Get the caption XML
                    xml_captions = caption.xml_captions
                    
                    # Parse XML to extract text
                    root = ET.fromstring(xml_captions)
                    segments = []
                    full_text = []
                    
                    for child in root:
                        if child.tag == 'p':
                            start = float(child.attrib.get('t', 0)) / 1000
                            duration = float(child.attrib.get('d', 0)) / 1000
                            text = child.text or ''
                            
                            # Clean up the text
                            text = text.replace('\\n', ' ').strip()
                            
                            if text:
                                segments.append({
                                    'text': text,
                                    'start': start,
                                    'duration': duration
                                })
                                full_text.append(text)
                    
                    if segments:
                        return {
                            'success': True,
                            'transcript': ' '.join(full_text),
                            'segments': segments,
                            'language': caption.code,
                            'method': 'pytube',
                            'video_id': video_id,
                            'title': yt.title,
                            'duration': yt.length
                        }
                        
        except Exception as e:
            logger.warning(f"Pytube method failed: {e}")
        
        return {'success': False, 'error': 'Pytube method failed'}
    
    @staticmethod
    def get_transcript_with_retry(video_id: str, max_retries: int = 3) -> Dict:
        """
        Method 2: Try youtube-transcript-api with retry logic
        """
        try:
            from youtube_transcript_api import YouTubeTranscriptApi
            
            for attempt in range(max_retries):
                try:
                    logger.info(f"Attempt {attempt + 1} for {video_id}")
                    
                    # Add delay between attempts to avoid rate limiting
                    if attempt > 0:
                        time.sleep(2 ** attempt)  # Exponential backoff
                    
                    # Try to get transcript
                    transcript = YouTubeTranscriptApi.get_transcript(video_id)
                    
                    if transcript:
                        text_parts = [entry['text'] for entry in transcript]
                        full_text = ' '.join(text_parts)
                        
                        return {
                            'success': True,
                            'transcript': full_text,
                            'segments': transcript,
                            'method': 'youtube-transcript-api-retry',
                            'video_id': video_id
                        }
                        
                except Exception as e:
                    if "429" in str(e) or "Too Many Requests" in str(e):
                        logger.warning(f"Rate limited on attempt {attempt + 1}, retrying...")
                        continue
                    else:
                        break
                        
        except Exception as e:
            logger.warning(f"Retry method failed: {e}")
        
        return {'success': False, 'error': 'All retry attempts failed'}
    
    @staticmethod
    def get_transcript_manual(video_id: str) -> Dict:
        """
        Method 3: Manual caption extraction using direct API calls
        """
        try:
            logger.info(f"Trying manual extraction for {video_id}")
            
            # First, get the video page to extract player response
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            # Try to get video info
            url = f"https://www.youtube.com/watch?v={video_id}"
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                # Look for captions in the page
                if '"captions":' in response.text:
                    # Extract caption track URLs using regex
                    import json
                    
                    # Find the ytInitialPlayerResponse
                    match = re.search(r'ytInitialPlayerResponse\s*=\s*({.+?});', response.text)
                    if match:
                        try:
                            player_response = json.loads(match.group(1))
                            
                            # Check for caption tracks
                            captions = player_response.get('captions', {})
                            caption_tracks = captions.get('playerCaptionsTracklistRenderer', {}).get('captionTracks', [])
                            
                            if caption_tracks:
                                # Get the first English track or first available
                                caption_url = None
                                for track in caption_tracks:
                                    if 'en' in track.get('languageCode', ''):
                                        caption_url = track.get('baseUrl')
                                        break
                                
                                if not caption_url and caption_tracks:
                                    caption_url = caption_tracks[0].get('baseUrl')
                                
                                if caption_url:
                                    # Fetch the captions
                                    caption_response = requests.get(caption_url, headers=headers, timeout=10)
                                    if caption_response.status_code == 200:
                                        # Parse the caption XML
                                        root = ET.fromstring(caption_response.text)
                                        segments = []
                                        full_text = []
                                        
                                        for text_elem in root.findall('.//text'):
                                            start = float(text_elem.get('start', 0))
                                            duration = float(text_elem.get('dur', 0))
                                            text = text_elem.text or ''
                                            
                                            # Clean the text
                                            text = re.sub(r'<[^>]+>', '', text)  # Remove HTML tags
                                            text = text.replace('\\n', ' ').replace('&amp;', '&').strip()
                                            
                                            if text:
                                                segments.append({
                                                    'text': text,
                                                    'start': start,
                                                    'duration': duration
                                                })
                                                full_text.append(text)
                                        
                                        if segments:
                                            return {
                                                'success': True,
                                                'transcript': ' '.join(full_text),
                                                'segments': segments,
                                                'method': 'manual-extraction',
                                                'video_id': video_id
                                            }
                        except json.JSONDecodeError:
                            logger.error("Failed to parse player response JSON")
                            
        except Exception as e:
            logger.warning(f"Manual extraction failed: {e}")
        
        return {'success': False, 'error': 'Manual extraction failed'}
    
    @staticmethod
    def get_transcript_combined(video_id: str) -> Dict:
        """
        Try all methods in sequence until one succeeds
        """
        logger.info(f"Starting combined transcript fetch for {video_id}")
        
        # Method 1: Try pytube first (often more reliable)
        result = YouTubeRobustService.get_transcript_pytube(video_id)
        if result.get('success'):
            logger.info(f"Success with pytube for {video_id}")
            return result
        
        # Method 2: Try youtube-transcript-api with retry
        result = YouTubeRobustService.get_transcript_with_retry(video_id)
        if result.get('success'):
            logger.info(f"Success with youtube-transcript-api for {video_id}")
            return result
        
        # Method 3: Try manual extraction
        result = YouTubeRobustService.get_transcript_manual(video_id)
        if result.get('success'):
            logger.info(f"Success with manual extraction for {video_id}")
            return result
        
        # All methods failed
        logger.error(f"All methods failed for {video_id}")
        return {
            'success': False,
            'error': 'Unable to fetch transcript. The video may not have captions, or all extraction methods failed. Please try again later.',
            'video_id': video_id
        }