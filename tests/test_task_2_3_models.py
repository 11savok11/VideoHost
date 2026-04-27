"""
Unit tests for Task 2.3: Subscription and Room models

Tests verify:
1. Subscription model with sponsor flag
2. Room model with participant limit and state fields
3. RoomParticipant model
4. Model relationships and constraints

Requirements: 4.1, 5.1, 6.1, 7.1
"""

import pytest
from datetime import datetime
from app.models import User, Channel, Video, Subscription, Room, RoomParticipant


class TestSubscriptionModel:
    """Test Subscription model functionality."""
    
    def test_subscription_creation(self, db_session):
        """Test creating a basic subscription."""
        # Create user and channel
        user = User(username='subscriber', email='sub@test.com')
        user.set_password('password')
        
        author = User(username='author', email='author@test.com', is_author=True)
        author.set_password('password')
        
        channel = Channel(author=author, name='Test Channel', description='Test')
        
        db_session.session.add_all([user, author, channel])
        db_session.session.commit()
        
        # Create subscription
        subscription = Subscription(user_id=user.id, channel_id=channel.id)
        db_session.session.add(subscription)
        db_session.session.commit()
        
        # Verify
        assert subscription.id is not None
        assert subscription.user_id == user.id
        assert subscription.channel_id == channel.id
        assert subscription.is_sponsor is False  # Default value
        assert subscription.created_at is not None
    
    def test_subscription_sponsor_flag(self, db_session):
        """Test subscription with sponsor flag (Requirement 5.1)."""
        user = User(username='sponsor', email='sponsor@test.com')
        user.set_password('password')
        
        author = User(username='author', email='author@test.com', is_author=True)
        author.set_password('password')
        
        channel = Channel(author=author, name='Test Channel')
        
        db_session.session.add_all([user, author, channel])
        db_session.session.commit()
        
        # Create sponsor subscription
        subscription = Subscription(
            user_id=user.id,
            channel_id=channel.id,
            is_sponsor=True
        )
        db_session.session.add(subscription)
        db_session.session.commit()
        
        # Verify sponsor flag
        assert subscription.is_sponsor is True
    
    def test_subscription_unique_constraint(self, db_session):
        """Test that a user can only subscribe once to a channel."""
        user = User(username='user', email='user@test.com')
        user.set_password('password')
        
        author = User(username='author', email='author@test.com', is_author=True)
        author.set_password('password')
        
        channel = Channel(author=author, name='Test Channel')
        
        db_session.session.add_all([user, author, channel])
        db_session.session.commit()
        
        # Create first subscription
        sub1 = Subscription(user_id=user.id, channel_id=channel.id)
        db_session.session.add(sub1)
        db_session.session.commit()
        
        # Try to create duplicate subscription
        sub2 = Subscription(user_id=user.id, channel_id=channel.id)
        db_session.session.add(sub2)
        
        with pytest.raises(Exception):  # Should raise IntegrityError
            db_session.session.commit()
        
        db_session.session.rollback()
    
    def test_subscription_relationships(self, db_session):
        """Test subscription relationships to user and channel."""
        user = User(username='user', email='user@test.com')
        user.set_password('password')
        
        author = User(username='author', email='author@test.com', is_author=True)
        author.set_password('password')
        
        channel = Channel(author=author, name='Test Channel')
        
        db_session.session.add_all([user, author, channel])
        db_session.session.commit()
        
        subscription = Subscription(user_id=user.id, channel_id=channel.id)
        db_session.session.add(subscription)
        db_session.session.commit()
        
        # Verify relationships via backref
        assert subscription in user.subscriptions
        assert subscription in channel.subscriptions


