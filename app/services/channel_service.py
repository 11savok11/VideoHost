"""
Channel service for managing channel operations.

This module provides business logic for channel creation, retrieval,
updates, and video listing.
"""

from typing import Optional, List, Dict, Any
from app import db
from app.models import Channel, Video, User


class ChannelService:
    """Manages channel operations."""
    
    @staticmethod
    def create_channel(author: User, name: str, description: str = None) -> Channel:
        """
        Create a new channel for an author.
        
        Args:
            author: The user who will own the channel
            name: Channel name
            description: Optional channel description
            
        Returns:
            Channel: The created channel
            
        Raises:
            ValueError: If author already has a channel or if name is empty
        """
        if not name or not name.strip():
            raise ValueError("Channel name cannot be empty")
        
        # Check if author already has a channel
        if author.channel:
            raise ValueError("Author already has a channel")
        
        # Mark user as author if not already
        if not author.is_author:
            author.is_author = True
        
        # Create the channel
        channel = Channel(
            author_id=author.id,
            name=name.strip(),
            description=description.strip() if description else None
        )
        
        db.session.add(channel)
        db.session.commit()
        
        return channel
    
    @staticmethod
    def get_channel(channel_id: int) -> Optional[Channel]:
        """
        Retrieve a channel by ID.
        
        Args:
            channel_id: The channel ID to retrieve
            
        Returns:
            Channel or None if not found
        """
        return Channel.query.get(channel_id)
    
    @staticmethod
    def get_channel_by_author(author_id: int) -> Optional[Channel]:
        """
        Retrieve a channel by author ID.
        
        Args:
            author_id: The author's user ID
            
        Returns:
            Channel or None if not found
        """
        return Channel.query.filter_by(author_id=author_id).first()
    
    @staticmethod
    def update_channel(channel_id: int, **kwargs) -> Channel:
        """
        Update channel metadata.
        
        Args:
            channel_id: The channel ID to update
            **kwargs: Fields to update (name, description)
            
        Returns:
            Channel: The updated channel
            
        Raises:
            ValueError: If channel not found or invalid data provided
        """
        channel = Channel.query.get(channel_id)
        if not channel:
            raise ValueError(f"Channel with id {channel_id} not found")
        
        # Update allowed fields
        if 'name' in kwargs:
            name = kwargs['name']
            if not name or not name.strip():
                raise ValueError("Channel name cannot be empty")
            channel.name = name.strip()
        
        if 'description' in kwargs:
            description = kwargs['description']
            channel.description = description.strip() if description else None
        
        db.session.commit()
        
        return channel
    
    @staticmethod
    def get_channel_videos(channel_id: int, status: str = None) -> List[Video]:
        """
        Get all videos for a channel.
        
        Args:
            channel_id: The channel ID
            status: Optional filter by video status ('processing', 'ready', 'failed')
            
        Returns:
            List[Video]: List of videos belonging to the channel
            
        Raises:
            ValueError: If channel not found
        """
        channel = Channel.query.get(channel_id)
        if not channel:
            raise ValueError(f"Channel with id {channel_id} not found")
        
        query = Video.query.filter_by(channel_id=channel_id)
        
        if status:
            query = query.filter_by(status=status)
        
        return query.order_by(Video.created_at.desc()).all()
    
    @staticmethod
    def delete_channel(channel_id: int) -> bool:
        """
        Delete a channel and all associated data.
        
        Args:
            channel_id: The channel ID to delete
            
        Returns:
            bool: True if deleted successfully
            
        Raises:
            ValueError: If channel not found
        """
        channel = Channel.query.get(channel_id)
        if not channel:
            raise ValueError(f"Channel with id {channel_id} not found")
        
        db.session.delete(channel)
        db.session.commit()
        
        return True
    
    @staticmethod
    def to_dict(channel: Channel, include_videos: bool = False) -> Dict[str, Any]:
        """
        Convert a channel to a dictionary representation.
        
        Args:
            channel: The channel to convert
            include_videos: Whether to include video list
            
        Returns:
            dict: Channel data as dictionary
        """
        data = {
            'id': channel.id,
            'author_id': channel.author_id,
            'name': channel.name,
            'description': channel.description,
            'subscriber_count': channel.subscriber_count,
            'created_at': channel.created_at.isoformat()
        }
        
        if include_videos:
            data['videos'] = [
                {
                    'id': video.id,
                    'title': video.title,
                    'description': video.description,
                    'duration': video.duration,
                    'access_level': video.access_level,
                    'status': video.status,
                    'created_at': video.created_at.isoformat()
                }
                for video in channel.videos
            ]
        
        return data
