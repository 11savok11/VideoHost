"""Update all video paths in database."""
import os
from app import create_app, db
from app.models import Video

app = create_app()

with app.app_context():
    videos = Video.query.all()
    for video in videos:
        if video.file_path.startswith('uploads/videos'):
            old_path = video.file_path
            filename = os.path.basename(old_path)
            video.file_path = os.path.join('videos', filename)
            print(f"Updated video {video.id}: {old_path} -> {video.file_path}")
    
    db.session.commit()
    print(f"\nUpdated {len(videos)} video paths")
