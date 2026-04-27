"""
Integration tests for the video hosting platform.

Tests complete user flows:
- Registration and login flow
- Channel creation and video upload flow
- Subscription flow
"""

import pytest
import io
from app.models import User, Channel, Video, Subscription


class TestRegistrationAndLoginFlow:
    """Test complete user registration and login flow."""
    
    def test_user_registration_and_login_flow(self, client, db_session):
        """
        Test complete flow: register user -> login -> get user info -> logout.
        
        Validates: Requirements 16.1, 16.2, 16.4
        """
        # Step 1: Register a new user
        register_response = client.post('/api/auth/register', json={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'password123'
        })
        
        assert register_response.status_code == 201
        register_data = register_response.get_json()
        assert register_data['username'] == 'testuser'
        assert register_data['email'] == 'test@example.com'
        assert 'id' in register_data
        user_id = register_data['id']
        
        # Step 2: Login with the registered user
        login_response = client.post('/api/auth/login', json={
            'username': 'testuser',
            'password': 'password123'
        })
        
        assert login_response.status_code == 200
        login_data = login_response.get_json()
        assert 'token' in login_data
        assert login_data['user']['id'] == user_id
        token = login_data['token']
        
        # Step 3: Get current user info
        me_response = client.get('/api/auth/me', headers={
            'Authorization': f'Bearer {token}'
        })
        
        assert me_response.status_code == 200
        me_data = me_response.get_json()
        assert me_data['id'] == user_id
        assert me_data['username'] == 'testuser'
        
        # Step 4: Logout
        logout_response = client.post('/api/auth/logout', headers={
            'Authorization': f'Bearer {token}'
        })
        
        assert logout_response.status_code == 200
        
        # Step 5: Verify token is invalid after logout
        me_response_after_logout = client.get('/api/auth/me', headers={
            'Authorization': f'Bearer {token}'
        })
        
        assert me_response_after_logout.status_code == 401
    
    def test_login_with_invalid_credentials(self, client, db_session):
        """
        Test login with invalid credentials fails.
        
        Validates: Requirements 16.3
        """
        # Register user
        client.post('/api/auth/register', json={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'password123'
        })
        
        # Try to login with wrong password
        login_response = client.post('/api/auth/login', json={
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        
        assert login_response.status_code == 401
        assert 'error' in login_response.get_json()


class TestChannelAndVideoFlow:
    """Test complete channel creation and video upload flow."""
    
    def test_channel_creation_and_video_upload_flow(self, client, db_session):
        """
        Test complete flow: register -> login -> create channel -> upload video -> get video.
        
        Validates: Requirements 1.1, 1.2, 1.3, 3.1, 3.2, 3.3
        """
        # Step 1: Register and login
        client.post('/api/auth/register', json={
            'username': 'author',
            'email': 'author@example.com',
            'password': 'password123'
        })
        
        login_response = client.post('/api/auth/login', json={
            'username': 'author',
            'password': 'password123'
        })
        token = login_response.get_json()['token']
        
        # Step 2: Create a channel
        channel_response = client.post('/api/channels', 
            headers={'Authorization': f'Bearer {token}'},
            json={
                'name': 'My Channel',
                'description': 'A test channel'
            }
        )
        
        assert channel_response.status_code == 201
        channel_data = channel_response.get_json()
        assert channel_data['name'] == 'My Channel'
        assert 'id' in channel_data
        channel_id = channel_data['id']
        
        # Step 3: Upload a video
        video_data = {
            'title': 'Test Video',
            'description': 'A test video',
            'duration': '120',
            'access_level': 'public',
            'has_ads': 'true'
        }
        
        # Create a fake video file
        video_file = (io.BytesIO(b'fake video content'), 'test.mp4')
        
        upload_response = client.post('/api/videos',
            headers={'Authorization': f'Bearer {token}'},
            data={**video_data, 'file': video_file},
            content_type='multipart/form-data'
        )
        
        assert upload_response.status_code == 201
        video_response_data = upload_response.get_json()
        assert video_response_data['title'] == 'Test Video'
        assert video_response_data['channel_id'] == channel_id
        assert 'id' in video_response_data
        video_id = video_response_data['id']
        
        # Step 4: Get video details
        get_video_response = client.get(f'/api/videos/{video_id}')
        
        assert get_video_response.status_code == 200
        get_video_data = get_video_response.get_json()
        assert get_video_data['id'] == video_id
        assert get_video_data['title'] == 'Test Video'
        
        # Step 5: Get channel videos
        channel_videos_response = client.get(f'/api/channels/{channel_id}/videos')
        
        assert channel_videos_response.status_code == 200
        channel_videos_data = channel_videos_response.get_json()
        assert len(channel_videos_data['videos']) == 1
        assert channel_videos_data['videos'][0]['id'] == video_id
    
    def test_video_deletion_flow(self, client, db_session):
        """
        Test video deletion flow.
        
        Validates: Requirements 1.4
        """
        # Setup: Create user, channel, and video
        client.post('/api/auth/register', json={
            'username': 'author',
            'email': 'author@example.com',
            'password': 'password123'
        })
        
        login_response = client.post('/api/auth/login', json={
            'username': 'author',
            'password': 'password123'
        })
        token = login_response.get_json()['token']
        
        client.post('/api/channels', 
            headers={'Authorization': f'Bearer {token}'},
            json={'name': 'My Channel', 'description': 'Test'}
        )
        
        video_file = (io.BytesIO(b'fake video content'), 'test.mp4')
        upload_response = client.post('/api/videos',
            headers={'Authorization': f'Bearer {token}'},
            data={
                'title': 'Test Video',
                'duration': '120',
                'file': video_file
            },
            content_type='multipart/form-data'
        )
        video_id = upload_response.get_json()['id']
        
        # Delete the video
        delete_response = client.delete(f'/api/videos/{video_id}',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert delete_response.status_code == 200
        
        # Verify video is deleted
        get_response = client.get(f'/api/videos/{video_id}')
        assert get_response.status_code == 404


class TestSubscriptionFlow:
    """Test complete subscription flow."""
    
    def test_subscription_flow(self, client, db_session):
        """
        Test complete subscription flow: subscribe -> check status -> unsubscribe.
        
        Validates: Requirements 4.1, 4.2, 4.3
        """
        # Setup: Create author with channel
        client.post('/api/auth/register', json={
            'username': 'author',
            'email': 'author@example.com',
            'password': 'password123'
        })
        
        author_login = client.post('/api/auth/login', json={
            'username': 'author',
            'password': 'password123'
        })
        author_token = author_login.get_json()['token']
        
        channel_response = client.post('/api/channels',
            headers={'Authorization': f'Bearer {author_token}'},
            json={'name': 'Author Channel', 'description': 'Test'}
        )
        channel_id = channel_response.get_json()['id']
        
        # Create subscriber
        client.post('/api/auth/register', json={
            'username': 'subscriber',
            'email': 'subscriber@example.com',
            'password': 'password123'
        })
        
        subscriber_login = client.post('/api/auth/login', json={
            'username': 'subscriber',
            'password': 'password123'
        })
        subscriber_token = subscriber_login.get_json()['token']
        
        # Step 1: Subscribe to channel
        subscribe_response = client.post(f'/api/channels/{channel_id}/subscribe',
            headers={'Authorization': f'Bearer {subscriber_token}'},
            json={}
        )
        
        assert subscribe_response.status_code == 201
        subscription_data = subscribe_response.get_json()
        assert subscription_data['channel_id'] == channel_id
        assert subscription_data['is_sponsor'] == False
        
        # Step 2: Get user subscriptions
        subscriptions_response = client.get('/api/users/me/subscriptions',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        assert subscriptions_response.status_code == 200
        subscriptions_data = subscriptions_response.get_json()
        assert len(subscriptions_data['subscriptions']) == 1
        assert subscriptions_data['subscriptions'][0]['channel_id'] == channel_id
        
        # Step 3: Unsubscribe
        unsubscribe_response = client.delete(f'/api/channels/{channel_id}/subscribe',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        assert unsubscribe_response.status_code == 200
        
        # Step 4: Verify no subscriptions
        subscriptions_after = client.get('/api/users/me/subscriptions',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        assert len(subscriptions_after.get_json()['subscriptions']) == 0
    
    def test_sponsor_upgrade_flow(self, client, db_session):
        """
        Test sponsor upgrade and downgrade flow.
        
        Validates: Requirements 5.1, 5.2, 5.3
        """
        # Setup: Create author with channel and subscriber
        client.post('/api/auth/register', json={
            'username': 'author',
            'email': 'author@example.com',
            'password': 'password123'
        })
        
        author_login = client.post('/api/auth/login', json={
            'username': 'author',
            'password': 'password123'
        })
        author_token = author_login.get_json()['token']
        
        channel_response = client.post('/api/channels',
            headers={'Authorization': f'Bearer {author_token}'},
            json={'name': 'Author Channel', 'description': 'Test'}
        )
        channel_id = channel_response.get_json()['id']
        
        client.post('/api/auth/register', json={
            'username': 'subscriber',
            'email': 'subscriber@example.com',
            'password': 'password123'
        })
        
        subscriber_login = client.post('/api/auth/login', json={
            'username': 'subscriber',
            'password': 'password123'
        })
        subscriber_token = subscriber_login.get_json()['token']
        
        # Subscribe first
        client.post(f'/api/channels/{channel_id}/subscribe',
            headers={'Authorization': f'Bearer {subscriber_token}'},
            json={}
        )
        
        # Step 1: Upgrade to sponsor
        sponsor_response = client.post(f'/api/channels/{channel_id}/sponsor',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        assert sponsor_response.status_code == 200
        sponsor_data = sponsor_response.get_json()
        assert sponsor_data['is_sponsor'] == True
        
        # Step 2: Verify sponsor status in subscriptions
        subscriptions_response = client.get('/api/users/me/subscriptions',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        subscriptions = subscriptions_response.get_json()['subscriptions']
        assert len(subscriptions) == 1
        assert subscriptions[0]['is_sponsor'] == True
        
        # Step 3: Downgrade from sponsor
        downgrade_response = client.delete(f'/api/channels/{channel_id}/sponsor',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        assert downgrade_response.status_code == 200
        downgrade_data = downgrade_response.get_json()
        assert downgrade_data['is_sponsor'] == False
    
    def test_video_access_control_flow(self, client, db_session):
        """
        Test video access control based on subscription status.
        
        Validates: Requirements 13.1, 13.2, 13.3, 5.4
        """
        # Setup: Create author with channel and sponsor-only video
        client.post('/api/auth/register', json={
            'username': 'author',
            'email': 'author@example.com',
            'password': 'password123'
        })
        
        author_login = client.post('/api/auth/login', json={
            'username': 'author',
            'password': 'password123'
        })
        author_token = author_login.get_json()['token']
        
        channel_response = client.post('/api/channels',
            headers={'Authorization': f'Bearer {author_token}'},
            json={'name': 'Author Channel', 'description': 'Test'}
        )
        channel_id = channel_response.get_json()['id']
        
        # Upload sponsor-only video
        video_file = (io.BytesIO(b'fake video content'), 'test.mp4')
        upload_response = client.post('/api/videos',
            headers={'Authorization': f'Bearer {author_token}'},
            data={
                'title': 'Sponsor Video',
                'duration': '120',
                'access_level': 'sponsor',
                'file': video_file
            },
            content_type='multipart/form-data'
        )
        video_id = upload_response.get_json()['id']
        
        # Create regular subscriber
        client.post('/api/auth/register', json={
            'username': 'subscriber',
            'email': 'subscriber@example.com',
            'password': 'password123'
        })
        
        subscriber_login = client.post('/api/auth/login', json={
            'username': 'subscriber',
            'password': 'password123'
        })
        subscriber_token = subscriber_login.get_json()['token']
        
        # Subscribe as regular subscriber
        client.post(f'/api/channels/{channel_id}/subscribe',
            headers={'Authorization': f'Bearer {subscriber_token}'},
            json={}
        )
        
        # Step 1: Try to access sponsor video as regular subscriber (should fail)
        stream_response = client.get(f'/api/videos/{video_id}/stream',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        assert stream_response.status_code == 403
        
        # Step 2: Upgrade to sponsor
        client.post(f'/api/channels/{channel_id}/sponsor',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        # Step 3: Try to access sponsor video as sponsor (should succeed)
        stream_response_sponsor = client.get(f'/api/videos/{video_id}/stream',
            headers={'Authorization': f'Bearer {subscriber_token}'}
        )
        
        assert stream_response_sponsor.status_code == 200
        stream_data = stream_response_sponsor.get_json()
        assert 'stream_url' in stream_data
        assert stream_data['has_ads'] == False  # Sponsors don't see ads
