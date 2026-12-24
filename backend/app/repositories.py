import json
import sqlite3
from contextlib import closing, contextmanager
from uuid import uuid4

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
 id TEXT PRIMARY KEY NOT NULL, filename TEXT NOT NULL,
 format TEXT NOT NULL CHECK(format IN ('pdf','pptx','docx','md','txt')),
 sha256 TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
 id TEXT PRIMARY KEY NOT NULL,
 document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
 ordinal INTEGER NOT NULL CHECK(ordinal>=1),
 body TEXT NOT NULL CHECK(length(trim(body))>0),
 location_json TEXT NOT NULL, UNIQUE(document_id,ordinal)
);
CREATE TABLE IF NOT EXISTS corpus_state (
 id INTEGER PRIMARY KEY CHECK(id=1),
 revision INTEGER NOT NULL CHECK(revision>=0)
);
INSERT OR IGNORE INTO corpus_state VALUES(1,0);
"""


class SQLiteRepository:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            yield db

    def save(self, doc, digest, chunks):
        with self.connect() as db:
            db.execute("INSERT INTO documents VALUES(?,?,?,?,?)",
                       (doc["id"], doc["filename"], doc["format"], digest, doc["created_at"]))
            db.executemany("INSERT INTO chunks VALUES(?,?,?,?,?)", (
                (uuid4().hex, doc["id"], i, text, json.dumps(loc))
                for i, (text, loc) in enumerate(chunks, 1)))
            db.execute("UPDATE corpus_state SET revision=revision+1")
        return doc

    def delete(self, doc_id):
        with self.connect() as db:
            if not db.execute("DELETE FROM documents WHERE id=?", (doc_id,)).rowcount:
                return False
            db.execute("UPDATE corpus_state SET revision=revision+1")
            return True

    def list_documents(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute("""
                SELECT d.id,filename,format,created_at,count(c.id) chunk_count
                FROM documents d JOIN chunks c ON c.document_id=d.id
                GROUP BY d.id ORDER BY created_at DESC""")]

    def snapshot(self, previous=None):
        with self.connect() as db:
            db.execute("BEGIN")
            revision = db.execute("SELECT revision FROM corpus_state").fetchone()[0]
            if previous == revision:
                return revision, None
            rows = db.execute("""SELECT c.id chunk_id,document_id,filename,ordinal,
                body text,location_json FROM chunks c JOIN documents d ON d.id=c.document_id""")
            chunks = []
            for row in rows:
                item = dict(row)
                item["location"] = json.loads(item.pop("location_json"))
                chunks.append(item)
            return revision, chunks
