"""
Video Download Service for YouTube and Instagram
"""
import os
import re
import uuid
import logging
import tempfile
import time
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse
import yt_dlp
import instaloader
from django.conf import settings
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class VideoDownloadService:
    """Service for downloading videos from YouTube and Instagram"""
    
    YOUTUBE_REGEX = re.compile(
        r'(https?://)?(www\.)?(youtube\.com/(watch\?v=|embed/|v/|shorts/)|youtu\.be/)[\w-]+',
        re.IGNORECASE
    )
    
    INSTAGRAM_REGEX = re.compile(
        r'(https?://)?(www\.)?(instagram\.com|instagr\.am)/(p|reel|tv)/[\w-]+',
        re.IGNORECASE
    )
    
    MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB
    ALLOWED_FORMATS = ['mp4', 'webm', 'mp3']
    
    def __init__(self):
        """Initialize the video download service"""
        # Create temp directory for downloads
        self.temp_dir = Path(tempfile.gettempdir()) / 'video_downloads'
        self.temp_dir.mkdir(exist_ok=True)
        
        # Configure yt-dlp options with anti-403 measures
        self.yt_dlp_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'nocheckcertificate': True,
            'outtmpl': str(self.temp_dir / '%(title)s.%(ext)s'),
            'max_filesize': self.MAX_FILE_SIZE,
            'socket_timeout': 30,
            'retries': 3,
            'ignoreerrors': False,
            'prefer_ffmpeg': True,
            # Anti-403 measures
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'referer': 'https://www.youtube.com/',
            'cookiefile': None,  # Can be set to a cookies.txt file if needed
            'age_limit': None,
            'geo_bypass': True,
            'geo_bypass_country': 'US',
            # Format selection options
            'format': 'best[ext=mp4]/best',
            'merge_output_format': 'mp4',
            # Additional options to avoid detection
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'simulate': False,
            'skip_download': False,
            'writesubtitles': False,
            'writeautomaticsub': False,
            'allsubtitles': False,
            'listsubtitles': False,
            'subtitlesformat': 'best',
            'subtitleslangs': [],
            'matchtitle': None,
            'rejecttitle': None,
            'max_downloads': None,
            'min_filesize': None,
            'max_filesize': self.MAX_FILE_SIZE,
            'noplaylist': True,
            'logtostderr': False,
            'consoletitle': False,
            'noprogress': True,
            'verbose': False,
        }
        
        # Configure Instaloader
        self.insta_loader = instaloader.Instaloader(
            dirname_pattern=str(self.temp_dir),
            download_comments=False,
            download_geotags=False,
            save_metadata=False,
            compress_json=False,
            download_video_thumbnails=False,
            quiet=True
        )
    
    def validate_url(self, url: str) -> Tuple[bool, str, str]:
        """
        Validate if URL is from supported platform
        Returns: (is_valid, platform, error_message)
        """
        if not url:
            return False, '', 'URL is required'
        
        # Check YouTube
        if self.YOUTUBE_REGEX.match(url):
            return True, 'youtube', ''
        
        # Check Instagram
        if self.INSTAGRAM_REGEX.match(url):
            return True, 'instagram', ''
        
        return False, '', 'URL must be from YouTube or Instagram'
    
    def get_video_info(self, url: str) -> Dict:
        """Get video metadata without downloading"""
        is_valid, platform, error = self.validate_url(url)
        
        if not is_valid:
            return {'error': error}
        
        try:
            if platform == 'youtube':
                return self._get_youtube_info(url)
            elif platform == 'instagram':
                return self._get_instagram_info(url)
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return {'error': str(e)}
    
    def _get_youtube_info(self, url: str) -> Dict:
        """Get YouTube video information"""
        opts = {**self.yt_dlp_opts, 'skip_download': True}
        
        with yt_dlp.YoutubeDL(opts) as ydl:
            try:
                info = ydl.extract_info(url, download=False)
                
                # Get available formats
                formats = []
                if 'formats' in info:
                    seen_heights = set()
                    for f in info['formats']:
                        # Include formats with both video and audio
                        if f.get('vcodec') not in ['none', None] and f.get('acodec') not in ['none', None]:
                            height = f.get('height', 0)
                            if height > 0 and height not in seen_heights:
                                seen_heights.add(height)
                                formats.append({
                                    'format_id': f.get('format_id'),
                                    'quality': f'{height}p',
                                    'ext': f.get('ext', 'mp4'),
                                    'filesize': f.get('filesize', 0),
                                    'filesize_approx': f.get('filesize_approx', 0)
                                })
                
                # If no formats found, provide default options
                if not formats:
                    formats = [
                        {'format_id': 'best', 'quality': 'Best', 'ext': 'mp4'},
                        {'format_id': '720', 'quality': '720p', 'ext': 'mp4'},
                        {'format_id': '480', 'quality': '480p', 'ext': 'mp4'},
                        {'format_id': '360', 'quality': '360p', 'ext': 'mp4'},
                    ]
                else:
                    # Sort formats by quality
                    formats.sort(key=lambda x: int(x['quality'][:-1]) if x['quality'] != 'Best' else 9999, reverse=True)
                
                return {
                    'platform': 'youtube',
                    'title': info.get('title', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'thumbnail': info.get('thumbnail', ''),
                    'uploader': info.get('uploader', 'Unknown'),
                    'view_count': info.get('view_count', 0),
                    'description': info.get('description', '')[:500],
                    'formats': formats[:5],  # Limit to top 5 qualities
                    'url': url,
                    'video_id': info.get('id', ''),
                    'success': True
                }
            except Exception as e:
                raise Exception(f"Failed to get YouTube video info: {str(e)}")
    
    def _get_instagram_info(self, url: str) -> Dict:
        """Get Instagram post/reel information"""
        try:
            # Extract shortcode from URL
            shortcode_match = re.search(r'/(p|reel|tv)/([\w-]+)', url)
            if not shortcode_match:
                raise Exception("Invalid Instagram URL")
            
            shortcode = shortcode_match.group(2)
            
            # Get post info
            post = instaloader.Post.from_shortcode(self.insta_loader.context, shortcode)
            
            return {
                'platform': 'instagram',
                'title': post.caption[:100] if post.caption else 'Instagram Video',
                'duration': post.video_duration if post.is_video else 0,
                'thumbnail': post.url,
                'uploader': post.owner_username,
                'view_count': post.video_view_count if post.is_video else post.likes,
                'description': post.caption[:500] if post.caption else '',
                'formats': [
                    {'format_id': 'best', 'quality': 'Original', 'ext': 'mp4'}
                ],
                'url': url,
                'video_id': shortcode,
                'is_video': post.is_video,
                'success': True
            }
        except Exception as e:
            raise Exception(f"Failed to get Instagram info: {str(e)}")
    
    def download_video(self, url: str, quality: str = 'best', format: str = 'mp4') -> Dict:
        """
        Download video from URL
        Returns: Dict with download status and file path
        """
        is_valid, platform, error = self.validate_url(url)
        
        if not is_valid:
            return {'success': False, 'error': error}
        
        try:
            if platform == 'youtube':
                return self._download_youtube(url, quality, format)
            elif platform == 'instagram':
                return self._download_instagram(url)
        except Exception as e:
            logger.error(f"Download error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _download_youtube(self, url: str, quality: str, format: str) -> Dict:
        """Download YouTube video"""
        try:
            # Generate unique filename
            file_id = str(uuid.uuid4())
            output_path = self.temp_dir / f'{file_id}.%(ext)s'
            
            opts = {**self.yt_dlp_opts}
            opts['outtmpl'] = str(output_path)
            
            # Remove duplicate format key that might conflict
            if 'format' in opts:
                del opts['format']
            
            # Set quality with fallback options
            if quality != 'best' and quality != 'Best':
                height = quality.replace('p', '')
                # Use more robust format selection with fallbacks
                opts['format'] = f'best[height<={height}]/bestvideo[height<={height}]+bestaudio/best'
            else:
                # Use simpler format for better compatibility
                opts['format'] = 'best[ext=mp4]/best'
            
            # Handle audio-only
            if format == 'mp3':
                opts['format'] = 'bestaudio/best'
                opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            elif format == 'mp4':
                # Ensure mp4 output
                if 'postprocessors' not in opts:
                    opts['postprocessors'] = []
                opts['postprocessors'].append({
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': 'mp4',
                })
            
            # Add additional options for better success rate
            opts.update({
                'http_headers': {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-us,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Referer': 'https://www.youtube.com/'
                },
                'extract_flat': False,
                'force_generic_extractor': False,
            })
            
            # Download with retry logic
            max_retries = 3
            info = None
            for attempt in range(max_retries):
                try:
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        info = ydl.extract_info(url, download=True)
                        break
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise Exception(f"All download attempts failed: {str(e)}")
                    logger.warning(f"Download attempt {attempt + 1} failed: {e}")
                    time.sleep(2)  # Wait before retry
            
            # Check if download was successful
            if not info:
                raise Exception("Failed to download video: No information returned")
            
            # Find downloaded file
            downloaded_file = None
            for ext in ['mp4', 'webm', 'mp3', 'mkv']:
                potential_file = self.temp_dir / f'{file_id}.{ext}'
                if potential_file.exists():
                    downloaded_file = potential_file
                    break
            
            if not downloaded_file:
                raise Exception("Download completed but file not found")
            
            # Get file info
            file_size = downloaded_file.stat().st_size
            
            return {
                'success': True,
                'file_path': str(downloaded_file),
                'file_name': f"{info.get('title', 'video')}.{downloaded_file.suffix[1:]}",
                'file_size': file_size,
                'file_id': file_id,
                'title': info.get('title', 'Unknown'),
                'duration': info.get('duration', 0),
                'format': downloaded_file.suffix[1:],
                'quality': quality
            }
                
        except Exception as e:
            raise Exception(f"YouTube download failed: {str(e)}")
    
    def _download_instagram(self, url: str) -> Dict:
        """Download Instagram video/reel"""
        try:
            # Extract shortcode
            shortcode_match = re.search(r'/(p|reel|tv)/([\w-]+)', url)
            if not shortcode_match:
                raise Exception("Invalid Instagram URL")
            
            shortcode = shortcode_match.group(2)
            file_id = str(uuid.uuid4())
            
            # Download post
            post = instaloader.Post.from_shortcode(self.insta_loader.context, shortcode)
            
            if not post.is_video:
                raise Exception("This Instagram post doesn't contain a video")
            
            # Download video
            target_file = self.temp_dir / f"{file_id}.mp4"
            self.insta_loader.download_post(post, target=self.temp_dir)
            
            # Find downloaded file (Instaloader creates its own naming)
            downloaded_files = list(self.temp_dir.glob(f"*{shortcode}*.mp4"))
            if not downloaded_files:
                raise Exception("Download completed but video file not found")
            
            # Rename to our file_id
            downloaded_file = downloaded_files[0]
            downloaded_file.rename(target_file)
            
            # Clean up other files created by instaloader
            for file in self.temp_dir.glob(f"*{shortcode}*"):
                if file != target_file:
                    file.unlink()
            
            file_size = target_file.stat().st_size
            
            return {
                'success': True,
                'file_path': str(target_file),
                'file_name': f"{post.owner_username}_{shortcode}.mp4",
                'file_size': file_size,
                'file_id': file_id,
                'title': post.caption[:100] if post.caption else 'Instagram Video',
                'duration': post.video_duration if hasattr(post, 'video_duration') else 0,
                'format': 'mp4',
                'quality': 'original'
            }
            
        except Exception as e:
            raise Exception(f"Instagram download failed: {str(e)}")
    
    def clean_old_files(self, max_age_hours: int = 1):
        """Clean up old temporary files"""
        import time
        current_time = time.time()
        
        for file_path in self.temp_dir.iterdir():
            if file_path.is_file():
                file_age_hours = (current_time - file_path.stat().st_mtime) / 3600
                if file_age_hours > max_age_hours:
                    try:
                        file_path.unlink()
                        logger.info(f"Deleted old file: {file_path.name}")
                    except Exception as e:
                        logger.error(f"Failed to delete {file_path.name}: {e}")
    
    def get_download_path(self, file_id: str) -> Optional[Path]:
        """Get the path of a downloaded file by ID"""
        for ext in self.ALLOWED_FORMATS + ['mkv', 'webm']:
            file_path = self.temp_dir / f"{file_id}.{ext}"
            if file_path.exists():
                return file_path
        return None