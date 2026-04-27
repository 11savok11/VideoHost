"""
Unit tests for database models.

Tests the User, Channel, and Video models to ensure they work correctly
with proper relationships, constraints, and methods.
"""

import pytest
from datetime import datetime
from app.models import User, Channel, Video, Subscription, Room


class TestUserModel:
    """Tests for the User model."""
    
    def test_user_creation(self, db_session):
        """Test creating a user with basic attributes."""
        user = User(
            username='testuser',
            email='test@example.com',
            is_author=False
        )
        user.set_password('password123')
        
        db_session.session.add(user)
        db_session.session.commit()
        
        assert user.id is not None
        assert user.username == 'testuser'
        assert user.email == 'test@example.com'
        assert user.is_author is False
        assert user.created_at is not None
        assert isinstance(user.created_at, datetime)
    
    def test_password_hashing(self, db_session):
        """Test that passwords are hashed and can be verified."""
        user = User(username='testuser', email='test@example.com')
        user.set_password('mypassword')
        
        db_session.session.add(user)
        db_session.session.commit()
        
        # Password should be hashed, not stored as plain text
        assert user.password_hash != 'mypassword'
        
        # Should be able to verify correct password
        assert user.check_password('mypassword') is True
        
        # Should reject incorrect password
        assert user.check_password('wrongpassword') is False
    
    def test_unique_username(self, db_session):
        """Test that usernames must be unique."""
        user1 = User(username='testuser', email='test1@example.com')
        user1.set_password('password')
        db_session.session.add(user1)
        db_session.session.commit()
        
        user2 = User(username='testuser', email='test2@example.com')
        user2.set_password('password')
        db_session.session.add(user2)
        
        with pytest.raises(Exception):  # Should raise IntegrityError
            db_session.session.commit()
    
    def test_unique_email(self, db_session):
        """Test that emails must be unique."""
        user1 = User(username='user1', email='test@example.com')
        user1.set_password('password')
        db_session.session.add(user1)
        db_session.session.commit()
        
        user2 = User(username='user2', email='test@example.com')
        user2.set_password('password')
        db_session.session.add(user2)
        
        with pytest.raises(Exception):  # Should raise IntegrityError
            db_session.session.commit()


class TestChannelModel:
    """Tests for the Channel model."""
    
    def test_channel_creation(self, db_session):
        """Test creating a channel for an author."""
        user = User(username='author', email='author@example.com', is_author=True)
        user.set_password('password')
        db_session.session.add(user)
        db_session.session.commit()
        
        channel = Channel(
            author_id=user.id,
            name='My Channel',
            description='This is my channel'
        )
        db_session.session.add(channel)
        db_session.session.commit()
        
        assert channel.id is not None
        assert channel.author_id == user.id
        assert channel.name == 'My Channel'
        assert channel.description == 'This is my channel'
        assert channel.created_at is not None
    
    def test_channel_author_relationship(self, db_session):
        """Test the relationship between channel and author."""
        user = User(username='author', email='author@example.com', is_author=True)
        user.set_password('password')
        db_session.session.add(user)
        db_session.session.commit()
        
        channel = Channel(author_id=user.id, name='My Channel')
        db_session.session.add(channel)
        db_session.session.commit()
        
        # Test relationship from channel to user
        assert channel.author.id == user.id
        assert channel.author.username == 'author'
        
        # Test relationship from user to channel
        assert user.channel.id == channel.id
        assert user.channel.name == 'My Channel'
    
    def test_subscriber_count(self, db_session):
        """Test the subscriber_count property."""
        author = User(username='author', email='author@example.com', is_author=True)
        author.set_password('password')
        db_session.session.add(author)
        db_session.session.commit()
        
        channel = Channel(author_id=author.id, name='My Channel')
        db_session.session.add(channel)
        db_session.session.commit()
        
        # Initially no subscribers
        assert channel.subscriber_count == 0
        
        # Add a subscriber
        subscriber = User(username='subscriber', email='sub@example.com')
        subscriber.set_password('password')
        db_session.session.add(subscriber)
        db_session.session.commit()
        
        subscription = Subscription(user_id=subscriber.id, channel_id=channel.id)
        db_session.session.add(subscription)
        db_session.session.commit()
        
        # Should have 1 subscriber
        db_session.session.refresh(channel)
        assert channel.subscriber_count == 1


