"""
WebSocket event handlers for room co-viewing functionality.

This module handles real-time synchronization of video playback,
chat messages, and room management through Socket.IO.
"""

from flask import request
from flask_socketio import emit, join_room, leave_room, rooms
from datetime import datetime, timedelta
from app import socketio, db
from app.models import Room, RoomParticipant, ChatMessage, User
from app.services.auth_service import AuthService

# Store active connections: {sid: {user_id, room_id, username}}
active_connections = {}

# Rate limiting: {user_id: {room_id: last_message_time}}
message_cooldowns = {}


def get_current_user():
    """Get current user from session."""
    sid = request.sid
    if sid in active_connections:
        user_id = active_connections[sid]['user_id']
        return User.query.get(user_id)
    return None


@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    print(f'Client connected: {request.sid}')
    emit('connected', {'sid': request.sid})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    sid = request.sid
    print(f'Client disconnected: {sid}')
    
    # If user was in a room, handle cleanup
    if sid in active_connections:
        conn_info = active_connections[sid]
        room_id = conn_info.get('room_id')
        user_id = conn_info.get('user_id')
        
        if room_id:
            # Leave Socket.IO room
            leave_room(str(room_id))
            
            # Remove from database
            participant = RoomParticipant.query.filter_by(
                room_id=room_id,
                user_id=user_id
            ).first()
            
            if participant:
                db.session.delete(participant)
                db.session.commit()
            
            # Notify others
            emit('user_left', {
                'user_id': user_id,
                'username': conn_info.get('username'),
                'timestamp': datetime.utcnow().isoformat()
            }, room=str(room_id), skip_sid=sid)
        
        # Clean up connection info
        del active_connections[sid]


@socketio.on('join_room')
def handle_join_room(data):
    """
    Handle user joining a room.
    
    Data:
        room_id: int
        token: str (auth token)
    """
    try:
        room_id = data.get('room_id')
        token = data.get('token')
        
        if not room_id or not token:
            emit('error', {'message': 'room_id and token are required'})
            return
        
        # Authenticate user
        auth_service = AuthService()
        user = auth_service.validate_session(token)
        
        if not user:
            emit('error', {'message': 'Invalid authentication token'})
            return
        
        # Get room
        room = Room.query.get(room_id)
        if not room:
            emit('error', {'message': f'Room {room_id} not found'})
            return
        
        if not room.is_active:
            emit('error', {'message': 'Room is not active'})
            return
        
        # Check participant limit
        current_participants = len(room.participants)
        if room.max_participants and current_participants >= room.max_participants:
            emit('error', {'message': 'Room is full'})
            return
        
        # Check if already in room
        existing = RoomParticipant.query.filter_by(
            room_id=room_id,
            user_id=user.id
        ).first()
        
        if not existing:
            # Add to database
            participant = RoomParticipant(
                room_id=room_id,
                user_id=user.id
            )
            db.session.add(participant)
            db.session.commit()
        
        # Join Socket.IO room
        join_room(str(room_id))
        
        # Store connection info
        active_connections[request.sid] = {
            'user_id': user.id,
            'username': user.username,
            'room_id': room_id
        }
        
        # Send current room state to joining user
        emit('room_state', {
            'room_id': room_id,
            'video_id': room.video_id,
            'current_position': room.current_position,
            'is_playing': room.is_playing,
            'owner_id': room.owner_id,
            'participants': [
                {
                    'user_id': p.user_id,
                    'joined_at': p.joined_at.isoformat()
                }
                for p in room.participants
            ]
        })
        
        # Notify others
        emit('user_joined', {
            'user_id': user.id,
            'username': user.username,
            'timestamp': datetime.utcnow().isoformat()
        }, room=str(room_id), skip_sid=request.sid)
        
        print(f'User {user.username} joined room {room_id}')
        
    except Exception as e:
        print(f'Error in join_room: {str(e)}')
        emit('error', {'message': f'Failed to join room: {str(e)}'})


@socketio.on('leave_room_event')
def handle_leave_room(data):
    """
    Handle user leaving a room.
    
    Data:
        room_id: int
    """
    try:
        room_id = data.get('room_id')
        sid = request.sid
        
        if sid not in active_connections:
            return
        
        conn_info = active_connections[sid]
        user_id = conn_info['user_id']
        username = conn_info['username']
        
        # Leave Socket.IO room
        leave_room(str(room_id))
        
        # Remove from database
        participant = RoomParticipant.query.filter_by(
            room_id=room_id,
            user_id=user_id
        ).first()
        
        if participant:
            db.session.delete(participant)
            db.session.commit()
        
        # Update connection info
        active_connections[sid]['room_id'] = None
        
        # Notify others
        emit('user_left', {
            'user_id': user_id,
            'username': username,
            'timestamp': datetime.utcnow().isoformat()
        }, room=str(room_id))
        
        print(f'User {username} left room {room_id}')
        
    except Exception as e:
        print(f'Error in leave_room: {str(e)}')
        emit('error', {'message': f'Failed to leave room: {str(e)}'})


