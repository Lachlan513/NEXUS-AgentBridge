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
                CREATE TABLE IF NOT EXISTS task_leases (
                    task TEXT PRIMARY KEY, generation INTEGER NOT NULL,
                    expires_at INTEGER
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
                WHERE tasks.status='queued' AND NOT EXISTS (SELECT 1 FROM task_leases WHERE task=tasks.id AND expires_at IS NOT NULL)
            """, (task, owner)).rowcount == 1
            if ok:
                self._event(db, task, "claim", owner)
            return ok

    def finish(self, task, owner, note=""):
        _label(task)
        _label(owner)
        with closing(self._connect()) as db, db:
            ok = db.execute("UPDATE tasks SET status='done', note=? WHERE id=? AND owner=? AND status='active' AND NOT EXISTS (SELECT 1 FROM task_leases WHERE task=tasks.id AND expires_at IS NOT NULL)",
                            (note, task, owner)).rowcount == 1
            if ok:
                self._event(db, task, "finish", owner, note)
            return ok

    def release(self, task, owner, note=""):
        """Return an unfinished task to the queue, retaining a recovery note."""
        _label(task)
        _label(owner)
        with closing(self._connect()) as db, db:
            ok = db.execute("UPDATE tasks SET owner='',status='queued',note=? WHERE id=? AND owner=? AND status='active' AND NOT EXISTS (SELECT 1 FROM task_leases WHERE task=tasks.id AND expires_at IS NOT NULL)",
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
            ok = db.execute("UPDATE tasks SET owner=?,note=? WHERE id=? AND owner=? AND status='active' AND NOT EXISTS (SELECT 1 FROM task_leases WHERE task=tasks.id AND expires_at IS NOT NULL)",
                            (target, note, task, owner)).rowcount == 1
            if ok:
                self._event(db, task, "transfer", owner, target)
            return ok

    @staticmethod
    def _now(db):
        return int(db.execute("SELECT strftime('%s','now')").fetchone()[0])

    @staticmethod
    def _ttl(ttl):
        if type(ttl) is not int or not 1 <= ttl <= 86400:
            raise ValueError("Lease TTL must be an integer from 1 to 86400 seconds")

    @staticmethod
    def _generation(generation):
        if type(generation) is not int or not 1 <= generation < 2**63:
            raise ValueError("Invalid lease generation")

    @staticmethod
    def _lease_dict(task, owner, generation, expires_at):
        return {"task": task, "owner": owner, "generation": generation, "expires_at": expires_at}

    def claim_lease(self, task, owner, ttl=300):
        """Claim a new/queued task or reclaim an expired leased task atomically.

        The generation fences subsequent ledger mutations, not external processes.
        An ordinary active (manual) task cannot be taken over automatically.
        """
        _label(task)
        _label(owner)
        self._ttl(ttl)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = self._now(db)
            row = db.execute("""
                SELECT t.status,l.generation,l.expires_at FROM tasks t
                LEFT JOIN task_leases l ON t.id=l.task WHERE t.id=?
            """, (task,)).fetchone()
            if row is not None:
                status, generation, expiry = row
                if status == "done" or (status == "active" and (expiry is None or expiry > now)):
                    return None
                if status not in ("active", "queued"):
                    return None
            else:
                status, generation, expiry = None, None, None
            next_generation = (generation or 0) + 1
            self._generation(next_generation)
            expires_at = now + ttl
            db.execute("""
                INSERT INTO tasks(id,owner,status) VALUES (?,?,'active')
                ON CONFLICT(id) DO UPDATE SET owner=excluded.owner,status='active'
            """, (task, owner))
            db.execute("""
                INSERT INTO task_leases(task,generation,expires_at) VALUES (?,?,?)
                ON CONFLICT(task) DO UPDATE SET generation=excluded.generation,expires_at=excluded.expires_at
            """, (task, next_generation, expires_at))
            self._event(db, task, "lease-reclaim" if status == "active" else "lease-claim",
                        owner, str(next_generation))
            return self._lease_dict(task, owner, next_generation, expires_at)

    def _valid_lease(self, db, task, owner, generation, now):
        return db.execute("""
            SELECT 1 FROM tasks t JOIN task_leases l ON t.id=l.task
            WHERE t.id=? AND t.owner=? AND t.status='active'
            AND l.generation=? AND l.expires_at>?
        """, (task, owner, generation, now)).fetchone() is not None

    def renew_lease(self, task, owner, generation, ttl=300):
        _label(task)
        _label(owner)
        self._generation(generation)
        self._ttl(ttl)
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = self._now(db)
            if not self._valid_lease(db, task, owner, generation, now):
                return None
            expires_at = now + ttl
            db.execute("UPDATE task_leases SET expires_at=? WHERE task=?", (expires_at, task))
            self._event(db, task, "lease-renew", owner, str(generation))
            return self._lease_dict(task, owner, generation, expires_at)

    def _end_lease(self, task, owner, generation, note, finish):
        _label(task)
        _label(owner)
        self._generation(generation)
        if not isinstance(note, str):
            raise ValueError("Note must be text")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not self._valid_lease(db, task, owner, generation, self._now(db)):
                return False
            db.execute("UPDATE tasks SET owner=?,status=?,note=? WHERE id=?",
                       (owner if finish else "", "done" if finish else "queued", note, task))
            db.execute("UPDATE task_leases SET expires_at=NULL WHERE task=?", (task,))
            self._event(db, task, "lease-finish" if finish else "lease-release",
                        owner, note)
            return True

    def finish_lease(self, task, owner, generation, note=""):
        return self._end_lease(task, owner, generation, note, True)

    def release_lease(self, task, owner, generation, note=""):
        return self._end_lease(task, owner, generation, note, False)

    def transfer_lease(self, task, owner, generation, target, ttl=300, note=""):
        _label(task)
        _label(owner)
        _label(target)
        self._generation(generation)
        self._ttl(ttl)
        if owner == target or not isinstance(note, str):
            raise ValueError("Transfer requires a different owner and text note")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = self._now(db)
            if not self._valid_lease(db, task, owner, generation, now):
                return None
            next_generation = generation + 1
            self._generation(next_generation)
            expires_at = now + ttl
            db.execute("UPDATE tasks SET owner=?,note=? WHERE id=?", (target, note, task))
            db.execute("UPDATE task_leases SET generation=?,expires_at=? WHERE task=?",
                       (next_generation, expires_at, task))
            self._event(db, task, "lease-transfer", owner, target)
            return self._lease_dict(task, target, next_generation, expires_at)

    def leases(self):
        """List outstanding leased tasks, including expired ones."""
        with closing(self._connect()) as db, db:
            now = self._now(db)
            rows = db.execute("""
                SELECT t.id,t.owner,l.generation,l.expires_at FROM tasks t
                JOIN task_leases l ON t.id=l.task
                WHERE t.status='active' AND l.expires_at IS NOT NULL ORDER BY t.id
            """).fetchall()
        return [{**self._lease_dict(*row), "expired": row[3] <= now} for row in rows]

    def status(self):
        """Non-sensitive aggregate task counts and outstanding lease expiry."""
        with closing(self._connect()) as db, db:
            db.execute("BEGIN")
            counts = dict(db.execute("SELECT status,COUNT(*) FROM tasks GROUP BY status"))
            now = self._now(db)
            leased, expired = db.execute("""
                SELECT COUNT(*), COALESCE(SUM(l.expires_at<=?),0)
                FROM tasks t JOIN task_leases l ON t.id=l.task
                WHERE t.status='active' AND l.expires_at IS NOT NULL
            """, (now,)).fetchone()
        return {"queued": counts.get("queued",0), "active": counts.get("active",0),
                "done": counts.get("done",0), "leased": leased, "expired_leases": expired}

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
