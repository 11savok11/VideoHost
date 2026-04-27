"""
Database models for the video hosting platform.

This module contains all SQLAlchemy models for the application.
"""

from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db


class User(UserMixin, db.Model):
    """
    Represents a platform user.
    
    Attributes:
        id: Unique user identifier
        username: Unique username
        email: Unique email address
        password_hash: Hashed password (never store plain text)
        is_author: Whether the user is a content creator
        created_at: Account creation timestamp
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_author = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    channel = db.relationship('Channel', backref='author', uselist=False, cascade='all, delete-orphan')
    subscriptions = db.relationship('Subscription', backref='user', cascade='all, delete-orphan')
    owned_rooms = db.relationship('Room', backref='owner', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """
        Hash and store a new password.
        
        Args:
            password: Plain text password to hash
        """
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """
        Verify a password against the stored hash.
        
        Args:
            password: Plain text password to verify
            
        Returns:
            bool: True if password matches, False otherwise
        """
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Channel(db.Model):
    """
    Represents a content creator's channel.
    
    Attributes:
        id: Unique channel identifier
        author_id: Foreign key to the user who owns this channel
        name: Channel name
        description: Channel description
        created_at: Channel creation timestamp
    """
    __tablename__ = 'channels'
    
    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    videos = db.relationship('Video', backref='channel', cascade='all, delete-orphan')
    subscriptions = db.relationship('Subscription', backref='channel', cascade='all, delete-orphan')
    
    @property
    def subscriber_count(self):
        """
        Get the number of subscribers for this channel.
        
        Returns:
            int: Number of subscribers
        """
        return len(self.subscriptions)
    
    def __repr__(self):
        return f'<Channel {self.name}>'


class Video(db.Model):
    """
    Represents a video.
    
    Attributes:
        id: Unique video identifier
        channel_id: Foreign key to the channel that owns this video
        title: Video title
        description: Video description
        file_path: Path to the video file on disk
        duration: Video duration in seconds
        access_level: Access control level ('public', 'subscriber', 'sponsor')
        has_ads: Whether the video has advertisements
        status: Processing status ('processing', 'ready', 'failed')
        created_at: Video creation timestamp
    """
    __tablename__ = 'videos'
    
    id = db.Column(db.Integer, primary_key=True)
    channel_id = db.Column(db.Integer, db.ForeignKey('channels.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    file_path = db.Column(db.String(500), nullable=False)
    duration = db.Column(db.Integer, nullable=False)  # in seconds
    access_level = db.Column(db.String(20), default='public', nullable=False)
    has_ads = db.Column(db.Boolean, default=True, nullable=False)
    status = db.Column(db.String(20), default='processing', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    rooms = db.relationship('Room', backref='video', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Video {self.title}>'


class Subscription(db.Model):
    """
    Represents a channel subscription.
    
    Attributes:
        id: Unique subscription identifier
        user_id: Foreign key to the subscribing user
        channel_id: Foreign key to the subscribed channel
        is_sponsor: Whether this is a sponsor-level subscription
        created_at: Subscription creation timestamp
    """
    __tablename__ = 'subscriptions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    channel_id = db.Column(db.Integer, db.ForeignKey('channels.id'), nullable=False, index=True)
    is_sponsor = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'channel_id', name='unique_user_channel'),)
    
    def __repr__(self):
        return f'<Subscription user_id={self.user_id} channel_id={self.channel_id}>'


class Room(db.Model):
    """
    Represents a co-viewing room.
    
    Attributes:
        id: Unique room identifier
        owner_id: Foreign key to the user who owns this room
        video_id: Foreign key to the video being watched
        max_participants: Maximum number of participants allowed
        message_delay: Minimum seconds between chat messages
        is_active: Whether the room is currently active
        current_position: Current video playback position in seconds
        is_playing: Whether the video is currently playing
        created_at: Room creation timestamp
    """
    __tablename__ = 'rooms'
    
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    video_id = db.Column(db.Integer, db.ForeignKey('videos.id'), nullable=False, index=True)
    max_participants = db.Column(db.Integer, default=10, nullable=False)
    message_delay = db.Column(db.Integer, default=0, nullable=False)  # in seconds
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    current_position = db.Column(db.Integer, default=0, nullable=False)  # in seconds
    is_playing = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    participants = db.relationship('RoomParticipant', backref='room', cascade='all, delete-orphan')
    invitations = db.relationship('RoomInvitation', backref='room', cascade='all, delete-orphan')
    messages = db.relationship('ChatMessage', backref='room', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Room {self.id}>'


class RoomParticipant(db.Model):
    """
    Represents a user participating in a room.
    
    Attributes:
        id: Unique participant record identifier
        room_id: Foreign key to the room
        user_id: Foreign key to the user
        joined_at: Timestamp when the user joined
        last_message_at: Timestamp of the user's last chat message
    """
    __tablename__ = 'room_participants'
    
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_message_at = db.Column(db.DateTime)
    
    __table_args__ = (db.UniqueConstraint('room_id', 'user_id', name='unique_room_user'),)
    
    def __repr__(self):
        return f'<RoomParticipant room_id={self.room_id} user_id={self.user_id}>'


class RoomInvitation(db.Model):
    """
    Represents a room invitation.
    
    Attributes:
        id: Unique invitation identifier
        room_id: Foreign key to the room
        sender_id: Foreign key to the user who sent the invitation
        recipient_id: Foreign key to the user who received the invitation
        status: Invitation status ('pending', 'accepted', 'declined')
        created_at: Invitation creation timestamp
    """
    __tablename__ = 'room_invitations'
    
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    status = db.Column(db.String(20), default='pending', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<RoomInvitation {self.id} status={self.status}>'


class ChatMessage(db.Model):
    """
    Represents a chat message in a room.
    
    Attributes:
        id: Unique message identifier
        room_id: Foreign key to the room
        user_id: Foreign key to the user who sent the message
        content: Message content
        timestamp: Message timestamp
    """
    __tablename__ = 'chat_messages'
    
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<ChatMessage {self.id}>'


class Advertisement(db.Model):
    """
    Represents an advertisement.
    
    Attributes:
        id: Unique advertisement identifier
        title: Advertisement title
        video_url: URL to the advertisement video
        duration: Advertisement duration in seconds
        target_category: Target category for the advertisement
    """
    __tablename__ = 'advertisements'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    video_url = db.Column(db.String(500), nullable=False)
    duration = db.Column(db.Integer, nullable=False)  # in seconds
    target_category = db.Column(db.String(50))
    
    def __repr__(self):
        return f'<Advertisement {self.title}>'


class Notification(db.Model):
    """
    Represents a user notification.
    
    Attributes:
        id: Unique notification identifier
        user_id: Foreign key to the user
        type: Notification type ('video_upload', 'room_invitation', 'kicked')
        content: Notification content
        is_read: Whether the notification has been read
        created_at: Notification creation timestamp
    """
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    type = db.Column(db.String(50), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<Notification {self.id} type={self.type}>'
