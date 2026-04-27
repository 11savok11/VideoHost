"""
Application entry point for the video hosting platform.

This script starts the Flask development server with SocketIO support.
For production deployment, use a WSGI server like Gunicorn with eventlet/gevent.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from app import create_app, socketio, db

# Create application instance
app = create_app()


@app.cli.command()
def init_db():
    """Initialize the database."""
    with app.app_context():
        db.create_all()
        print('Database initialized successfully.')


@app.cli.command()
def drop_db():
    """Drop all database tables."""
    with app.app_context():
        if input('Are you sure you want to drop all tables? (yes/no): ').lower() == 'yes':
            db.drop_all()
            print('Database tables dropped.')
        else:
            print('Operation cancelled.')


@app.shell_context_processor
def make_shell_context():
    """Add database instance and models to Flask shell context."""
    from app import models
    return {
        'db': db,
        'app': app
    }


if __name__ == '__main__':
    # Run the application with SocketIO
    # For development only - use proper WSGI server in production
    socketio.run(
        app,
        host='127.0.0.1',
        port=5000,
        debug=app.config['DEBUG'],
        allow_unsafe_werkzeug=True
    )
