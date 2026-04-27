"""Fix video file paths in database."""
import os
from app import create_app, db
from app.models import Video

app = create_app()

with app.app_context():
    videos = Video.query.all()
    for video in videos:
        # Update path from uploads/videos/filename to videos/filename
        if video.file_path.startswith('uploads/videos/'):
            old_path = video.file_path
            filename = os.path.basename(old_path)
            video.file_path = os.path.join('videos', filename)
            print(f"Updated: {old_path} -> {video.file_path}")
    
    db.session.commit()
    print(f"Updated {len(videos)} video paths")
