"""Transactional local coordination ledger for trusted collaborators."""
import sqlite3
from contextlib import closing


def _label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected a nonempty text label")
    return value


class Ledger:
    """A durable shared SQLite file. Agent labels are not authentication."""

    def __init__(self, path):
        self.path = path
        with closing(self._connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY, owner TEXT NOT NULL,
                    status TEXT NOT NULL, note TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS events (
                    seq INTEGER PRIMARY KEY, task TEXT NOT NULL,
                    action TEXT NOT NULL, actor TEXT NOT NULL,
                    detail TEXT NOT NULL DEFAULT '',
                    timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS memory (
                    namespace TEXT NOT NULL, key TEXT NOT NULL,
                    value TEXT NOT NULL, PRIMARY KEY(namespace, key)
                );
                CREATE TABLE IF NOT EXISTS usage (
                    seq INTEGER PRIMARY KEY, agent TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL, output_tokens INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
            """)

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    @staticmethod
    def _event(db, task, action, actor, detail=""):
        db.execute("INSERT INTO events(task,action,actor,detail) VALUES (?,?,?,?)",
                   (task, action, actor, detail))

    def claim(self, task, owner):
        _label(task)
        _label(owner)
        with closing(self._connect()) as db, db:
            ok = db.execute("""
                INSERT INTO tasks(id,owner,status) VALUES (?,?,'active')
                ON CONFLICT(id) DO UPDATE SET owner=excluded.owner,status='active'
                WHERE tasks.status='queued'
            """, (task, owner)).rowcount == 1
            if ok:
                self._event(db, task, "claim", owner)
            return ok

    def finish(self, task, owner, note=""):
        _label(task)
        _label(owner)
        with closing(self._connect()) as db, db:
            ok = db.execute("UPDATE tasks SET status='done', note=? WHERE id=? AND owner=? AND status='active'",
                            (note, task, owner)).rowcount == 1
            if ok:
                self._event(db, task, "finish", owner, note)
            return ok

    def release(self, task, owner, note=""):
        """Return an unfinished task to the queue, retaining a recovery note."""
        _label(task)
        _label(owner)
        with closing(self._connect()) as db, db:
            ok = db.execute("UPDATE tasks SET owner='',status='queued',note=? WHERE id=? AND owner=? AND status='active'",
                            (note, task, owner)).rowcount == 1
            if ok:
                self._event(db, task, "release", owner, note)
            return ok

    def transfer(self, task, owner, target, note=""):
        """Atomically hand an active task to a different agent."""
        _label(task)
        _label(owner)
        _label(target)
        if owner == target:
            raise ValueError("Target must differ from owner")
        with closing(self._connect()) as db, db:
            ok = db.execute("UPDATE tasks SET owner=?,note=? WHERE id=? AND owner=? AND status='active'",
                            (target, note, task, owner)).rowcount == 1
            if ok:
                self._event(db, task, "transfer", owner, target)
            return ok

    def tasks(self):
        with closing(self._connect()) as db:
            return db.execute("SELECT id,owner,status,note FROM tasks ORDER BY id").fetchall()

    def events(self, task):
        _label(task)
        with closing(self._connect()) as db:
            return db.execute("SELECT seq,action,actor,detail,timestamp FROM events WHERE task=? ORDER BY seq",
                              (task,)).fetchall()

    def remember(self, namespace, key, value):
        _label(namespace)
        _label(key)
        if not isinstance(value, str):
            raise ValueError("Memory value must be text")
        with closing(self._connect()) as db, db:
            db.execute("INSERT INTO memory VALUES (?,?,?) ON CONFLICT(namespace,key) DO UPDATE SET value=excluded.value",
                       (namespace, key, value))

    def recall(self, namespace, key):
        with closing(self._connect()) as db:
            row = db.execute("SELECT value FROM memory WHERE namespace=? AND key=?",
                             (namespace, key)).fetchone()
            return None if row is None else row[0]

    def forget(self, namespace, key):
        with closing(self._connect()) as db, db:
            return db.execute("DELETE FROM memory WHERE namespace=? AND key=?",
                              (namespace, key)).rowcount == 1

    def record_usage(self, agent, input_tokens, output_tokens, source):
        """Record caller-supplied counts, not estimates or automatically metered usage."""
        _label(agent)
        _label(source)
        for count in (input_tokens, output_tokens):
            if type(count) is not int or count < 0 or count > 2**53-1:
                raise ValueError("Token counts must be nonnegative integers")
        with closing(self._connect()) as db, db:
            db.execute("INSERT INTO usage(agent,input_tokens,output_tokens,source) VALUES (?,?,?,?)",
                       (agent, input_tokens, output_tokens, source))

    def usage_summary(self):
        with closing(self._connect()) as db:
            return db.execute("""
                SELECT agent,source,COUNT(*),SUM(input_tokens),SUM(output_tokens)
                FROM usage GROUP BY agent,source ORDER BY agent,source
            """).fetchall()
