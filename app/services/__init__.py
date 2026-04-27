"""
Business logic services for the video hosting platform.

Services will be implemented in subsequent tasks:
- AuthService: User authentication and session management
- ChannelService: Channel management operations
- VideoService: Video upload, retrieval, and management
- SubscriptionService: Subscription and sponsor management
- RoomService: Co-viewing room operations
- InvitationService: Room invitation management
- ChatService: Chat message handling
- AdService: Advertisement management
- PlaybackSyncService: Synchronized playback control
- NotificationService: Notification delivery
- VideoProcessor: Video processing and transcoding
"""

from app.services.auth_service import AuthService
from app.services.channel_service import ChannelService
from app.services.video_service import VideoService
from app.services.subscription_service import SubscriptionService

__all__ = ['AuthService', 'ChannelService', 'VideoService', 'SubscriptionService']