@socketio.on('play')
def handle_play(data):
    """
    Handle video play event.
    
    Data:
        room_id: int
        position: float (current video position in seconds)
    """
    try:
        room_id = data.get('room_id')
        position = data.get('position', 0)
        
        user = get_current_user()
        if not user:
            emit('error', {'message': 'Not authenticated'})
            return
        
        room = Room.query.get(room_id)
        if not room:
            emit('error', {'message': 'Room not found'})
            return
        
        # Only owner can control playback
        if room.owner_id != user.id:
            emit('error', {'message': 'Only room owner can control playback'})
            return
        
        # Update room state
        room.is_playing = True
        room.current_position = int(position)
        db.session.commit()
        
        # Broadcast to all in room
        emit('play_event', {
            'position': position,
            'timestamp': datetime.utcnow().isoformat()
        }, room=str(room_id), include_self=False)
        
    except Exception as e:
        print(f'Error in play: {str(e)}')
        emit('error', {'message': f'Failed to play: {str(e)}'})


@socketio.on('pause')
def handle_pause(data):
    """
    Handle video pause event.
    
    Data:
        room_id: int
        position: float (current video position in seconds)
    """
    try:
        room_id = data.get('room_id')
        position = data.get('position', 0)
        
        user = get_current_user()
        if not user:
            emit('error', {'message': 'Not authenticated'})
            return
        
        room = Room.query.get(room_id)
        if not room:
            emit('error', {'message': 'Room not found'})
            return
        
        # Only owner can control playback
        if room.owner_id != user.id:
            emit('error', {'message': 'Only room owner can control playback'})
            return
        
        # Update room state
        room.is_playing = False
        room.current_position = int(position)
        db.session.commit()
        
        # Broadcast to all in room
        emit('pause_event', {
            'position': position,
            'timestamp': datetime.utcnow().isoformat()
        }, room=str(room_id), include_self=False)
        
    except Exception as e:
        print(f'Error in pause: {str(e)}')
        emit('error', {'message': f'Failed to pause: {str(e)}'})


@socketio.on('seek')
def handle_seek(data):
    """
    Handle video seek event.
    
    Data:
        room_id: int
        position: float (new video position in seconds)
    """
    try:
        room_id = data.get('room_id')
        position = data.get('position', 0)
        
        user = get_current_user()
        if not user:
            emit('error', {'message': 'Not authenticated'})
            return
        
        room = Room.query.get(room_id)
        if not room:
            emit('error', {'message': 'Room not found'})
            return
        
        # Only owner can control playback
        if room.owner_id != user.id:
            emit('error', {'message': 'Only room owner can control playback'})
            return
        
        # Update room state
        room.current_position = int(position)
        db.session.commit()
        
        # Broadcast to all in room
        emit('seek_event', {
            'position': position,
            'timestamp': datetime.utcnow().isoformat()
        }, room=str(room_id), include_self=False)
        
    except Exception as e:
        print(f'Error in seek: {str(e)}')
        emit('error', {'message': f'Failed to seek: {str(e)}'})


@socketio.on('chat_message')
def handle_chat_message(data):
    """
    Handle chat message.
    
    Data:
        room_id: int
        message: str
    """
    try:
        room_id = data.get('room_id')
        message = data.get('message', '').strip()
        
        user = get_current_user()
        if not user:
            emit('error', {'message': 'Not authenticated'})
            return
        
        room = Room.query.get(room_id)
        if not room:
            emit('error', {'message': 'Room not found'})
            return
        
        # Validate message
        if not message:
            emit('error', {'message': 'Message cannot be empty'})
            return
        
        if len(message) > 500:
            emit('error', {'message': 'Message too long (max 500 characters)'})
            return
        
        # Check rate limit (cooldown)
        if room.message_delay > 0:
            if user.id not in message_cooldowns:
                message_cooldowns[user.id] = {}
            
            if room_id in message_cooldowns[user.id]:
                last_message_time = message_cooldowns[user.id][room_id]
                time_since_last = (datetime.utcnow() - last_message_time).total_seconds()
                
                if time_since_last < room.message_delay:
                    remaining = room.message_delay - time_since_last
                    emit('error', {
                        'message': f'Please wait {int(remaining)} seconds before sending another message'
                    })
                    return
        
        # Save message to database
        chat_message = ChatMessage(
            room_id=room_id,
            user_id=user.id,
            content=message
        )
        db.session.add(chat_message)
        
        # Update participant's last message time
        participant = RoomParticipant.query.filter_by(
            room_id=room_id,
            user_id=user.id
        ).first()
        
        if participant:
            participant.last_message_at = datetime.utcnow()
        
        db.session.commit()
        
        # Update cooldown
        if user.id not in message_cooldowns:
            message_cooldowns[user.id] = {}
        message_cooldowns[user.id][room_id] = datetime.utcnow()
        
        # Broadcast message
        emit('chat_message_event', {
            'message_id': chat_message.id,
            'user_id': user.id,
            'username': user.username,
            'message': message,
            'timestamp': chat_message.timestamp.isoformat()
        }, room=str(room_id))
        
    except Exception as e:
        print(f'Error in chat_message: {str(e)}')
        emit('error', {'message': f'Failed to send message: {str(e)}'})


@socketio.on('sync_request')
def handle_sync_request(data):
    """
    Handle sync request from client.
    
    Data:
        room_id: int
    """
    try:
        room_id = data.get('room_id')
        
        room = Room.query.get(room_id)
        if not room:
            emit('error', {'message': 'Room not found'})
            return
        
        # Send current state
        emit('state_sync', {
            'position': room.current_position,
            'is_playing': room.is_playing,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        print(f'Error in sync_request: {str(e)}')
        emit('error', {'message': f'Failed to sync: {str(e)}'})
