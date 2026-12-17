import time
import sys
import os

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models import FacultySubstitution
from app.services.notification_service import NotificationService

db = SessionLocal()
t0 = time.time()
print(f"[{time.time()-t0:.2f}s] Querying sub 1...", flush=True)
sub = db.query(FacultySubstitution).filter(FacultySubstitution.id == 1).first()
print(f"[{time.time()-t0:.2f}s] Sub 1: {sub.id if sub else None}", flush=True)

if sub:
    print(f"[{time.time()-t0:.2f}s] Calling dispatch_substitution_cancelled...", flush=True)
    res = NotificationService.dispatch_substitution_cancelled(db, 1)
    print(f"[{time.time()-t0:.2f}s] Dispatch cancelled result: {res}", flush=True)

db.close()
