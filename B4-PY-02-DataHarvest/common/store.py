"""Portable document repository; SQL parameters are never interpolated."""
import json, os, sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

def now():
    return datetime.now(timezone.utc).isoformat()

def uid():
    return str(uuid4())

class Store:
    def __init__(self, namespace, url=None):
        self.url = url or os.environ.get("DATABASE_URL", f"sqlite:///{namespace}.db")
        self.namespace = namespace
        self.pg = self.url.startswith(("postgresql://", "postgres://"))
        if not self.pg:
            path = self.url.removeprefix("sqlite:///")
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            self.path = path
        with self.connect() as c:
            c.execute("CREATE TABLE IF NOT EXISTS documents (namespace TEXT NOT NULL, kind TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(namespace,kind,id))")
    @contextmanager
    def connect(self):
        if self.pg:
            import psycopg
            c = psycopg.connect(self.url)
        else:
            c = sqlite3.connect(self.path, timeout=30)
            c.execute("PRAGMA busy_timeout=30000")
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()
    def sql(self, s):
        return s.replace("?", "%s") if self.pg else s
    def put(self, kind, item):
        with self.connect() as c:
            c.execute(self.sql("INSERT INTO documents(namespace,kind,id,payload) VALUES(?,?,?,?) ON CONFLICT(namespace,kind,id) DO UPDATE SET payload=excluded.payload"), (self.namespace,kind,item["id"],json.dumps(item,allow_nan=False)))
        return item
    def get(self, kind, key):
        with self.connect() as c:
            row = c.execute(self.sql("SELECT payload FROM documents WHERE namespace=? AND kind=? AND id=?"),(self.namespace,kind,key)).fetchone()
        return json.loads(row[0]) if row else None
    def all(self, kind):
        with self.connect() as c:
            rows = c.execute(self.sql("SELECT payload FROM documents WHERE namespace=? AND kind=? ORDER BY id"),(self.namespace,kind)).fetchall()
        return [json.loads(r[0]) for r in rows]
