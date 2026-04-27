"""
Property-based tests for User model.

Uses Hypothesis to test universal properties of user registration and authentication
across a wide range of inputs.
"""

import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from app import create_app, db
from app.models import User


# Custom strategies for generating valid user data
username_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='_-'),
    min_size=3,
    max_size=80
).filter(lambda x: x and not x.isspace())

email_strategy = st.emails()

password_strategy = st.text(min_size=1, max_size=128)


class TestUserRegistrationProperties:
    """Property-based tests for user registration."""
    
    @given(
        username=username_strategy,
        email=email_strategy,
        password=password_strategy
    )
    @settings(
        max_examples=5,
        deadline=5000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @pytest.mark.property_test
    def test_property_31_user_registration_with_secure_credentials(
        self, db_session, username, email, password
    ):
        """
        Property 31: User Registration with Secure Credentials
        
        **Validates: Requirements 16.1**
        
        For any new user registration, the system should create an account
        with the password hashed (not stored in plain text).
        
        This property verifies that:
        1. A user can be created with any valid username, email, and password
        2. The password is NEVER stored in plain text
        3. The stored password_hash is different from the original password
        4. The password can be verified using check_password method
        """
        # Create user with the generated credentials
        user = User(
            username=username,
            email=email,
            is_author=False
        )
        user.set_password(password)
        
        # Property 1: Password is NEVER stored in plain text
        assert user.password_hash != password, \
            f"Password must be hashed, not stored as plain text. " \
            f"password_hash should not equal the original password"
        
        # Property 2: Password hash should be a non-empty string
        assert user.password_hash is not None, "Password hash should not be None"
        assert len(user.password_hash) > 0, "Password hash should not be empty"
        assert isinstance(user.password_hash, str), "Password hash should be a string"
        
        # Property 3: The correct password should verify successfully
        assert user.check_password(password) is True, \
            "The original password should verify successfully against the hash"
        
        # Property 4: An incorrect password should NOT verify
        # We need to ensure we test with a different password
        if len(password) > 0:
            wrong_password = password + "wrong"
        else:
            wrong_password = "wrong"
        
        assert user.check_password(wrong_password) is False, \
            "An incorrect password should not verify against the hash"
        
        # Property 5: Username and email are stored correctly
        assert user.username == username, "Username should be stored correctly"
        assert user.email == email, "Email should be stored correctly"
        
        # Now test database persistence
        db_session.session.add(user)
        db_session.session.commit()
        
        # Property 6: User is created successfully with a unique ID
        assert user.id is not None, "User should have a unique ID after creation"
        
        # Property 7: User has a creation timestamp
        assert user.created_at is not None, "User should have a creation timestamp"
        
        # Property 8: Password remains hashed after database round-trip
        user_id = user.id
        db_session.session.expire_all()
        retrieved_user = db_session.session.get(User, user_id)
        assert retrieved_user is not None, "User should be retrievable from database"
        assert retrieved_user.password_hash != password, \
            "Password should still be hashed after database retrieval"
        assert retrieved_user.check_password(password) is True, \
            "Password should still verify correctly after database retrieval"
        
        # Clean up for next iteration
        db_session.session.delete(retrieved_user)
        db_session.session.commit()
