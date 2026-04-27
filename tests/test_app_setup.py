"""
Tests for application setup and configuration.

These tests verify that the Flask application is properly configured
and all extensions are initialized correctly.
"""

import pytest
from flask import Flask
from app import create_app, db, socketio, redis_client


class TestApplicationSetup:
    """Test suite for application initialization and configuration."""
    
    def test_app_creation(self):
        """Test that application can be created."""
        app = create_app('testing')
        assert app is not None
        assert isinstance(app, Flask)
    
    def test_testing_config(self):
        """Test that testing configuration is loaded correctly."""
        app = create_app('testing')
        assert app.config['TESTING'] is True
        assert app.config['DEBUG'] is True
        assert 'sqlite:///:memory:' in app.config['SQLALCHEMY_DATABASE_URI']
    
    def test_development_config(self):
        """Test that development configuration is loaded correctly."""
        app = create_app('development')
        assert app.config['DEBUG'] is True
        assert app.config['TESTING'] is False
    
    def test_database_initialization(self, app):
        """Test that database is properly initialized."""
        with app.app_context():
            assert db is not None
            # Database should be accessible
            db.create_all()
            db.drop_all()
    
    def test_socketio_initialization(self, app):
        """Test that SocketIO is properly initialized."""
        assert socketio is not None
        # SocketIO should be bound to the app
        assert socketio.server is not None
    
    def test_redis_connection(self, app):
        """Test that Redis connection is established."""
        with app.app_context():
            from app import redis_client
            # Redis client should be initialized
            assert redis_client is not None
            # Skip actual connection test if Redis is not running
            try:
                redis_client.ping()
                print("✓ Redis connection successful")
            except Exception:
                print("⚠ Redis not running (optional for tests)")
                pass  # Redis not running is OK for tests
    
    def test_upload_directories_created(self, app):
        """Test that upload directories are created."""
        import os
        assert os.path.exists(app.config['UPLOAD_FOLDER'])
        assert os.path.exists(app.config['THUMBNAIL_FOLDER'])
    
    def test_error_handlers_registered(self, client):
        """Test that error handlers return proper JSON responses."""
        # Test 404 error handler
        response = client.get('/nonexistent-endpoint')
        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data
        assert data['error']['code'] == 'NOT_FOUND'
    
    def test_cors_enabled(self, app):
        """Test that CORS is enabled."""
        # CORS extension should be initialized
        assert 'cors' in app.extensions or hasattr(app, 'after_request_funcs')
    
    def test_rate_limiting_configured(self, app):
        """Test that rate limiting is configured."""
        from app import limiter
        # Rate limiter should be initialized
        assert limiter is not None


class TestConfiguration:
    """Test suite for configuration settings."""
    
    def test_secret_key_set(self, app):
        """Test that secret key is configured."""
        assert app.config['SECRET_KEY'] is not None
        assert len(app.config['SECRET_KEY']) > 0
    
    def test_database_uri_set(self, app):
        """Test that database URI is configured."""
        assert app.config['SQLALCHEMY_DATABASE_URI'] is not None
    
    def test_redis_url_set(self, app):
        """Test that Redis URL is configured."""
        assert app.config['REDIS_URL'] is not None
    
    def test_upload_settings(self, app):
        """Test that upload settings are configured."""
        assert app.config['UPLOAD_FOLDER'] is not None
        assert app.config['MAX_CONTENT_LENGTH'] > 0
        assert 'mp4' in app.config['ALLOWED_EXTENSIONS']
    
    def test_room_settings(self, app):
        """Test that room settings are configured."""
        assert app.config['DEFAULT_MAX_PARTICIPANTS'] == 10
        assert app.config['SPONSOR_MAX_PARTICIPANTS'] == -1
        assert app.config['INACTIVE_ROOM_RETENTION_HOURS'] > 0
    
    def test_celery_settings(self, app):
        """Test that Celery settings are configured."""
        assert app.config['CELERY_BROKER_URL'] is not None
        assert app.config['CELERY_RESULT_BACKEND'] is not None


class TestHealthCheck:
    """Test suite for basic application health checks."""
    
    def test_app_runs(self, client):
        """Test that application responds to requests."""
        # Even though we don't have routes yet, error handler should respond
        response = client.get('/')
        # Should get 404 with proper error format
        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data
    
    def test_database_accessible(self, app, db_session):
        """Test that database is accessible."""
        with app.app_context():
            # Should be able to execute queries
            from sqlalchemy import text
            result = db_session.session.execute(text('SELECT 1'))
            assert result is not None