class TestRoomModel:
    """Test Room model functionality."""
    
    def test_room_creation(self, db_session):
        """Test creating a basic room (Requirement 6.1)."""
        # Create owner and video
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        
        video = Video(
            channel=channel,
            title='Test Video',
            file_path='/path/to/video.mp4',
            duration=120
        )
        
        db_session.session.add_all([owner, channel, video])
        db_session.session.commit()
        
        # Create room
        room = Room(owner_id=owner.id, video_id=video.id)
        db_session.session.add(room)
        db_session.session.commit()
        
        # Verify
        assert room.id is not None
        assert room.owner_id == owner.id
        assert room.video_id == video.id
        assert room.created_at is not None
    
    def test_room_participant_limit(self, db_session):
        """Test room participant limit field (Requirement 7.1)."""
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        
        db_session.session.add_all([owner, channel, video])
        db_session.session.commit()
        
        # Create room with default limit
        room = Room(owner_id=owner.id, video_id=video.id)
        db_session.session.add(room)
        db_session.session.commit()
        
        # Verify default limit is 10 (for non-sponsors)
        assert room.max_participants == 10
        
        # Create room with custom limit (for sponsors)
        room2 = Room(owner_id=owner.id, video_id=video.id, max_participants=999999)
        db_session.session.add(room2)
        db_session.session.commit()
        
        assert room2.max_participants == 999999
    
    def test_room_state_fields(self, db_session):
        """Test room state fields (is_active, current_position, is_playing)."""
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        
        db_session.session.add_all([owner, channel, video])
        db_session.session.commit()
        
        # Create room
        room = Room(owner_id=owner.id, video_id=video.id)
        db_session.session.add(room)
        db_session.session.commit()
        
        # Verify default state
        assert room.is_active is True
        assert room.current_position == 0
        assert room.is_playing is False
        
        # Update state
        room.is_playing = True
        room.current_position = 30
        db_session.session.commit()
        
        # Verify updates
        assert room.is_playing is True
        assert room.current_position == 30
    
    def test_room_message_delay(self, db_session):
        """Test room message delay field."""
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        
        db_session.session.add_all([owner, channel, video])
        db_session.session.commit()
        
        # Create room with message delay
        room = Room(owner_id=owner.id, video_id=video.id, message_delay=5)
        db_session.session.add(room)
        db_session.session.commit()
        
        assert room.message_delay == 5
    
    def test_room_relationships(self, db_session):
        """Test room relationships."""
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        
        db_session.session.add_all([owner, channel, video])
        db_session.session.commit()
        
        room = Room(owner_id=owner.id, video_id=video.id)
        db_session.session.add(room)
        db_session.session.commit()
        
        # Verify relationships via backref
        assert room in owner.owned_rooms
        assert room in video.rooms
        
        # Verify child relationships exist
        assert hasattr(room, 'participants')
        assert hasattr(room, 'invitations')
        assert hasattr(room, 'messages')


class TestRoomParticipantModel:
    """Test RoomParticipant model functionality."""
    
    def test_room_participant_creation(self, db_session):
        """Test creating a room participant."""
        # Create owner, participant, and room
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        participant = User(username='participant', email='participant@test.com')
        participant.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        room = Room(owner_id=owner.id, video_id=video.id)
        
        db_session.session.add_all([owner, participant, channel, video, room])
        db_session.session.commit()
        
        # Add participant to room
        room_participant = RoomParticipant(room_id=room.id, user_id=participant.id)
        db_session.session.add(room_participant)
        db_session.session.commit()
        
        # Verify
        assert room_participant.id is not None
        assert room_participant.room_id == room.id
        assert room_participant.user_id == participant.id
        assert room_participant.joined_at is not None
        assert room_participant.last_message_at is None  # Default
    
    def test_room_participant_last_message_tracking(self, db_session):
        """Test tracking last message timestamp."""
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        participant = User(username='participant', email='participant@test.com')
        participant.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        room = Room(owner_id=owner.id, video_id=video.id)
        
        db_session.session.add_all([owner, participant, channel, video, room])
        db_session.session.commit()
        
        room_participant = RoomParticipant(room_id=room.id, user_id=participant.id)
        db_session.session.add(room_participant)
        db_session.session.commit()
        
        # Update last message time
        now = datetime.utcnow()
        room_participant.last_message_at = now
        db_session.session.commit()
        
        # Verify
        assert room_participant.last_message_at is not None
        assert room_participant.last_message_at == now
    
    def test_room_participant_unique_constraint(self, db_session):
        """Test that a user can only join a room once."""
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        participant = User(username='participant', email='participant@test.com')
        participant.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        room = Room(owner_id=owner.id, video_id=video.id)
        
        db_session.session.add_all([owner, participant, channel, video, room])
        db_session.session.commit()
        
        # Add participant once
        rp1 = RoomParticipant(room_id=room.id, user_id=participant.id)
        db_session.session.add(rp1)
        db_session.session.commit()
        
        # Try to add same participant again
        rp2 = RoomParticipant(room_id=room.id, user_id=participant.id)
        db_session.session.add(rp2)
        
        with pytest.raises(Exception):  # Should raise IntegrityError
            db_session.session.commit()
        
        db_session.session.rollback()
    
    def test_room_participant_relationship(self, db_session):
        """Test room participant relationship to room."""
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        participant = User(username='participant', email='participant@test.com')
        participant.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        room = Room(owner_id=owner.id, video_id=video.id)
        
        db_session.session.add_all([owner, participant, channel, video, room])
        db_session.session.commit()
        
        room_participant = RoomParticipant(room_id=room.id, user_id=participant.id)
        db_session.session.add(room_participant)
        db_session.session.commit()
        
        # Verify relationship via backref
        assert room_participant in room.participants


