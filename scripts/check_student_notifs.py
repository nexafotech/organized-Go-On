import os, sys
sys.path.insert(0, os.path.abspath("."))
from app.core.security import create_access_token
from app.core.database import SessionLocal
from app.models.user import User
import requests

db = SessionLocal()
s = db.query(User).filter(User.username == '721025149003').first()
token = create_access_token(str(s.id), s.role.value)
res = requests.get('http://127.0.0.1:8000/api/v1/notifications/history?limit=10', headers={'Authorization': f'Bearer {token}'})
for item in res.json():
    print(item['id'], item['notification_type'], item['channel_id'], repr(item['title']), 'read=', item['is_read'], item['created_at'])
db.close()
