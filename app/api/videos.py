"""
Video API endpoints.

This module provides REST API endpoints for video management including:
- Upload video
- Get video details
- Delete video
- Get streaming URL

Validates: Requirements 1.1, 1.2, 1.3, 1.4, 2.1, 13.1, 13.2, 13.3
"""

from flask import Blueprint, request, jsonify
from app.services.video_service import VideoService
from app.services.channel_service import ChannelService
from app.api.auth import require_auth

# Create blueprint
videos_bp = Blueprint('videos', __name__)

# Initialize service
video_service = VideoService()
channel_service = ChannelService()


@videos_bp.route('', methods=['POST'])
@require_auth
def upload_video():
    """
    Upload a new video.
    
    Headers:
        Authorization: Bearer <token>
        Content-Type: multipart/form-data
    
    Form Data:
        file: Video file (required)
        title: Video title (required)
        description: Video description (optional)
        duration: Video duration in seconds (required)
        access_level: 'public', 'subscriber', or 'sponsor' (default: 'public')
        has_ads: Boolean (default: true)
    
    Response (201):
        {
            "id": int,
            "channel_id": int,
            "title": "string",
            "description": "string",
            "duration": int,
            "access_level": "string",
            "has_ads": bool,
            "status": "string",
            "created_at": "ISO-8601 timestamp"
        }
    
    Errors:
        400 - Missing required fields or file
        422 - Invalid data or file type
    
    Validates: Requirements 1.1, 1.2
    """
    user = request.current_user
    
    # Get or create user's channel
    channel = channel_service.get_channel_by_author(user.id)
    if not channel:
        # Auto-create channel for user
        try:
            channel = channel_service.create_channel(
                author=user,
                name=f"Канал {user.username}",
                description=f"Канал пользователя {user.username}"
            )
        except ValueError as e:
            return jsonify({
                'error': {
                    'code': 'INTERNAL_ERROR',
                    'message': f'Failed to create channel: {str(e)}'
                }
            }), 500
    
    # Get file
    if 'file' not in request.files:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Video file is required'
            }
        }), 400
    
    file = request.files['file']
    
    # Get metadata from form data
    metadata = {
        'title': request.form.get('title'),
        'description': request.form.get('description'),
        'duration': request.form.get('duration'),
        'access_level': request.form.get('access_level', 'public'),
        'has_ads': request.form.get('has_ads', 'true').lower() in ['true', '1', 'yes']
    }
    
    # Upload video
    try:
        video = video_service.upload_video(channel, file, metadata)
        return jsonify(video_service.to_dict(video)), 201
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'UNPROCESSABLE_ENTITY',
                'message': str(e)
            }
        }), 422


@videos_bp.route('/<int:video_id>', methods=['GET'])
def get_video(video_id):
    """
    Get video details by ID.
    
    Path Parameters:
        video_id: Video ID
    
    Response (200):
        {
            "id": int,
            "channel_id": int,
            "title": "string",
            "description": "string",
            "duration": int,
            "access_level": "string",
            "has_ads": bool,
            "status": "string",
            "created_at": "ISO-8601 timestamp"
        }
    
    Errors:
        404 - Video not found
    
    Validates: Requirements 1.3, 2.1
    """
    video = video_service.get_video(video_id)
    
    if not video:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': f'Video with id {video_id} not found'
            }
        }), 404
    
    return jsonify(video_service.to_dict(video)), 200


