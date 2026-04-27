"""
Configuration module for the video hosting platform.

This module defines configuration classes for different environments:
- DevelopmentConfig: Local development settings
- ProductionConfig: Production deployment settings
- TestingConfig: Test environment settings
"""

import os
from datetime import timedelta


class Config:
    """Base configuration with common settings."""
    
    # Flask core settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database settings
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///video_platform.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # Redis settings
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    
    # Session settings
    SESSION_TYPE = 'redis'
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = True
    SESSION_KEY_PREFIX = 'video_platform:'
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # File upload settings
    # Save videos to project folder (not uploads subfolder)
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or 'videos'
    THUMBNAIL_FOLDER = os.environ.get('THUMBNAIL_FOLDER') or 'thumbnails'
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 524288000))  # 500MB default
    ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}
    
    # Video processing settings
    VIDEO_PROCESSING_ENABLED = os.environ.get('VIDEO_PROCESSING_ENABLED', 'True').lower() == 'true'
    
    # WebSocket settings
    SOCKETIO_MESSAGE_QUEUE = os.environ.get('SOCKETIO_MESSAGE_QUEUE') or 'redis://localhost:6379/1'
    SOCKETIO_ASYNC_MODE = os.environ.get('SOCKETIO_ASYNC_MODE') or 'threading'
    
    # Celery settings
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL') or 'redis://localhost:6379/2'
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND') or 'redis://localhost:6379/3'
    
    # Room settings
    DEFAULT_MAX_PARTICIPANTS = int(os.environ.get('DEFAULT_MAX_PARTICIPANTS', 10))
    SPONSOR_MAX_PARTICIPANTS = int(os.environ.get('SPONSOR_MAX_PARTICIPANTS', -1))  # -1 = unlimited
    INACTIVE_ROOM_RETENTION_HOURS = int(os.environ.get('INACTIVE_ROOM_RETENTION_HOURS', 24))
    
    # Rate limiting settings
    RATELIMIT_STORAGE_URL = os.environ.get('RATELIMIT_STORAGE_URL') or 'redis://localhost:6379/4'
    RATELIMIT_DEFAULT = os.environ.get('RATELIMIT_DEFAULT') or '100 per hour'
    
    # CORS settings
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*').split(',')
    
    # Logging settings
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', 'logs/app.log')


class DevelopmentConfig(Config):
    """Development environment configuration."""
    
    DEBUG = True
    TESTING = False
    SQLALCHEMY_ECHO = True  # Log SQL queries in development
    LOG_LEVEL = 'DEBUG'


class ProductionConfig(Config):
    """Production environment configuration."""
    
    DEBUG = False
    TESTING = False
    
    # Ensure critical settings are provided
    @classmethod
    def init_app(cls, app):
        """Initialize production-specific settings."""
        # Ensure SECRET_KEY is set
        if app.config['SECRET_KEY'] == 'dev-secret-key-change-in-production':
            raise ValueError('SECRET_KEY must be set in production')
        
        # Ensure database is not SQLite in production
        if 'sqlite' in app.config['SQLALCHEMY_DATABASE_URI']:
            raise ValueError('SQLite should not be used in production')


class TestingConfig(Config):
    """Testing environment configuration."""
    
    TESTING = True
    DEBUG = True
    
    # Use in-memory SQLite for tests
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    
    # Disable CSRF for testing
    WTF_CSRF_ENABLED = False
    
    # Use separate Redis databases for testing
    REDIS_URL = 'redis://localhost:6379/10'
    SOCKETIO_MESSAGE_QUEUE = 'redis://localhost:6379/11'
    CELERY_BROKER_URL = 'redis://localhost:6379/12'
    CELERY_RESULT_BACKEND = 'redis://localhost:6379/13'
    RATELIMIT_STORAGE_URL = 'redis://localhost:6379/14'
    
    # Disable rate limiting in tests
    RATELIMIT_ENABLED = False
    
    # Disable video processing in tests
    VIDEO_PROCESSING_ENABLED = False


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
