"""
Channel API endpoints.

This module provides REST API endpoints for channel management including:
- Create channel
- Get channel details
- Update channel
- Get channel videos

Validates: Requirements 3.1, 3.2, 3.3, 3.4
"""

from flask import Blueprint, request, jsonify
from app.services.channel_service import ChannelService
from app.api.auth import require_auth
from app.models import Channel

# Create blueprint
channels_bp = Blueprint('channels', __name__)

# Initialize service
channel_service = ChannelService()


@channels_bp.route('', methods=['GET'])
def list_channels():
    """
    Get all channels.
    
    Response (200):
        [
            {
                "id": int,
                "name": "string",
                "description": "string",
                "subscriber_count": int,
                "created_at": "ISO-8601 timestamp"
            }
        ]
    """
    try:
        channels = Channel.query.all()
        
        return jsonify([{
            'id': channel.id,
            'author_id': channel.author_id,
            'name': channel.name,
            'description': channel.description,
            'subscriber_count': channel.subscriber_count,
            'created_at': channel.created_at.isoformat()
        } for channel in channels]), 200
        
    except Exception as e:
        return jsonify({
            'error': {
                'code': 'INTERNAL_ERROR',
                'message': str(e)
            }
        }), 500


@channels_bp.route('', methods=['POST'])
@require_auth
def create_channel():
    """
    Create a new channel for the authenticated user.
    
    Headers:
        Authorization: Bearer <token>
    
    Request Body:
        {
            "name": "string",
            "description": "string" (optional)
        }
    
    Response (201):
        {
            "id": int,
            "author_id": int,
            "name": "string",
            "description": "string",
            "subscriber_count": int,
            "created_at": "ISO-8601 timestamp"
        }
    
    Errors:
        400 - Missing required fields
        409 - Author already has a channel
        422 - Invalid data
    
    Validates: Requirements 3.1, 3.2
    """
    user = request.current_user
    data = request.get_json()
    
    if not data:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Request body is required'
            }
        }), 400
    
    # Validate required fields
    name = data.get('name')
    if not name:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Channel name is required'
            }
        }), 400
    
    description = data.get('description')
    
    # Create channel
    try:
        channel = channel_service.create_channel(user, name, description)
        return jsonify(channel_service.to_dict(channel)), 201
        
    except ValueError as e:
        error_message = str(e)
        
        if 'already has a channel' in error_message:
            return jsonify({
                'error': {
                    'code': 'CONFLICT',
                    'message': error_message
                }
            }), 409
        else:
            return jsonify({
                'error': {
                    'code': 'UNPROCESSABLE_ENTITY',
                    'message': error_message
                }
            }), 422


@channels_bp.route('/<int:channel_id>', methods=['GET'])
def get_channel(channel_id):
    """
    Get channel details by ID.
    
    Path Parameters:
        channel_id: Channel ID
    
    Response (200):
        {
            "id": int,
            "author_id": int,
            "name": "string",
            "description": "string",
            "subscriber_count": int,
            "created_at": "ISO-8601 timestamp"
        }
    
    Errors:
        404 - Channel not found
    
    Validates: Requirements 3.3
    """
    channel = channel_service.get_channel(channel_id)
    
    if not channel:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': f'Channel with id {channel_id} not found'
            }
        }), 404
    
    return jsonify(channel_service.to_dict(channel)), 200


@channels_bp.route('/<int:channel_id>', methods=['PUT'])
@require_auth
def update_channel(channel_id):
    """
    Update channel metadata.
    
    Headers:
        Authorization: Bearer <token>
    
    Path Parameters:
        channel_id: Channel ID
    
    Request Body:
        {
            "name": "string" (optional),
            "description": "string" (optional)
        }
    
    Response (200):
        {
            "id": int,
            "author_id": int,
            "name": "string",
            "description": "string",
            "subscriber_count": int,
            "created_at": "ISO-8601 timestamp"
        }
    
    Errors:
        400 - Missing request body
        403 - Not the channel owner
        404 - Channel not found
        422 - Invalid data
    
    Validates: Requirements 3.4
    """
    user = request.current_user
    data = request.get_json()
    
    if not data:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Request body is required'
            }
        }), 400
    
    # Check if channel exists and user is the owner
    channel = channel_service.get_channel(channel_id)
    if not channel:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': f'Channel with id {channel_id} not found'
            }
        }), 404
    
    if channel.author_id != user.id:
        return jsonify({
            'error': {
                'code': 'FORBIDDEN',
                'message': 'You do not have permission to update this channel'
            }
        }), 403
    
    # Update channel
    try:
        updated_channel = channel_service.update_channel(channel_id, **data)
        return jsonify(channel_service.to_dict(updated_channel)), 200
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'UNPROCESSABLE_ENTITY',
                'message': str(e)
            }
        }), 422


@channels_bp.route('/<int:channel_id>/videos', methods=['GET'])
def get_channel_videos(channel_id):
    """
    Get all videos for a channel.
    
    Path Parameters:
        channel_id: Channel ID
    
    Query Parameters:
        status: Optional filter by video status ('processing', 'ready', 'failed')
    
    Response (200):
        {
            "channel_id": int,
            "videos": [
                {
                    "id": int,
                    "title": "string",
                    "description": "string",
                    "duration": int,
                    "access_level": "string",
                    "status": "string",
                    "created_at": "ISO-8601 timestamp"
                }
            ]
        }
    
    Errors:
        404 - Channel not found
    
    Validates: Requirements 1.3, 3.3
    """
    # Get optional status filter
    status = request.args.get('status')
    
    # Get videos
    try:
        videos = channel_service.get_channel_videos(channel_id, status)
        
        return jsonify({
            'channel_id': channel_id,
            'videos': [
                {
                    'id': video.id,
                    'title': video.title,
                    'description': video.description,
                    'duration': video.duration,
                    'access_level': video.access_level,
                    'status': video.status,
                    'created_at': video.created_at.isoformat()
                }
                for video in videos
            ]
        }), 200
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': str(e)
            }
        }), 404
