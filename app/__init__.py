"""
Flask application factory module.

This module creates and configures the Flask application with all necessary
extensions and blueprints.
"""

import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO
from flask_login import LoginManager
from flask_session import Session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_cors import CORS
from flask_marshmallow import Marshmallow
import redis

from config import config

# Initialize extensions
db = SQLAlchemy()
socketio = SocketIO()
login_manager = LoginManager()
session = Session()
limiter = Limiter(key_func=get_remote_address)
ma = Marshmallow()
redis_client = None


def create_app(config_name=None):
    """
    Application factory function.
    
    Args:
        config_name: Configuration name ('development', 'production', 'testing')
                    If None, uses FLASK_ENV environment variable or 'default'
    
    Returns:
        Configured Flask application instance
    """
    # Determine configuration
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')
    
    # Create Flask app
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize production-specific settings
    if config_name == 'production':
        config[config_name].init_app(app)
    
    # Initialize extensions
    initialize_extensions(app)
    
    # Set up logging
    setup_logging(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Create upload directories
    create_directories(app)
    
    # Import WebSocket event handlers (must be after socketio.init_app)
    with app.app_context():
        from app import websocket
    
    app.logger.info(f'Video hosting platform started with {config_name} configuration')
    
    return app


def initialize_extensions(app):
    """Initialize Flask extensions."""
    global redis_client
    
    # Database
    db.init_app(app)
    
    # Marshmallow for serialization
    ma.init_app(app)
    
    # Redis client - use fakeredis if Redis is not available
    try:
        redis_client = redis.from_url(app.config['REDIS_URL'])
        redis_client.ping()  # Test connection
        app.logger.info('Connected to Redis')
    except Exception as e:
        app.logger.warning(f'Redis not available, using in-memory storage: {e}')
        import fakeredis
        redis_client = fakeredis.FakeStrictRedis()
    
    # Session management
    app.config['SESSION_REDIS'] = redis_client
    session.init_app(app)
    
    # Login manager
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    
    # SocketIO for WebSocket support
    socketio.init_app(
        app,
        message_queue=app.config['SOCKETIO_MESSAGE_QUEUE'],
        async_mode=app.config['SOCKETIO_ASYNC_MODE'],
        cors_allowed_origins=app.config['CORS_ORIGINS']
    )
    
    # Rate limiting
    limiter.init_app(app)
    
    # CORS
    CORS(app, origins=app.config['CORS_ORIGINS'])
    
    app.logger.info('Extensions initialized successfully')


def setup_logging(app):
    """Configure application logging."""
    if not app.debug and not app.testing:
        # Create logs directory if it doesn't exist
        log_dir = os.path.dirname(app.config['LOG_FILE'])
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # File handler with rotation
        file_handler = RotatingFileHandler(
            app.config['LOG_FILE'],
            maxBytes=10485760,  # 10MB
            backupCount=10
        )
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(getattr(logging, app.config['LOG_LEVEL']))
        app.logger.addHandler(file_handler)
    
    app.logger.setLevel(getattr(logging, app.config['LOG_LEVEL']))
    app.logger.info('Logging configured')


def register_blueprints(app):
    """Register Flask blueprints."""
    # Import blueprints here to avoid circular imports
    from app.routes import web_bp
    from app.api.auth import auth_bp
    from app.api.channels import channels_bp
    from app.api.videos import videos_bp
    from app.api.subscriptions import subscriptions_bp
    from app.api.rooms import rooms_bp
    
    # Register web routes (HTML pages)
    app.register_blueprint(web_bp)
    
    # Register API routes
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(channels_bp, url_prefix='/api/channels')
    app.register_blueprint(videos_bp, url_prefix='/api/videos')
    app.register_blueprint(subscriptions_bp, url_prefix='/api')
    app.register_blueprint(rooms_bp, url_prefix='/api/rooms')
    
    app.logger.info('Blueprints registered')


def register_error_handlers(app):
    """Register error handlers for common HTTP errors."""
    
    @app.errorhandler(400)
    def bad_request(error):
        return {
            'error': {
                'code': 'BAD_REQUEST',
                'message': 'The request could not be understood or was missing required parameters.'
            }
        }, 400
    
    @app.errorhandler(401)
    def unauthorized(error):
        return {
            'error': {
                'code': 'UNAUTHORIZED',
                'message': 'Authentication is required to access this resource.'
            }
        }, 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return {
            'error': {
                'code': 'FORBIDDEN',
                'message': 'You do not have permission to access this resource.'
            }
        }, 403
    
    @app.errorhandler(404)
    def not_found(error):
        return {
            'error': {
                'code': 'NOT_FOUND',
                'message': 'The requested resource was not found.'
            }
        }, 404
    
    @app.errorhandler(409)
    def conflict(error):
        return {
            'error': {
                'code': 'CONFLICT',
                'message': 'The request conflicts with the current state of the resource.'
            }
        }, 409
    
    @app.errorhandler(422)
    def unprocessable_entity(error):
        return {
            'error': {
                'code': 'UNPROCESSABLE_ENTITY',
                'message': 'The request was well-formed but contains invalid data.'
            }
        }, 422
    
    @app.errorhandler(429)
    def rate_limit_exceeded(error):
        return {
            'error': {
                'code': 'RATE_LIMIT_EXCEEDED',
                'message': 'Too many requests. Please try again later.'
            }
        }, 429
    
    @app.errorhandler(500)
    def internal_server_error(error):
        app.logger.error(f'Internal server error: {error}')
        return {
            'error': {
                'code': 'INTERNAL_SERVER_ERROR',
                'message': 'An internal server error occurred. Please try again later.'
            }
        }, 500
    
    @app.errorhandler(503)
    def service_unavailable(error):
        return {
            'error': {
                'code': 'SERVICE_UNAVAILABLE',
                'message': 'The service is temporarily unavailable. Please try again later.'
            }
        }, 503
    
    app.logger.info('Error handlers registered')


def create_directories(app):
    """Create necessary directories for file uploads and logs."""
    directories = [
        app.config['UPLOAD_FOLDER'],
        app.config['THUMBNAIL_FOLDER'],
        os.path.dirname(app.config['LOG_FILE'])
    ]
    
    for directory in directories:
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
            app.logger.info(f'Created directory: {directory}')


@login_manager.user_loader
def load_user(user_id):
    """Load user by ID for Flask-Login."""
    # Import here to avoid circular imports
    from app.models import User
    return User.query.get(int(user_id))
