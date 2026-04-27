#!/usr/bin/env python
"""
Database migration runner.

This script provides a simple interface for running database migrations.
Usage:
    python migrate.py upgrade    # Apply migrations
    python migrate.py downgrade  # Revert migrations
"""

import sys
import os
from app import create_app, db


def run_migration(action='upgrade'):
    """
    Run database migration.
    
    Args:
        action: 'upgrade' to apply migrations, 'downgrade' to revert
    """
    app = create_app()
    
    with app.app_context():
        if action == 'upgrade':
            print("Creating database tables...")
            db.create_all()
            print("✓ Database migration completed successfully!")
            print(f"✓ Database location: {app.config['SQLALCHEMY_DATABASE_URI']}")
        elif action == 'downgrade':
            print("Dropping database tables...")
            db.drop_all()
            print("✓ Database tables dropped successfully!")
        else:
            print(f"Unknown action: {action}")
            print("Usage: python migrate.py [upgrade|downgrade]")
            sys.exit(1)


if __name__ == '__main__':
    action = sys.argv[1] if len(sys.argv) > 1 else 'upgrade'
    run_migration(action)
