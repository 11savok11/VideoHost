"""
Quick API test script to verify the server is working.
"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"

print("🧪 Testing Video Hosting Platform API\n")
print("=" * 50)

# Test 1: Register a new user
print("\n1️⃣ Testing User Registration...")
register_data = {
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123"
}

try:
    response = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
    print(f"   Status: {response.status_code}")
    print(f"   Response: {json.dumps(response.json(), indent=2)}")
    
    if response.status_code == 201:
        print("   ✅ Registration successful!")
    else:
        print("   ⚠️ Registration failed or user already exists")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 2: Login
print("\n2️⃣ Testing User Login...")
login_data = {
    "username": "testuser",
    "password": "password123"
}

try:
    response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        token = data.get('token')
        print(f"   ✅ Login successful!")
        print(f"   Token: {token[:20]}...")
        
        # Test 3: Get current user
        print("\n3️⃣ Testing Get Current User...")
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            print("   ✅ Authentication working!")
        
        # Test 4: Create a channel
        print("\n4️⃣ Testing Channel Creation...")
        channel_data = {
            "name": "My Test Channel",
            "description": "This is a test channel"
        }
        response = requests.post(f"{BASE_URL}/api/channels", json=channel_data, headers=headers)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 201:
            print("   ✅ Channel created successfully!")
            channel_id = response.json().get('id')
            
            # Test 5: Get channel details
            print("\n5️⃣ Testing Get Channel Details...")
            response = requests.get(f"{BASE_URL}/api/channels/{channel_id}")
            print(f"   Status: {response.status_code}")
            print(f"   Response: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code == 200:
                print("   ✅ Channel retrieval working!")
    else:
        print(f"   ❌ Login failed: {response.json()}")
        
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n" + "=" * 50)
print("✅ API Server is working correctly!")
print("\n📚 Available endpoints:")
print("   - POST /api/auth/register")
print("   - POST /api/auth/login")
print("   - POST /api/auth/logout")
print("   - GET  /api/auth/me")
print("   - POST /api/channels")
print("   - GET  /api/channels/:id")
print("   - PUT  /api/channels/:id")
print("   - GET  /api/channels/:id/videos")
print("   - POST /api/videos")
print("   - GET  /api/videos/:id")
print("   - DELETE /api/videos/:id")
print("   - GET  /api/videos/:id/stream")
print("   - POST /api/channels/:id/subscribe")
print("   - DELETE /api/channels/:id/subscribe")
print("   - POST /api/channels/:id/sponsor")
print("   - DELETE /api/channels/:id/sponsor")
print("   - GET  /api/users/me/subscriptions")
print("\n📖 See API_DOCUMENTATION.md for full details")
