"""
Room API endpoints for co-viewing functionality.

This module provides REST API endpoints for:
- Creating viewing rooms
- Joining/leaving rooms
- Inviting users to rooms
- Managing room participants
- Kicking users from rooms
"""

from flask import Blueprint, request, jsonify
from app.services.room_service import RoomService
from app.api.auth import require_auth

# Create blueprint
rooms_bp = Blueprint('rooms', __name__)

# Initialize service
room_service = RoomService()


@rooms_bp.route('', methods=['POST'])
@require_auth
def create_room():
    """
    Create a new viewing room.
    
    Headers:
        Authorization: Bearer <token>
    
    Request Body:
        {
            "video_id": int,
            "max_participants": int (optional, default: 10 for non-subscribers, unlimited for subscribers)
        }
    
    Response (201):
        {
            "id": int,
            "host_id": int,
            "video_id": int,
            "max_participants": int,
            "current_participants": int,
            "created_at": "ISO-8601 timestamp"
        }
    """
    user = request.current_user
    data = request.get_json()
    
    if not data or 'video_id' not in data:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'video_id is required'
            }
        }), 400
    
    try:
        room = room_service.create_room(
            host_id=user.id,
            video_id=data['video_id'],
            max_participants=data.get('max_participants')
        )
        return jsonify(room_service.to_dict(room)), 201
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'UNPROCESSABLE_ENTITY',
                'message': str(e)
            }
        }), 422


@rooms_bp.route('/<int:room_id>', methods=['GET'])
def get_room(room_id):
    """
    Get room details.
    
    Path Parameters:
        room_id: Room ID
    
    Response (200):
        {
            "id": int,
            "host_id": int,
            "video_id": int,
            "max_participants": int,
            "current_participants": int,
            "participants": [...],
            "created_at": "ISO-8601 timestamp"
        }
    """
    try:
        room = room_service.get_room(room_id)
        return jsonify(room_service.to_dict(room, include_participants=True)), 200
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': str(e)
            }
        }), 404


@rooms_bp.route('', methods=['GET'])
def list_rooms():
    """
    Get list of active rooms.
    
    Response (200):
        [
            {
                "id": int,
                "host_id": int,
                "video_id": int,
                "current_participants": int,
                "max_participants": int
            }
        ]
    """
    rooms = room_service.get_active_rooms()
    return jsonify([room_service.to_dict(room) for room in rooms]), 200


@rooms_bp.route('/<int:room_id>/join', methods=['POST'])
@require_auth
def join_room(room_id):
    """
    Join a viewing room.
    
    Headers:
        Authorization: Bearer <token>
    
    Path Parameters:
        room_id: Room ID
    
    Response (200):
        {
            "message": "Joined room successfully",
            "participant_id": int
        }
    
    Errors:
        403 - Room is full
        404 - Room not found
    """
    user = request.current_user
    
    try:
        participant = room_service.join_room(room_id, user.id)
        return jsonify({
            'message': 'Joined room successfully',
            'participant_id': participant.id
        }), 200
        
    except ValueError as e:
        error_msg = str(e)
        if 'full' in error_msg.lower():
            return jsonify({
                'error': {
                    'code': 'FORBIDDEN',
                    'message': error_msg
                }
            }), 403
        else:
            return jsonify({
                'error': {
                    'code': 'NOT_FOUND',
                    'message': error_msg
                }
            }), 404


@rooms_bp.route('/<int:room_id>/leave', methods=['POST'])
@require_auth
def leave_room(room_id):
    """
    Leave a viewing room.
    
    Headers:
        Authorization: Bearer <token>
    
    Path Parameters:
        room_id: Room ID
    
    Response (200):
        {
            "message": "Left room successfully"
        }
    """
    user = request.current_user
    
    try:
        room_service.leave_room(room_id, user.id)
        return jsonify({
            'message': 'Left room successfully'
        }), 200
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': str(e)
            }
        }), 404


@rooms_bp.route('/<int:room_id>/kick/<int:user_id>', methods=['POST'])
@require_auth
def kick_user(room_id, user_id):
    """
    Kick a user from the room (host only).
    
    Headers:
        Authorization: Bearer <token>
    
    Path Parameters:
        room_id: Room ID
        user_id: User ID to kick
    
    Response (200):
        {
            "message": "User kicked successfully"
        }
    
    Errors:
        403 - Not the room host
        404 - Room or user not found
    """
    host = request.current_user
    
    try:
        room_service.kick_user(room_id, host.id, user_id)
        return jsonify({
            'message': 'User kicked successfully'
        }), 200
        
    except PermissionError as e:
        return jsonify({
            'error': {
                'code': 'FORBIDDEN',
                'message': str(e)
            }
        }), 403
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': str(e)
            }
        }), 404


@rooms_bp.route('/<int:room_id>/invite', methods=['POST'])
@require_auth
def invite_user(room_id):
    """
    Invite a user to the room.
    
    Headers:
        Authorization: Bearer <token>
    
    Request Body:
        {
            "user_id": int
        }
    
    Response (201):
        {
            "id": int,
            "room_id": int,
            "inviter_id": int,
            "invitee_id": int,
            "created_at": "ISO-8601 timestamp"
        }
    """
    user = request.current_user
    data = request.get_json()
    
    if not data or 'user_id' not in data:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'user_id is required'
            }
        }), 400
    
    try:
        invitation = room_service.invite_user(room_id, user.id, data['user_id'])
        return jsonify({
            'id': invitation.id,
            'room_id': invitation.room_id,
            'inviter_id': invitation.inviter_id,
            'invitee_id': invitation.invitee_id,
            'created_at': invitation.created_at.isoformat()
        }), 201
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'UNPROCESSABLE_ENTITY',
                'message': str(e)
            }
        }), 422
