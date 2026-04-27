"""
Video service for managing video operations.

This module provides business logic for video upload, retrieval,
deletion, access control, and streaming URL generation.
"""

import os
import uuid
from typing import Optional, List, Dict, Any
from werkzeug.utils import secure_filename
from flask import current_app
from app import db
from app.models import Video, Channel, User, Subscription


class VideoService:
    """Manages video operations."""
    
    ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm'}
    
    @staticmethod
    def _allowed_file(filename: str) -> bool:
        """Check if file extension is allowed."""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in VideoService.ALLOWED_EXTENSIONS
    
    @staticmethod
    def upload_video(channel: Channel, file, metadata: dict) -> Video:
        """
        Upload and process a new video.
        
        Args:
            channel: The channel to upload the video to
            file: The video file object (werkzeug FileStorage)
            metadata: Video metadata (title, description, access_level, has_ads, duration)
            
        Returns:
            Video: The created video record
            
        Raises:
            ValueError: If validation fails or file is invalid
        """
        # Validate metadata
        title = metadata.get('title', '').strip()
        if not title:
            raise ValueError("Video title is required")
        
        if len(title) > 200:
            raise ValueError("Video title must be 200 characters or less")
        
        description = metadata.get('description', '').strip() if metadata.get('description') else None
        
        # Validate duration
        duration = metadata.get('duration')
        if duration is None:
            raise ValueError("Video duration is required")
        
        try:
            duration = int(duration)
            if duration <= 0:
                raise ValueError("Video duration must be positive")
        except (TypeError, ValueError):
            raise ValueError("Video duration must be a positive integer")
        
        # Validate access level
        access_level = metadata.get('access_level', 'public')
        if access_level not in ['public', 'subscriber', 'sponsor']:
            raise ValueError("Access level must be 'public', 'subscriber', or 'sponsor'")
        
        # Validate has_ads
        has_ads = metadata.get('has_ads', True)
        if not isinstance(has_ads, bool):
            has_ads = str(has_ads).lower() in ['true', '1', 'yes']
        
        # Validate file
        if not file or not file.filename:
            raise ValueError("Video file is required")
        
        if not VideoService._allowed_file(file.filename):
            raise ValueError(f"File type not allowed. Allowed types: {', '.join(VideoService.ALLOWED_EXTENSIONS)}")
        
        # Generate unique filename
        file_ext = file.filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}.{file_ext}"
        
        # Save file
        upload_folder = current_app.config['UPLOAD_FOLDER']
        file_path = os.path.join(upload_folder, unique_filename)
        
        try:
            file.save(file_path)
        except Exception as e:
            raise ValueError(f"Failed to save video file: {str(e)}")
        
        # Create video record
        video = Video(
            channel_id=channel.id,
            title=title,
            description=description,
            file_path=file_path,
            duration=duration,
            access_level=access_level,
            has_ads=has_ads,
            status='ready'  # For MVP, skip processing
        )
        
        db.session.add(video)
        db.session.commit()
        
        return video
    
    @staticmethod
    def get_video(video_id: int) -> Optional[Video]:
        """
        Retrieve a video by ID.
        
        Args:
            video_id: The video ID to retrieve
            
        Returns:
            Video or None if not found
        """
        return Video.query.get(video_id)
    
    @staticmethod
    def delete_video(video_id: int) -> bool:
        """
        Remove video and associated data.
        
        Args:
            video_id: The video ID to delete
            
        Returns:
            bool: True if deleted successfully
            
        Raises:
            ValueError: If video not found
        """
        video = Video.query.get(video_id)
        if not video:
            raise ValueError(f"Video with id {video_id} not found")
        
        # Delete file from disk
        if os.path.exists(video.file_path):
            try:
                os.remove(video.file_path)
            except Exception as e:
                current_app.logger.warning(f"Failed to delete video file {video.file_path}: {str(e)}")
        
        # Delete database record
        db.session.delete(video)
        db.session.commit()
        
        return True
    
    @staticmethod
    def check_access(video: Video, user: Optional[User]) -> bool:
        """
        Verify user has permission to view video.
        
        Args:
            video: The video to check access for
            user: The user requesting access (None for anonymous)
            
        Returns:
            bool: True if user has access, False otherwise
        """
        # Public videos are accessible to everyone
        if video.access_level == 'public':
            return True
        
        # Non-public videos require authentication
        if not user:
            return False
        
        # Channel owner always has access
        if video.channel.author_id == user.id:
            return True
        
        # Check subscription status
        subscription = Subscription.query.filter_by(
            user_id=user.id,
            channel_id=video.channel_id
        ).first()
        
        if not subscription:
            return False
        
        # Subscriber-level videos require any subscription
        if video.access_level == 'subscriber':
            return True
        
        # Sponsor-level videos require sponsor subscription
        if video.access_level == 'sponsor':
            return subscription.is_sponsor
        
        return False
    
    @staticmethod
    def should_show_ads(video: Video, user: Optional[User]) -> bool:
        """
        Determine if advertisements should be shown for this video.
        
        Args:
            video: The video being watched
            user: The user watching (None for anonymous)
            
        Returns:
            bool: True if ads should be shown, False otherwise
            
        Logic:
            - No ads if video.has_ads is False
            - No ads if user is channel owner
            - No ads if user is a sponsor of the channel
            - No ads if video is subscriber/sponsor-only (premium content)
            - Show ads for public videos to non-sponsors
        """
        # Video explicitly has no ads
        if not video.has_ads:
            return False
        
        # Subscriber/sponsor-only videos don't show ads (premium content)
        if video.access_level in ['subscriber', 'sponsor']:
            return False
        
        # No user (anonymous) - show ads
        if not user:
            return True
        
        # Channel owner never sees ads on their own videos
        if video.channel.author_id == user.id:
            return False
        
        # Check if user is a sponsor of this channel
        subscription = Subscription.query.filter_by(
            user_id=user.id,
            channel_id=video.channel_id
        ).first()
        
        # Sponsors don't see ads
        if subscription and subscription.is_sponsor:
            return False
        
        # Regular users and non-sponsors see ads
        return True
    
    @staticmethod
    def get_access_info(video: Video, user: Optional[User]) -> Dict[str, Any]:
        """
        Get comprehensive access information for a video.
        
        Args:
            video: The video to check
            user: The user requesting info (None for anonymous)
            
        Returns:
            dict: Access information including:
                - has_access: bool
                - show_ads: bool
                - access_level: str
                - reason: str (if no access)
                - is_sponsor: bool
                - is_subscriber: bool
        """
        has_access = VideoService.check_access(video, user)
        show_ads = VideoService.should_show_ads(video, user) if has_access else False
        
        is_sponsor = False
        is_subscriber = False
        reason = None
        
        if user:
            subscription = Subscription.query.filter_by(
                user_id=user.id,
                channel_id=video.channel_id
            ).first()
            
            if subscription:
                is_subscriber = True
                is_sponsor = subscription.is_sponsor
        
        if not has_access:
            if video.access_level == 'subscriber':
                reason = 'Это видео доступно только подписчикам канала'
            elif video.access_level == 'sponsor':
                reason = 'Это видео доступно только спонсорам канала'
            elif not user:
                reason = 'Войдите, чтобы посмотреть это видео'
        
        return {
            'has_access': has_access,
            'show_ads': show_ads,
            'access_level': video.access_level,
            'reason': reason,
            'is_sponsor': is_sponsor,
            'is_subscriber': is_subscriber
        }
    
    @staticmethod
    def get_stream_url(video: Video) -> str:
        """
        Generate streaming URL for video.
        
        Args:
            video: The video to generate URL for
            
        Returns:
            str: Streaming URL
            
        Raises:
            ValueError: If video is not ready for streaming
        """
        if video.status != 'ready':
            raise ValueError(f"Video is not ready for streaming (status: {video.status})")
        
        # For MVP, return a simple file URL
        # In production, this would return a CDN URL or streaming service URL
        filename = os.path.basename(video.file_path)
        return f"/videos/{filename}"
    
    @staticmethod
    def get_videos_by_channel(channel_id: int, status: str = None) -> List[Video]:
        """
        Get all videos for a channel.
        
        Args:
            channel_id: The channel ID
            status: Optional filter by video status
            
        Returns:
            List[Video]: List of videos
        """
        query = Video.query.filter_by(channel_id=channel_id)
        
        if status:
            query = query.filter_by(status=status)
        
        return query.order_by(Video.created_at.desc()).all()
    
    @staticmethod
    def to_dict(video: Video, include_stream_url: bool = False) -> Dict[str, Any]:
        """
        Convert a video to a dictionary representation.
        
        Args:
            video: The video to convert
            include_stream_url: Whether to include streaming URL
            
        Returns:
            dict: Video data as dictionary
        """
        data = {
            'id': video.id,
            'channel_id': video.channel_id,
            'title': video.title,
            'description': video.description,
            'duration': video.duration,
            'access_level': video.access_level,
            'has_ads': video.has_ads,
            'status': video.status,
            'created_at': video.created_at.isoformat()
        }
        
        if include_stream_url and video.status == 'ready':
            try:
                data['stream_url'] = VideoService.get_stream_url(video)
            except ValueError:
                pass
        
        return data
