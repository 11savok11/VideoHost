"""
WebSocket event handlers for real-time communication.

This module imports and registers all WebSocket event handlers:
- Connection/disconnection handlers
- Room join/leave handlers
- Chat message handlers
- Playback synchronization handlers
"""

# Import event handlers to register them with socketio
from app.websocket import room_events