class TestVideoModel:
    """Tests for the Video model."""
    
    def test_video_creation(self, db_session):
        """Test creating a video with all attributes."""
        user = User(username='author', email='author@example.com', is_author=True)
        user.set_password('password')
        db_session.session.add(user)
        db_session.session.commit()
        
        channel = Channel(author_id=user.id, name='My Channel')
        db_session.session.add(channel)
        db_session.session.commit()
        
        video = Video(
            channel_id=channel.id,
            title='My Video',
            description='Video description',
            file_path='/uploads/videos/video.mp4',
            duration=300,
            access_level='public',
            has_ads=True,
            status='processing'
        )
        db_session.session.add(video)
        db_session.session.commit()
        
        assert video.id is not None
        assert video.channel_id == channel.id
        assert video.title == 'My Video'
        assert video.description == 'Video description'
        assert video.file_path == '/uploads/videos/video.mp4'
        assert video.duration == 300
        assert video.access_level == 'public'
        assert video.has_ads is True
        assert video.status == 'processing'
        assert video.created_at is not None
    
    def test_video_default_values(self, db_session):
        """Test that video default values are set correctly."""
        user = User(username='author', email='author@example.com', is_author=True)
        user.set_password('password')
        db_session.session.add(user)
        db_session.session.commit()
        
        channel = Channel(author_id=user.id, name='My Channel')
        db_session.session.add(channel)
        db_session.session.commit()
        
        video = Video(
            channel_id=channel.id,
            title='My Video',
            file_path='/uploads/videos/video.mp4',
            duration=300
        )
        db_session.session.add(video)
        db_session.session.commit()
        
        # Check default values
        assert video.access_level == 'public'
        assert video.has_ads is True
        assert video.status == 'processing'
    
    def test_video_channel_relationship(self, db_session):
        """Test the relationship between video and channel."""
        user = User(username='author', email='author@example.com', is_author=True)
        user.set_password('password')
        db_session.session.add(user)
        db_session.session.commit()
        
        channel = Channel(author_id=user.id, name='My Channel')
        db_session.session.add(channel)
        db_session.session.commit()
        
        video = Video(
            channel_id=channel.id,
            title='My Video',
            file_path='/uploads/videos/video.mp4',
            duration=300
        )
        db_session.session.add(video)
        db_session.session.commit()
        
        # Test relationship from video to channel
        assert video.channel.id == channel.id
        assert video.channel.name == 'My Channel'
        
        # Test relationship from channel to videos
        assert len(channel.videos) == 1
        assert channel.videos[0].id == video.id
        assert channel.videos[0].title == 'My Video'
    
    def test_video_access_levels(self, db_session):
        """Test different video access levels."""
        user = User(username='author', email='author@example.com', is_author=True)
        user.set_password('password')
        db_session.session.add(user)
        db_session.session.commit()
        
        channel = Channel(author_id=user.id, name='My Channel')
        db_session.session.add(channel)
        db_session.session.commit()
        
        # Test public video
        public_video = Video(
            channel_id=channel.id,
            title='Public Video',
            file_path='/uploads/videos/public.mp4',
            duration=300,
            access_level='public'
        )
        db_session.session.add(public_video)
        
        # Test subscriber video
        subscriber_video = Video(
            channel_id=channel.id,
            title='Subscriber Video',
            file_path='/uploads/videos/subscriber.mp4',
            duration=300,
            access_level='subscriber'
        )
        db_session.session.add(subscriber_video)
        
        # Test sponsor video
        sponsor_video = Video(
            channel_id=channel.id,
            title='Sponsor Video',
            file_path='/uploads/videos/sponsor.mp4',
            duration=300,
            access_level='sponsor'
        )
        db_session.session.add(sponsor_video)
        
        db_session.session.commit()
        
        assert public_video.access_level == 'public'
        assert subscriber_video.access_level == 'subscriber'
        assert sponsor_video.access_level == 'sponsor'


class TestCascadeDeletes:
    """Tests for cascade delete behavior."""
    
    def test_delete_user_deletes_channel(self, db_session):
        """Test that deleting a user deletes their channel."""
        user = User(username='author', email='author@example.com', is_author=True)
        user.set_password('password')
        db_session.session.add(user)
        db_session.session.commit()
        
        channel = Channel(author_id=user.id, name='My Channel')
        db_session.session.add(channel)
        db_session.session.commit()
        
        channel_id = channel.id
        
        # Delete user
        db_session.session.delete(user)
        db_session.session.commit()
        
        # Channel should be deleted
        deleted_channel = db_session.session.get(Channel, channel_id)
        assert deleted_channel is None
    
    def test_delete_channel_deletes_videos(self, db_session):
        """Test that deleting a channel deletes its videos."""
        user = User(username='author', email='author@example.com', is_author=True)
        user.set_password('password')
        db_session.session.add(user)
        db_session.session.commit()
        
        channel = Channel(author_id=user.id, name='My Channel')
        db_session.session.add(channel)
        db_session.session.commit()
        
        video = Video(
            channel_id=channel.id,
            title='My Video',
            file_path='/uploads/videos/video.mp4',
            duration=300
        )
        db_session.session.add(video)
        db_session.session.commit()
        
        video_id = video.id
        
        # Delete channel
        db_session.session.delete(channel)
        db_session.session.commit()
        
        # Video should be deleted
        deleted_video = db_session.session.get(Video, video_id)
        assert deleted_video is None