@videos_bp.route('/<int:video_id>', methods=['DELETE'])
@require_auth
def delete_video(video_id):
    """
    Delete a video.
    
    Headers:
        Authorization: Bearer <token>
    
    Path Parameters:
        video_id: Video ID
    
    Response (200):
        {
            "message": "Video deleted successfully"
        }
    
    Errors:
        403 - Not the video owner
        404 - Video not found
    
    Validates: Requirements 1.4
    """
    user = request.current_user
    
    # Check if video exists
    video = video_service.get_video(video_id)
    if not video:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': f'Video with id {video_id} not found'
            }
        }), 404
    
    # Check if user is the video owner
    if video.channel.author_id != user.id:
        return jsonify({
            'error': {
                'code': 'FORBIDDEN',
                'message': 'You do not have permission to delete this video'
            }
        }), 403
    
    # Delete video
    try:
        video_service.delete_video(video_id)
        return jsonify({
            'message': 'Video deleted successfully'
        }), 200
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': str(e)
            }
        }), 404


@videos_bp.route('/<int:video_id>/stream', methods=['GET'])
def get_stream_url(video_id):
    """
    Get streaming URL for a video.
    
    Headers:
        Authorization: Bearer <token> (optional, required for non-public videos)
    
    Path Parameters:
        video_id: Video ID
    
    Response (200):
        {
            "video_id": int,
            "stream_url": "string",
            "has_ads": bool
        }
    
    Errors:
        401 - Authentication required for non-public video
        403 - Insufficient access level
        404 - Video not found
        422 - Video not ready for streaming
    
    Validates: Requirements 2.1, 13.1, 13.2, 13.3, 13.4
    """
    # Get video
    video = video_service.get_video(video_id)
    if not video:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': f'Video with id {video_id} not found'
            }
        }), 404
    
    # Get current user (may be None for public videos)
    user = None
    auth_header = request.headers.get('Authorization')
    if auth_header:
        from app.services.auth_service import AuthService
        auth_service = AuthService()
        parts = auth_header.split()
        if len(parts) == 2 and parts[0].lower() == 'bearer':
            user = auth_service.validate_session(parts[1])
    
    # Check access
    if not video_service.check_access(video, user):
        if not user:
            return jsonify({
                'error': {
                    'code': 'UNAUTHORIZED',
                    'message': 'Authentication required to access this video'
                }
            }), 401
        else:
            return jsonify({
                'error': {
                    'code': 'FORBIDDEN',
                    'message': 'Insufficient access level for this video'
                }
            }), 403
    
    # Get streaming URL
    try:
        stream_url = video_service.get_stream_url(video)
        show_ads = video_service.should_show_ads(video, user)
        
        return jsonify({
            'video_id': video.id,
            'stream_url': stream_url,
            'has_ads': show_ads
        }), 200
        
    except ValueError as e:
        return jsonify({
            'error': {
                'code': 'UNPROCESSABLE_ENTITY',
                'message': str(e)
            }
        }), 422


@videos_bp.route('/<int:video_id>/access', methods=['GET'])
def check_video_access(video_id):
    """
    Check user's access to a video and get detailed access information.
    
    Headers:
        Authorization: Bearer <token> (optional)
    
    Path Parameters:
        video_id: Video ID
    
    Response (200):
        {
            "video_id": int,
            "has_access": bool,
            "show_ads": bool,
            "access_level": "public" | "subscriber" | "sponsor",
            "reason": "string" (if no access),
            "is_sponsor": bool,
            "is_subscriber": bool
        }
    
    Errors:
        404 - Video not found
    
    Validates: Requirements 2.1, 13.1, 13.2, 13.3
    """
    # Get video
    video = video_service.get_video(video_id)
    if not video:
        return jsonify({
            'error': {
                'code': 'NOT_FOUND',
                'message': f'Video with id {video_id} not found'
            }
        }), 404
    
    # Get current user (may be None)
    user = None
    auth_header = request.headers.get('Authorization')
    if auth_header:
        from app.services.auth_service import AuthService
        auth_service = AuthService()
        parts = auth_header.split()
        if len(parts) == 2 and parts[0].lower() == 'bearer':
            user = auth_service.validate_session(parts[1])
    
    # Get access info
    access_info = video_service.get_access_info(video, user)
    access_info['video_id'] = video.id
    
    return jsonify(access_info), 200
