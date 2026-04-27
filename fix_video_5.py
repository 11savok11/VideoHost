from app import create_app, db
from app.models import Video

app = create_app()
with app.app_context():
    v = Video.query.get(5)
    if v:
        v.file_path = 'videos/6639920fdbd04249a1cc6febf274bc7e.mov'
        db.session.commit()
        print(f"Fixed video 5: {v.file_path}")
