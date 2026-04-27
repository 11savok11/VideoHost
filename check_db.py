"""Check database contents."""
from app import create_app, db
from app.models import User, Channel, Video

app = create_app()

with app.app_context():
    print("=== USERS ===")
    users = User.query.all()
    for user in users:
        print(f"ID: {user.id}, Username: {user.username}, Email: {user.email}")
    
    print("\n=== CHANNELS ===")
    channels = Channel.query.all()
    for channel in channels:
        print(f"ID: {channel.id}, Name: {channel.name}, Author ID: {channel.author_id}")
    
    print("\n=== VIDEOS ===")
    videos = Video.query.all()
    for video in videos:
        print(f"ID: {video.id}, Title: {video.title}, Channel ID: {video.channel_id}, Path: {video.file_path}")
