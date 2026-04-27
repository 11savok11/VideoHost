"""
Pytest configuration and fixtures for the test suite.

This module provides common fixtures used across all tests.
"""

import pytest
import fakeredis
from app import create_app, db, socketio


@pytest.fixture(scope='session')
def app():
    """Create application instance for testing."""
    app = create_app('testing')
    return app


@pytest.fixture(scope='function')
def client(app, redis_mock):
    """Create test client for making HTTP requests."""
    return app.test_client()


@pytest.fixture(scope='function')
def db_session(app):
    """
    Create a database session for testing.
    
    This fixture creates all tables before each test and drops them after.
    """
    with app.app_context():
        db.create_all()
        yield db
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope='function')
def redis_mock(app, monkeypatch):
    """
    Provide a fake Redis client for testing.
    
    This fixture replaces the real Redis client with fakeredis.
    """
    fake_redis = fakeredis.FakeStrictRedis()
    
    # Monkey patch the redis_client in the app module
    import app as app_module
    monkeypatch.setattr(app_module, 'redis_client', fake_redis)
    
    return fake_redis


@pytest.fixture(scope='function')
def socketio_client(app):
    """Create SocketIO test client for WebSocket testing."""
    return socketio.test_client(app, flask_test_client=app.test_client())


@pytest.fixture
def runner(app):
    """Create CLI test runner."""
    return app.test_cli_runner()
