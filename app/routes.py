"""
Web routes for serving HTML pages.
"""

from flask import Blueprint, render_template, send_from_directory, current_app
import os

# Create blueprint for web routes
web_bp = Blueprint('web', __name__)


@web_bp.route('/')
def index():
    """Home page with video grid."""
    return render_template('index.html')


@web_bp.route('/video/<int:video_id>')
def video_player(video_id):
    """Video player page."""
    return render_template('video_player.html', video_id=video_id)


@web_bp.route('/channel/<int:channel_id>')
def channel_page(channel_id):
    """Channel page."""
    return render_template('channel.html', channel_id=channel_id)


@web_bp.route('/rooms')
def rooms_list():
    """Rooms list page."""
    return render_template('rooms.html')


@web_bp.route('/room/<int:room_id>')
def room_page(room_id):
    """Room page."""
    return render_template('room.html', room_id=room_id)


@web_bp.route('/videos/<path:filename>')
def serve_video(filename):
    """Serve video files."""
    video_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(video_folder, filename)