class TestCascadeDeletes:
    """Test cascade delete behavior for new models."""
    
    def test_delete_user_deletes_subscriptions(self, db_session):
        """Test that deleting a user deletes their subscriptions."""
        user = User(username='user', email='user@test.com')
        user.set_password('password')
        
        author = User(username='author', email='author@test.com', is_author=True)
        author.set_password('password')
        
        channel = Channel(author=author, name='Test Channel')
        
        db_session.session.add_all([user, author, channel])
        db_session.session.commit()
        
        subscription = Subscription(user_id=user.id, channel_id=channel.id)
        db_session.session.add(subscription)
        db_session.session.commit()
        
        sub_id = subscription.id
        
        # Delete user
        db_session.session.delete(user)
        db_session.session.commit()
        
        # Verify subscription is deleted
        assert Subscription.query.get(sub_id) is None
    
    def test_delete_channel_deletes_subscriptions(self, db_session):
        """Test that deleting a channel deletes its subscriptions."""
        user = User(username='user', email='user@test.com')
        user.set_password('password')
        
        author = User(username='author', email='author@test.com', is_author=True)
        author.set_password('password')
        
        channel = Channel(author=author, name='Test Channel')
        
        db_session.session.add_all([user, author, channel])
        db_session.session.commit()
        
        subscription = Subscription(user_id=user.id, channel_id=channel.id)
        db_session.session.add(subscription)
        db_session.session.commit()
        
        sub_id = subscription.id
        
        # Delete channel
        db_session.session.delete(channel)
        db_session.session.commit()
        
        # Verify subscription is deleted
        assert Subscription.query.get(sub_id) is None
    
    def test_delete_room_deletes_participants(self, db_session):
        """Test that deleting a room deletes its participants."""
        owner = User(username='owner', email='owner@test.com', is_author=True)
        owner.set_password('password')
        
        participant = User(username='participant', email='participant@test.com')
        participant.set_password('password')
        
        channel = Channel(author=owner, name='Test Channel')
        video = Video(channel=channel, title='Test Video', file_path='/path/to/video.mp4', duration=120)
        room = Room(owner_id=owner.id, video_id=video.id)
        
        db_session.session.add_all([owner, participant, channel, video, room])
        db_session.session.commit()
        
        room_participant = RoomParticipant(room_id=room.id, user_id=participant.id)
        db_session.session.add(room_participant)
        db_session.session.commit()
        
        rp_id = room_participant.id
        
        # Delete room
        db_session.session.delete(room)
        db_session.session.commit()
        
        # Verify participant record is deleted
        assert RoomParticipant.query.get(rp_id) is None
