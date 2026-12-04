import sqlite3
from pathlib import Path

db = sqlite3.connect(r"E:\AI_MapleStory\wz_data\maple.sqlite")
schema = Path(r"E:\AI_MapleStory\tools\wz_import\schema.sql").read_text(encoding="utf-8")
db.executescript(schema)
db.commit()
tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
print("表:", tables)
db.close()
