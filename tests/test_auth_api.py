"""
Unit tests for authentication API endpoints.

Tests all authentication endpoints including:
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/logout
- GET /api/auth/me
"""

import pytest
import json
import fakeredis
from app import create_app, db
from app.models import User


@pytest.fixture
def app():
    """Create and configure a test application instance."""
    app = create_app('testing')
    
    # Replace Redis with fakeredis for testing
    import app as app_module
    app_module.redis_client = fakeredis.FakeStrictRedis()
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create a test client for the app."""
    return app.test_client()


@pytest.fixture
def sample_user(app):
    """Create a sample user for testing."""
    with app.app_context():
        user = User(
            username='testuser',
            email='test@example.com',
            is_author=False
        )
        user.set_password('password123')
        db.session.add(user)
        db.session.commit()
        
        # Refresh to get the ID
        db.session.refresh(user)
        user_id = user.id
        
    return user_id


class TestRegisterEndpoint:
    """Tests for POST /api/auth/register endpoint."""
    
    def test_register_success(self, client):
        """Test successful user registration."""
        response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'newuser',
                'email': 'newuser@example.com',
                'password': 'securepass123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = response.get_json()
        
        assert 'id' in data
        assert data['username'] == 'newuser'
        assert data['email'] == 'newuser@example.com'
        assert data['is_author'] is False
        assert 'created_at' in data
        assert 'password' not in data  # Password should never be returned
    
    def test_register_missing_username(self, client):
        """Test registration fails without username."""
        response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'email': 'test@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'username' in data['error']['message'].lower()
    
    def test_register_missing_email(self, client):
        """Test registration fails without email."""
        response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'testuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'email' in data['error']['message'].lower()
    
    def test_register_missing_password(self, client):
        """Test registration fails without password."""
        response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'testuser',
                'email': 'test@example.com'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'password' in data['error']['message'].lower()
    
    def test_register_no_body(self, client):
        """Test registration fails without request body."""
        response = client.post(
            '/api/auth/register',
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_register_duplicate_username(self, client, sample_user):
        """Test registration fails with duplicate username."""
        response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'testuser',  # Already exists
                'email': 'different@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 409
        data = response.get_json()
        assert 'error' in data
        assert 'username' in data['error']['message'].lower()
        assert 'exists' in data['error']['message'].lower()
    
    def test_register_duplicate_email(self, client, sample_user):
        """Test registration fails with duplicate email."""
        response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'differentuser',
                'email': 'test@example.com',  # Already exists
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 409
        data = response.get_json()
        assert 'error' in data
        assert 'email' in data['error']['message'].lower()
        assert 'exists' in data['error']['message'].lower()
    
    def test_register_empty_username(self, client):
        """Test registration fails with empty username."""
        response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': '',
                'email': 'test@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_register_whitespace_username(self, client):
        """Test registration fails with whitespace-only username."""
        response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': '   ',
                'email': 'test@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 422
        data = response.get_json()
        assert 'error' in data


class TestLoginEndpoint:
    """Tests for POST /api/auth/login endpoint."""
    
    def test_login_success(self, client, sample_user):
        """Test successful login with valid credentials."""
        response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'testuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert 'token' in data
        assert len(data['token']) > 0
        assert 'user' in data
        assert data['user']['username'] == 'testuser'
        assert data['user']['email'] == 'test@example.com'
        assert 'password' not in data['user']
    
    def test_login_invalid_username(self, client):
        """Test login fails with non-existent username."""
        response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'nonexistent',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
        assert data['error']['code'] == 'UNAUTHORIZED'
    
    def test_login_invalid_password(self, client, sample_user):
        """Test login fails with incorrect password."""
        response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'testuser',
                'password': 'wrongpassword'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
        assert data['error']['code'] == 'UNAUTHORIZED'
    
    def test_login_missing_username(self, client):
        """Test login fails without username."""
        response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'username' in data['error']['message'].lower()
    
    def test_login_missing_password(self, client):
        """Test login fails without password."""
        response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'testuser'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
        assert 'password' in data['error']['message'].lower()
    
    def test_login_no_body(self, client):
        """Test login fails without request body."""
        response = client.post(
            '/api/auth/login',
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_login_empty_credentials(self, client):
        """Test login fails with empty credentials."""
        response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': '',
                'password': ''
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data


class TestLogoutEndpoint:
    """Tests for POST /api/auth/logout endpoint."""
    
    def get_auth_token(self, client):
        """Helper to get an authentication token."""
        # Register and login
        client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'logoutuser',
                'email': 'logout@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'logoutuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        return response.get_json()['token']
    
    def test_logout_success(self, client):
        """Test successful logout."""
        token = self.get_auth_token(client)
        
        response = client.post(
            '/api/auth/logout',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'message' in data
        assert 'logged out' in data['message'].lower()
    
    def test_logout_no_auth_header(self, client):
        """Test logout fails without authorization header."""
        response = client.post('/api/auth/logout')
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
        assert data['error']['code'] == 'UNAUTHORIZED'
    
    def test_logout_invalid_token(self, client):
        """Test logout fails with invalid token."""
        response = client.post(
            '/api/auth/logout',
            headers={'Authorization': 'Bearer invalidtoken123'}
        )
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
    
    def test_logout_malformed_header(self, client):
        """Test logout fails with malformed authorization header."""
        response = client.post(
            '/api/auth/logout',
            headers={'Authorization': 'InvalidFormat'}
        )
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
    
    def test_logout_token_invalidated(self, client):
        """Test that token cannot be used after logout."""
        token = self.get_auth_token(client)
        
        # Logout
        client.post(
            '/api/auth/logout',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        # Try to use the same token
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 401


class TestGetCurrentUserEndpoint:
    """Tests for GET /api/auth/me endpoint."""
    
    def get_auth_token(self, client):
        """Helper to get an authentication token."""
        # Register and login
        client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'meuser',
                'email': 'me@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'meuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        return response.get_json()['token']
    
    def test_get_current_user_success(self, client):
        """Test getting current user information."""
        token = self.get_auth_token(client)
        
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        
        assert 'id' in data
        assert data['username'] == 'meuser'
        assert data['email'] == 'me@example.com'
        assert data['is_author'] is False
        assert 'created_at' in data
        assert 'password' not in data
    
    def test_get_current_user_no_auth(self, client):
        """Test getting current user fails without authentication."""
        response = client.get('/api/auth/me')
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
        assert data['error']['code'] == 'UNAUTHORIZED'
    
    def test_get_current_user_invalid_token(self, client):
        """Test getting current user fails with invalid token."""
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': 'Bearer invalidtoken'}
        )
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
    
    def test_get_current_user_malformed_header(self, client):
        """Test getting current user fails with malformed header."""
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': 'NotBearer token'}
        )
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data


class TestAuthenticationFlow:
    """Integration tests for complete authentication flows."""
    
    def test_complete_auth_flow(self, client):
        """Test complete registration -> login -> access -> logout flow."""
        # 1. Register
        register_response = client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'flowuser',
                'email': 'flow@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        assert register_response.status_code == 201
        
        # 2. Login
        login_response = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'flowuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        assert login_response.status_code == 200
        token = login_response.get_json()['token']
        
        # 3. Access protected endpoint
        me_response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        assert me_response.status_code == 200
        assert me_response.get_json()['username'] == 'flowuser'
        
        # 4. Logout
        logout_response = client.post(
            '/api/auth/logout',
            headers={'Authorization': f'Bearer {token}'}
        )
        assert logout_response.status_code == 200
        
        # 5. Verify token is invalid after logout
        me_after_logout = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        assert me_after_logout.status_code == 401
    
    def test_multiple_sessions(self, client):
        """Test that a user can have multiple active sessions."""
        # Register
        client.post(
            '/api/auth/register',
            data=json.dumps({
                'username': 'multiuser',
                'email': 'multi@example.com',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        
        # Login twice to get two tokens
        login1 = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'multiuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        token1 = login1.get_json()['token']
        
        login2 = client.post(
            '/api/auth/login',
            data=json.dumps({
                'username': 'multiuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        token2 = login2.get_json()['token']
        
        # Both tokens should be different
        assert token1 != token2
        
        # Both tokens should work
        response1 = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token1}'}
        )
        assert response1.status_code == 200
        
        response2 = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token2}'}
        )
        assert response2.status_code == 200
        
        # Logout one session
        client.post(
            '/api/auth/logout',
            headers={'Authorization': f'Bearer {token1}'}
        )
        
        # First token should be invalid
        response1_after = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token1}'}
        )
        assert response1_after.status_code == 401
        
        # Second token should still work
        response2_after = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token2}'}
        )
        assert response2_after.status_code == 200
