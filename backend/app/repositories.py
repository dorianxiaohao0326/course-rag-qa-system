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
CREATE INDEX IF NOT EXISTS idx_documents_sha256 ON documents(sha256);
CREATE INDEX IF NOT EXISTS idx_chunks_document ON chunks(document_id, ordinal);
"""

DOCUMENT_COLUMNS = """
    d.id, filename, format, created_at,
    count(c.id) AS chunk_count,
    coalesce(sum(length(c.body)), 0) AS char_count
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
            return [dict(row) for row in db.execute(f"""
                SELECT {DOCUMENT_COLUMNS}
                FROM documents d JOIN chunks c ON c.document_id=d.id
                GROUP BY d.id ORDER BY created_at DESC, d.id DESC""")]

    def find_by_digest(self, digest):
        """按内容摘要找已导入的同一份资料，用于重复导入去重。"""
        with self.connect() as db:
            row = db.execute(f"""
                SELECT {DOCUMENT_COLUMNS}
                FROM documents d JOIN chunks c ON c.document_id=d.id
                WHERE d.sha256=? GROUP BY d.id
                ORDER BY created_at ASC LIMIT 1""", (digest,)).fetchone()
            return dict(row) if row else None

    def get_document(self, doc_id):
        with self.connect() as db:
            row = db.execute(f"""
                SELECT {DOCUMENT_COLUMNS}
                FROM documents d JOIN chunks c ON c.document_id=d.id
                WHERE d.id=? GROUP BY d.id""", (doc_id,)).fetchone()
            return dict(row) if row else None

    def list_chunks(self, doc_id, offset=0, limit=20):
        with self.connect() as db:
            total = db.execute(
                "SELECT count(*) FROM chunks WHERE document_id=?", (doc_id,)).fetchone()[0]
            rows = db.execute("""
                SELECT id AS chunk_id, ordinal, body AS text, location_json
                FROM chunks WHERE document_id=?
                ORDER BY ordinal LIMIT ? OFFSET ?""", (doc_id, limit, offset))
            chunks = []
            for row in rows:
                item = dict(row)
                item["location"] = json.loads(item.pop("location_json"))
                chunks.append(item)
            return total, chunks

    def stats(self):
        with self.connect() as db:
            row = db.execute("""
                SELECT (SELECT count(*) FROM documents) AS document_count,
                       (SELECT count(*) FROM chunks) AS chunk_count,
                       (SELECT coalesce(sum(length(body)),0) FROM chunks) AS total_chars,
                       (SELECT revision FROM corpus_state WHERE id=1) AS revision,
                       (SELECT max(created_at) FROM documents) AS latest_created_at
                """).fetchone()
            formats = {r[0]: r[1] for r in db.execute(
                "SELECT format, count(*) FROM documents GROUP BY format ORDER BY format")}
            return dict(row, formats=formats)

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
