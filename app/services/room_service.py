"""
Room service for managing co-viewing rooms.

This module provides business logic for room creation, joining,
leaving, invitations, and participant management.
"""

from typing import Optional, List, Dict, Any
from app import db
from app.models import Room, RoomParticipant, RoomInvitation, User, Video, Subscription


class RoomService:
    """Manages room operations."""
    
    @staticmethod
    def create_room(host_id: int, video_id: int, max_participants: Optional[int] = None) -> Room:
        """
        Create a new viewing room.
        
        Args:
            host_id: The user creating the room
            video_id: The video to watch
            max_participants: Maximum number of participants (None = unlimited)
            
        Returns:
            Room: The created room
            
        Raises:
            ValueError: If video not found or invalid data
        """
        # Validate video exists
        video = Video.query.get(video_id)
        if not video:
            raise ValueError(f"Video with id {video_id} not found")
        
        # Check if user has subscription to channel (for unlimited participants)
        user = User.query.get(host_id)
        if max_participants is None:
            # Check if user is subscribed to the video's channel
            subscription = Subscription.query.filter_by(
                user_id=host_id,
                channel_id=video.channel_id
            ).first()
            
            if subscription:
                max_participants = None  # Unlimited
            else:
                max_participants = 10  # Default limit for non-subscribers
        
        # Create room
        room = Room(
            owner_id=host_id,
            video_id=video_id,
            max_participants=max_participants
        )
        
        db.session.add(room)
        db.session.commit()
        
        # Host automatically joins the room
        RoomService.join_room(room.id, host_id)
        
        return room
    
    @staticmethod
    def get_room(room_id: int) -> Room:
        """
        Get room by ID.
        
        Args:
            room_id: The room ID
            
        Returns:
            Room: The room
            
        Raises:
            ValueError: If room not found
        """
        room = Room.query.get(room_id)
        if not room:
            raise ValueError(f"Room with id {room_id} not found")
        return room
    
    @staticmethod
    def get_active_rooms() -> List[Room]:
        """
        Get all active rooms.
        
        Returns:
            List[Room]: List of active rooms
        """
        return Room.query.all()
    
    @staticmethod
    def join_room(room_id: int, user_id: int) -> RoomParticipant:
        """
        Join a room.
        
        Args:
            room_id: The room ID
            user_id: The user ID
            
        Returns:
            RoomParticipant: The participant record
            
        Raises:
            ValueError: If room not found or room is full
        """
        room = Room.query.get(room_id)
        if not room:
            raise ValueError(f"Room with id {room_id} not found")
        
        # Check if already in room
        existing = RoomParticipant.query.filter_by(
            room_id=room_id,
            user_id=user_id
        ).first()
        
        if existing:
            return existing  # Already in room
        
        # Check if room is full
        current_count = RoomParticipant.query.filter_by(room_id=room_id).count()
        if room.max_participants is not None and current_count >= room.max_participants:
            raise ValueError("Room is full")
        
        # Add participant
        participant = RoomParticipant(
            room_id=room_id,
            user_id=user_id
        )
        
        db.session.add(participant)
        db.session.commit()
        
        return participant
    
    @staticmethod
    def leave_room(room_id: int, user_id: int) -> bool:
        """
        Leave a room.
        
        Args:
            room_id: The room ID
            user_id: The user ID
            
        Returns:
            bool: True if left successfully
            
        Raises:
            ValueError: If room or participant not found
        """
        participant = RoomParticipant.query.filter_by(
            room_id=room_id,
            user_id=user_id
        ).first()
        
        if not participant:
            raise ValueError("User is not in this room")
        
        db.session.delete(participant)
        db.session.commit()
        
        # Check if room is now empty
        room = Room.query.get(room_id)
        if room:
            remaining_participants = RoomParticipant.query.filter_by(room_id=room_id).count()
            if remaining_participants == 0:
                # Delete empty room
                db.session.delete(room)
                db.session.commit()
        
        return True
    
    @staticmethod
    def kick_user(room_id: int, host_id: int, user_id: int) -> bool:
        """
        Kick a user from the room (host only).
        
        Args:
            room_id: The room ID
            host_id: The host user ID
            user_id: The user ID to kick
            
        Returns:
            bool: True if kicked successfully
            
        Raises:
            PermissionError: If not the host
            ValueError: If room or user not found
        """
        room = Room.query.get(room_id)
        if not room:
            raise ValueError(f"Room with id {room_id} not found")
        
        if room.host_id != host_id:
            raise PermissionError("Only the host can kick users")
        
        if user_id == host_id:
            raise ValueError("Host cannot kick themselves")
        
        participant = RoomParticipant.query.filter_by(
            room_id=room_id,
            user_id=user_id
        ).first()
        
        if not participant:
            raise ValueError("User is not in this room")
        
        db.session.delete(participant)
        db.session.commit()
        
        return True
    
    @staticmethod
    def invite_user(room_id: int, inviter_id: int, invitee_id: int) -> RoomInvitation:
        """
        Invite a user to the room.
        
        Args:
            room_id: The room ID
            inviter_id: The user sending the invitation
            invitee_id: The user being invited
            
        Returns:
            RoomInvitation: The invitation record
            
        Raises:
            ValueError: If room not found or invalid data
        """
        room = Room.query.get(room_id)
        if not room:
            raise ValueError(f"Room with id {room_id} not found")
        
        # Check if inviter is in the room
        inviter_participant = RoomParticipant.query.filter_by(
            room_id=room_id,
            user_id=inviter_id
        ).first()
        
        if not inviter_participant:
            raise ValueError("You must be in the room to invite others")
        
        # Check if invitee exists
        invitee = User.query.get(invitee_id)
        if not invitee:
            raise ValueError(f"User with id {invitee_id} not found")
        
        # Check if already invited
        existing = RoomInvitation.query.filter_by(
            room_id=room_id,
            invitee_id=invitee_id
        ).first()
        
        if existing:
            return existing  # Already invited
        
        # Create invitation
        invitation = RoomInvitation(
            room_id=room_id,
            inviter_id=inviter_id,
            invitee_id=invitee_id
        )
        
        db.session.add(invitation)
        db.session.commit()
        
        return invitation
    
    @staticmethod
    def to_dict(room: Room, include_participants: bool = False) -> Dict[str, Any]:
        """
        Convert room to dictionary.
        
        Args:
            room: The room to convert
            include_participants: Whether to include participant list
            
        Returns:
            dict: Room data
        """
        current_participants = RoomParticipant.query.filter_by(room_id=room.id).count()
        
        data = {
            'id': room.id,
            'owner_id': room.owner_id,
            'video_id': room.video_id,
            'max_participants': room.max_participants,
            'current_participants': current_participants,
            'created_at': room.created_at.isoformat()
        }
        
        if include_participants:
            participants = RoomParticipant.query.filter_by(room_id=room.id).all()
            data['participants'] = [
                {
                    'id': p.id,
                    'user_id': p.user_id,
                    'joined_at': p.joined_at.isoformat()
                }
                for p in participants
            ]
        
        return data
