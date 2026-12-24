from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4

from ..adapters.parsers import blocks, split
from ..domain import Problem


class DocumentService:
    def __init__(self, repo):
        self.repo = repo

    def ingest(self, filename, stream):
        filename = filename.replace(chr(92), "/").split("/")[-1].strip()
        fmt = filename.rpartition(".")[2].lower()
        if fmt not in ("pdf", "pptx", "docx", "txt", "md") or "." not in filename:
            raise Problem(415, "UNSUPPORTED_FORMAT", "请使用 PDF、PPTX、DOCX、MD 或 TXT，旧版 Office 请先另存为新版", "file")
        raw = stream.read(20_000_001)
        if len(raw) > 20_000_000:
            raise Problem(413, "FILE_TOO_LARGE", "文件不能超过 20 MB", "file")
        warnings = []
        try:
            chunks = [c for b in blocks(raw, fmt, warnings) for c in split(b)]
        except Exception as exc:
            raise Problem(422, "PARSE_FAILED", "无法解析，请检查文件格式、编码或加密状态", "file") from exc
        if not chunks:
            raise Problem(422, "NO_TEXT", "没有可读取的正文，请使用文本版或先进行 OCR", "file")
        doc = dict(id=uuid4().hex, filename=filename, format=fmt, chunk_count=len(chunks),
                   created_at=datetime.now(timezone.utc).isoformat())
        return dict(document=self.repo.save(doc, sha256(raw).hexdigest(), chunks), warnings=warnings)

    def list_documents(self):
        return self.repo.list_documents()

    def delete(self, doc_id):
        if not self.repo.delete(doc_id):
            raise Problem(404, "DOCUMENT_NOT_FOUND", "资料已不存在")
        return dict(deleted_id=doc_id)
