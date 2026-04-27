"""
Authentication service for user registration, login, and session management.

This module handles all authentication-related operations including:
- User registration with password hashing
- Credential verification
- Session creation and validation
"""

from typing import Optional
from datetime import datetime, timedelta
import secrets
from flask import current_app
from app import db
from app.models import User


class AuthService:
    """
    Handles authentication operations.
    
    This service manages user registration, authentication, and session management
    for the video hosting platform.
    """
    
    # Session configuration
    SESSION_PREFIX = 'session:'
    SESSION_EXPIRY = 86400  # 24 hours in seconds
    
    def register_user(self, username: str, email: str, password: str) -> User:
        """
        Create a new user account with encrypted credentials.
        
        Args:
            username: Unique username for the user
            email: Unique email address for the user
            password: Plain text password (will be hashed)
        
        Returns:
            User: The newly created user object
        
        Raises:
            ValueError: If username or email already exists
            ValueError: If password is empty or invalid
        
        Validates: Requirements 16.1
        """
        # Validate inputs
        if not username or not username.strip():
            raise ValueError("Username cannot be empty")
        
        if not email or not email.strip():
            raise ValueError("Email cannot be empty")
        
        if not password or len(password) < 1:
            raise ValueError("Password cannot be empty")
        
        # Check if username already exists
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            raise ValueError(f"Username '{username}' already exists")
        
        # Check if email already exists
        existing_email = User.query.filter_by(email=email).first()
        if existing_email:
            raise ValueError(f"Email '{email}' already exists")
        
        # Create new user
        user = User(
            username=username.strip(),
            email=email.strip(),
            is_author=False
        )
        
        # Hash and set password
        user.set_password(password)
        
        # Save to database
        db.session.add(user)
        db.session.commit()
        
        return user
    
    def authenticate(self, username: str, password: str) -> Optional[User]:
        """
        Verify credentials and return user if valid.
        
        Args:
            username: Username to authenticate
            password: Plain text password to verify
        
        Returns:
            User object if credentials are valid, None otherwise
        
        Validates: Requirements 16.2, 16.3
        """
        # Validate inputs
        if not username or not password:
            return None
        
        # Find user by username
        user = User.query.filter_by(username=username).first()
        
        # Verify password
        if user and user.check_password(password):
            return user
        
        return None
    
    def create_session(self, user: User) -> str:
        """
        Generate a session token for an authenticated user.
        
        Args:
            user: The authenticated user
        
        Returns:
            str: Session token that can be used for subsequent requests
        
        Validates: Requirements 16.2
        """
        # Generate a secure random token
        token = secrets.token_urlsafe(32)
        
        # Get redis client from app
        from app import redis_client
        
        # Store session in Redis with expiry
        session_key = f"{self.SESSION_PREFIX}{token}"
        redis_client.setex(
            session_key,
            self.SESSION_EXPIRY,
            str(user.id)
        )
        
        return token
    
    def validate_session(self, token: str) -> Optional[User]:
        """
        Verify session token and return the associated user.
        
        Args:
            token: Session token to validate
        
        Returns:
            User object if session is valid, None otherwise
        
        Validates: Requirements 16.2
        """
        if not token:
            return None
        
        # Get redis client from app
        from app import redis_client
        
        # Look up session in Redis
        session_key = f"{self.SESSION_PREFIX}{token}"
        user_id_str = redis_client.get(session_key)
        
        if not user_id_str:
            return None
        
        # Get user from database
        try:
            user_id = int(user_id_str)
            user = User.query.get(user_id)
            return user
        except (ValueError, TypeError):
            return None
    
    def terminate_session(self, token: str) -> bool:
        """
        Terminate an authenticated session (logout).
        
        Args:
            token: Session token to terminate
        
        Returns:
            bool: True if session was terminated, False if session didn't exist
        
        Validates: Requirements 16.4
        """
        if not token:
            return False
        
        # Get redis client from app
        from app import redis_client
        
        # Delete session from Redis
        session_key = f"{self.SESSION_PREFIX}{token}"
        result = redis_client.delete(session_key)
        
        return result > 0
    
    def refresh_session(self, token: str) -> bool:
        """
        Extend the expiry time of an active session.
        
        Args:
            token: Session token to refresh
        
        Returns:
            bool: True if session was refreshed, False if session doesn't exist
        """
        if not token:
            return False
        
        # Get redis client from app
        from app import redis_client
        
        session_key = f"{self.SESSION_PREFIX}{token}"
        
        # Check if session exists
        if not redis_client.exists(session_key):
            return False
        
        # Extend expiry
        redis_client.expire(session_key, self.SESSION_EXPIRY)
        return True
