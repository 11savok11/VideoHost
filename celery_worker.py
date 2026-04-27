"""
Celery worker configuration for background task processing.

This module configures Celery for handling asynchronous tasks like
video processing, thumbnail generation, and room cleanup.

To start the worker:
    celery -A celery_worker.celery worker --loglevel=info
"""

import os
from dotenv import load_dotenv
from celery import Celery

# Load environment variables
load_dotenv()

from app import create_app

# Create Flask app
app = create_app()

# Configure Celery
celery = Celery(
    app.import_name,
    broker=app.config['CELERY_BROKER_URL'],
    backend=app.config['CELERY_RESULT_BACKEND']
)

# Update Celery config from Flask config
celery.conf.update(app.config)

# Set Flask app context for tasks
class ContextTask(celery.Task):
    """Base task class that runs within Flask application context."""
    
    def __call__(self, *args, **kwargs):
        with app.app_context():
            return self.run(*args, **kwargs)

celery.Task = ContextTask


# Import tasks here (will be implemented in subsequent tasks)
# from app.tasks import process_video, generate_thumbnail, cleanup_inactive_rooms
