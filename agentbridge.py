"""Local task ownership and handoff ledger. No network or model calls."""
import sqlite3
from contextlib import closing

class Ledger:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, owner TEXT NOT NULL, status TEXT NOT NULL, note TEXT NOT NULL DEFAULT '')")

    def claim(self, task, owner):
        if not task.strip() or not owner.strip():
            raise ValueError("Task and owner are required")
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("INSERT OR IGNORE INTO tasks(id, owner, status) VALUES (?, ?, 'active')", (task, owner)).rowcount == 1

    def finish(self, task, owner, note=""):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("UPDATE tasks SET status='done', note=? WHERE id=? AND owner=? AND status='active'", (note, task, owner)).rowcount == 1

    def tasks(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT id, owner, status, note FROM tasks ORDER BY id").fetchall()
