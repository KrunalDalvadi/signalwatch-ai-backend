from app.database.session import get_session
from app.database.models.snapshot import Snapshot
from app.services.process_diff import process_and_store_diff

db = get_session()

old = db.query(Snapshot).order_by(Snapshot.created_at.asc()).first()
new = db.query(Snapshot).order_by(Snapshot.created_at.desc()).first()

if not old or not new or old.id == new.id:
    print("ℹ️ Not enough snapshots to diff")
else:
    result = process_and_store_diff(old, new)
    print(result)

db.close()
