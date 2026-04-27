"""
Initial database schema migration.

This migration creates all the core tables for the video hosting platform:
- users: Platform users with authentication
- channels: Content creator channels
- videos: Video content with access control
- subscriptions: Channel subscriptions with sponsor status
- rooms: Co-viewing rooms
- room_participants: Room participation tracking
- room_invitations: Room invitation management
- chat_messages: Room chat messages
- advertisements: Advertisement content
- notifications: User notifications

Created: Task 2.1
Requirements: 1.1, 3.1, 16.1, 17.1
"""

from app import db


def upgrade():
    """Apply the migration."""
    # Create all tables
    db.create_all()
    print("✓ Database tables created successfully")


def downgrade():
    """Revert the migration."""
    # Drop all tables
    db.drop_all()
    print("✓ Database tables dropped successfully")


if __name__ == '__main__':
    from app import create_app
    
    app = create_app()
    with app.app_context():
        print("Running initial schema migration...")
        upgrade()
        print("Migration completed!")
