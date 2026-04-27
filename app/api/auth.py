"""
Authentication API endpoints.

This module provides REST API endpoints for user authentication including:
- User registration
- User login
- User logout
- Get current user information

Validates: Requirements 16.1, 16.2, 16.4
"""

from flask import Blueprint, request, jsonify
from app import db
from app.services.auth_service import AuthService
from functools import wraps

# Create blueprint
auth_bp = Blueprint('auth', __name__)

# Initialize service
auth_service = AuthService()


def require_auth(f):
    """
    Decorator to require authentication for endpoints.
    
    Checks for Authorization header with Bearer token and validates the session.
    Returns 401 if authentication fails.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get authorization header
        auth_header = request.headers.get('Authorization')
        
        if not auth_header:
            return jsonify({
                'error': {
                    'code': 'UNAUTHORIZED',
                    'message': 'Authorization header is required'
                }
            }), 401
        
        # Parse Bearer token
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({
                'error': {
                    'code': 'UNAUTHORIZED',
                    'message': 'Invalid authorization header format. Expected: Bearer <token>'
                }
            }), 401
        
        token = parts[1]
        
        # Validate session
        user = auth_service.validate_session(token)
        if not user:
            return jsonify({
                'error': {
                    'code': 'UNAUTHORIZED',
                    'message': 'Invalid or expired session token'
                }
            }), 401
        
        # Add user to request context
        request.current_user = user
        
        return f(*args, **kwargs)
    
    return decorated_function


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    Register a new user account.
    
    Request Body:
        {
            "username": "string",
            "email": "string",
            "password": "string"
        }
    
    Response (201):
        {
            "id": int,
            "username": "string",
            "email": "string",
            "is_author": bool,
            "created_at": "ISO-8601 timestamp"
        }
    
    Errors:
        400 - Missing required fields
        409 - Username or email already exists
        422 - Invalid data
    
    Validates: Requirements 16.1
    """
    # Get request data
    data = request.get_json()
    
    if not data:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Request body is required'
            }
        }), 400
    
    # Validate required fields
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    if not username:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Username is required'
            }
        }), 400
    
    if not email:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Email is required'
            }
        }), 400
    
    if not password:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Password is required'
            }
        }), 400
    
    # Register user
    try:
        user = auth_service.register_user(username, email, password)
        
        return jsonify({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_author': user.is_author,
            'created_at': user.created_at.isoformat()
        }), 201
        
    except ValueError as e:
        error_message = str(e)
        
        # Check if it's a duplicate error
        if 'already exists' in error_message:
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


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate a user and create a session.
    
    Request Body:
        {
            "username": "string",
            "password": "string"
        }
    
    Response (200):
        {
            "token": "string",
            "user": {
                "id": int,
                "username": "string",
                "email": "string",
                "is_author": bool,
                "created_at": "ISO-8601 timestamp"
            }
        }
    
    Errors:
        400 - Missing required fields
        401 - Invalid credentials
    
    Validates: Requirements 16.2, 16.3
    """
    # Get request data
    data = request.get_json()
    
    if not data:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Request body is required'
            }
        }), 400
    
    # Validate required fields
    username = data.get('username')
    password = data.get('password')
    
    if not username:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Username is required'
            }
        }), 400
    
    if not password:
        return jsonify({
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'Password is required'
            }
        }), 400
    
    # Authenticate user
    user = auth_service.authenticate(username, password)
    
    if not user:
        return jsonify({
            'error': {
                'code': 'UNAUTHORIZED',
                'message': 'Invalid username or password'
            }
        }), 401
    
    # Create session
    token = auth_service.create_session(user)
    
    return jsonify({
        'token': token,
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_author': user.is_author,
            'created_at': user.created_at.isoformat()
        }
    }), 200


@auth_bp.route('/logout', methods=['POST'])
@require_auth
def logout():
    """
    Terminate the current user session.
    
    Headers:
        Authorization: Bearer <token>
    
    Response (200):
        {
            "message": "Logged out successfully"
        }
    
    Errors:
        401 - Not authenticated or invalid token
    
    Validates: Requirements 16.4
    """
    # Get token from authorization header
    auth_header = request.headers.get('Authorization')
    token = auth_header.split()[1]
    
    # Terminate session
    auth_service.terminate_session(token)
    
    return jsonify({
        'message': 'Logged out successfully'
    }), 200


@auth_bp.route('/me', methods=['GET'])
@require_auth
def get_current_user():
    """
    Get the current authenticated user's information.
    
    Headers:
        Authorization: Bearer <token>
    
    Response (200):
        {
            "id": int,
            "username": "string",
            "email": "string",
            "is_author": bool,
            "created_at": "ISO-8601 timestamp"
        }
    
    Errors:
        401 - Not authenticated or invalid token
    
    Validates: Requirements 16.2
    """
    user = request.current_user
    
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'is_author': user.is_author,
        'created_at': user.created_at.isoformat()
    }), 200
