"""
Unit tests for AuthService.

Tests user registration, authentication, and session management functionality.
"""

import pytest
from app import db
from app.models import User
from app.services import AuthService


@pytest.fixture
def auth_service(app, db_session, redis_mock):
    """Create AuthService instance for testing."""
    with app.app_context():
        yield AuthService()


@pytest.fixture
def sample_user(app, db_session, redis_mock):
    """Create a sample user for testing."""
    with app.app_context():
        user = User(username='testuser', email='test@example.com')
        user.set_password('password123')
        db.session.add(user)
        db.session.commit()
        yield user


class TestUserRegistration:
    """Tests for user registration functionality."""
    
    def test_register_user_success(self, app, auth_service, db_session, redis_mock):
        """Test successful user registration."""
        with app.app_context():
            user = auth_service.register_user(
                username='newuser',
                email='newuser@example.com',
                password='securepass123'
            )
            
            assert user is not None
            assert user.id is not None
            assert user.username == 'newuser'
            assert user.email == 'newuser@example.com'
            assert user.password_hash is not None
            assert user.password_hash != 'securepass123'  # Password should be hashed
            assert user.is_author is False
            assert user.created_at is not None
    
    def test_register_user_password_hashed(self, app, auth_service, db_session, redis_mock):
        """Test that password is hashed, not stored in plain text."""
        with app.app_context():
            password = 'mypassword'
            user = auth_service.register_user(
                username='hashtest',
                email='hash@example.com',
                password=password
            )
            
            # Password should be hashed
            assert user.password_hash != password
            # Should be able to verify the password
            assert user.check_password(password)
    
    def test_register_duplicate_username(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test that duplicate username raises error."""
        with app.app_context():
            with pytest.raises(ValueError, match="Username .* already exists"):
                auth_service.register_user(
                    username='testuser',  # Same as sample_user
                    email='different@example.com',
                    password='password123'
                )
    
    def test_register_duplicate_email(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test that duplicate email raises error."""
        with app.app_context():
            with pytest.raises(ValueError, match="Email .* already exists"):
                auth_service.register_user(
                    username='differentuser',
                    email='test@example.com',  # Same as sample_user
                    password='password123'
                )
    
    def test_register_empty_username(self, app, auth_service, db_session, redis_mock):
        """Test that empty username raises error."""
        with app.app_context():
            with pytest.raises(ValueError, match="Username cannot be empty"):
                auth_service.register_user(
                    username='',
                    email='test@example.com',
                    password='password123'
                )
    
    def test_register_whitespace_username(self, app, auth_service, db_session, redis_mock):
        """Test that whitespace-only username raises error."""
        with app.app_context():
            with pytest.raises(ValueError, match="Username cannot be empty"):
                auth_service.register_user(
                    username='   ',
                    email='test@example.com',
                    password='password123'
                )
    
    def test_register_empty_email(self, app, auth_service, db_session, redis_mock):
        """Test that empty email raises error."""
        with app.app_context():
            with pytest.raises(ValueError, match="Email cannot be empty"):
                auth_service.register_user(
                    username='testuser',
                    email='',
                    password='password123'
                )
    
    def test_register_empty_password(self, app, auth_service, db_session, redis_mock):
        """Test that empty password raises error."""
        with app.app_context():
            with pytest.raises(ValueError, match="Password cannot be empty"):
                auth_service.register_user(
                    username='testuser',
                    email='test@example.com',
                    password=''
                )
    
    def test_register_username_trimmed(self, app, auth_service, db_session, redis_mock):
        """Test that username is trimmed of whitespace."""
        with app.app_context():
            user = auth_service.register_user(
                username='  spaceuser  ',
                email='space@example.com',
                password='password123'
            )
            
            assert user.username == 'spaceuser'
    
    def test_register_email_trimmed(self, app, auth_service, db_session, redis_mock):
        """Test that email is trimmed of whitespace."""
        with app.app_context():
            user = auth_service.register_user(
                username='emailtest',
                email='  space@example.com  ',
                password='password123'
            )
            
            assert user.email == 'space@example.com'


class TestAuthentication:
    """Tests for authentication functionality."""
    
    def test_authenticate_valid_credentials(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test authentication with valid credentials."""
        with app.app_context():
            user = auth_service.authenticate('testuser', 'password123')
            
            assert user is not None
            assert user.id == sample_user.id
            assert user.username == 'testuser'
    
    def test_authenticate_invalid_password(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test authentication with invalid password."""
        with app.app_context():
            user = auth_service.authenticate('testuser', 'wrongpassword')
            
            assert user is None
    
    def test_authenticate_nonexistent_user(self, app, auth_service, db_session, redis_mock):
        """Test authentication with non-existent username."""
        with app.app_context():
            user = auth_service.authenticate('nonexistent', 'password123')
            
            assert user is None
    
    def test_authenticate_empty_username(self, app, auth_service, db_session, redis_mock):
        """Test authentication with empty username."""
        with app.app_context():
            user = auth_service.authenticate('', 'password123')
            
            assert user is None
    
    def test_authenticate_empty_password(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test authentication with empty password."""
        with app.app_context():
            user = auth_service.authenticate('testuser', '')
            
            assert user is None
    
    def test_authenticate_case_sensitive(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test that username is case-sensitive."""
        with app.app_context():
            user = auth_service.authenticate('TestUser', 'password123')
            
            assert user is None


class TestSessionManagement:
    """Tests for session creation and validation."""
    
    def test_create_session(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test session creation for authenticated user."""
        with app.app_context():
            token = auth_service.create_session(sample_user)
            
            assert token is not None
            assert len(token) > 0
            assert isinstance(token, str)
    
    def test_create_session_unique_tokens(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test that each session gets a unique token."""
        with app.app_context():
            token1 = auth_service.create_session(sample_user)
            token2 = auth_service.create_session(sample_user)
            
            assert token1 != token2
    
    def test_validate_session_valid_token(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test session validation with valid token."""
        with app.app_context():
            token = auth_service.create_session(sample_user)
            user = auth_service.validate_session(token)
            
            assert user is not None
            assert user.id == sample_user.id
            assert user.username == sample_user.username
    
    def test_validate_session_invalid_token(self, app, auth_service, db_session, redis_mock):
        """Test session validation with invalid token."""
        with app.app_context():
            user = auth_service.validate_session('invalid_token_12345')
            
            assert user is None
    
    def test_validate_session_empty_token(self, app, auth_service, db_session, redis_mock):
        """Test session validation with empty token."""
        with app.app_context():
            user = auth_service.validate_session('')
            
            assert user is None
    
    def test_validate_session_none_token(self, app, auth_service, db_session, redis_mock):
        """Test session validation with None token."""
        with app.app_context():
            user = auth_service.validate_session(None)
            
            assert user is None
    
    def test_terminate_session(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test session termination (logout)."""
        with app.app_context():
            # Create session
            token = auth_service.create_session(sample_user)
            
            # Verify session is valid
            user = auth_service.validate_session(token)
            assert user is not None
            
            # Terminate session
            result = auth_service.terminate_session(token)
            assert result is True
            
            # Verify session is no longer valid
            user = auth_service.validate_session(token)
            assert user is None
    
    def test_terminate_nonexistent_session(self, app, auth_service, db_session, redis_mock):
        """Test terminating a non-existent session."""
        with app.app_context():
            result = auth_service.terminate_session('nonexistent_token')
            
            assert result is False
    
    def test_terminate_empty_token(self, app, auth_service, db_session, redis_mock):
        """Test terminating with empty token."""
        with app.app_context():
            result = auth_service.terminate_session('')
            
            assert result is False
    
    def test_refresh_session(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test session refresh extends expiry."""
        with app.app_context():
            token = auth_service.create_session(sample_user)
            
            # Refresh session
            result = auth_service.refresh_session(token)
            assert result is True
            
            # Session should still be valid
            user = auth_service.validate_session(token)
            assert user is not None
    
    def test_refresh_nonexistent_session(self, app, auth_service, db_session, redis_mock):
        """Test refreshing a non-existent session."""
        with app.app_context():
            result = auth_service.refresh_session('nonexistent_token')
            
            assert result is False
    
    def test_refresh_empty_token(self, app, auth_service, db_session, redis_mock):
        """Test refreshing with empty token."""
        with app.app_context():
            result = auth_service.refresh_session('')
            
            assert result is False


class TestAuthenticationFlow:
    """Integration tests for complete authentication flows."""
    
    def test_complete_registration_login_logout_flow(self, app, auth_service, db_session, redis_mock):
        """Test complete user journey: register -> login -> logout."""
        with app.app_context():
            # Register
            user = auth_service.register_user(
                username='flowuser',
                email='flow@example.com',
                password='flowpass123'
            )
            assert user is not None
            
            # Authenticate
            auth_user = auth_service.authenticate('flowuser', 'flowpass123')
            assert auth_user is not None
            assert auth_user.id == user.id
            
            # Create session
            token = auth_service.create_session(auth_user)
            assert token is not None
            
            # Validate session
            session_user = auth_service.validate_session(token)
            assert session_user is not None
            assert session_user.id == user.id
            
            # Logout
            result = auth_service.terminate_session(token)
            assert result is True
            
            # Verify session is terminated
            session_user = auth_service.validate_session(token)
            assert session_user is None
    
    def test_multiple_sessions_same_user(self, app, auth_service, db_session, sample_user, redis_mock):
        """Test that a user can have multiple active sessions."""
        with app.app_context():
            # Create multiple sessions
            token1 = auth_service.create_session(sample_user)
            token2 = auth_service.create_session(sample_user)
            
            # Both should be valid
            user1 = auth_service.validate_session(token1)
            user2 = auth_service.validate_session(token2)
            
            assert user1 is not None
            assert user2 is not None
            assert user1.id == sample_user.id
            assert user2.id == sample_user.id
            
            # Terminate one session
            auth_service.terminate_session(token1)
            
            # First should be invalid, second still valid
            user1 = auth_service.validate_session(token1)
            user2 = auth_service.validate_session(token2)
            
            assert user1 is None
            assert user2 is not None
