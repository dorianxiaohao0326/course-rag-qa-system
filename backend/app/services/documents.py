from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4

from ..adapters.parsers import blocks, split
from ..domain import Problem, invalid

FORMATS = ("pdf", "pptx", "docx", "txt", "md")
MAX_BYTES = 20_000_000


class DocumentService:
    def __init__(self, repo):
        self.repo = repo

    def ingest(self, filename, stream):
        filename = filename.replace(chr(92), "/").split("/")[-1].strip()
        if len(filename) > 255:
            invalid("文件名过长", "file")
        fmt = filename.rpartition(".")[2].lower()
        if fmt not in FORMATS or "." not in filename:
            raise Problem(415, "UNSUPPORTED_FORMAT", "请使用 PDF、PPTX、DOCX、MD 或 TXT，旧版 Office 请先另存为新版", "file")
        raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise Problem(413, "FILE_TOO_LARGE", "文件不能超过 20 MB", "file")
        if not raw:
            raise Problem(422, "NO_TEXT", "文件为空，没有可读取的正文", "file")

        # 内容去重：同一份资料重复导入直接返回已有记录，不重复切分入库。
        digest = sha256(raw).hexdigest()
        existing = self.repo.find_by_digest(digest)
        if existing:
            return dict(document=existing, duplicate=True,
                        warnings=[f"已存在相同内容的资料「{existing['filename']}」，未重复导入"])

        warnings = []
        try:
            chunks = [c for b in blocks(raw, fmt, warnings) for c in split(b)]
        except Exception as exc:
            raise Problem(422, "PARSE_FAILED", "无法解析，请检查文件格式、编码或加密状态", "file") from exc
        if not chunks:
            raise Problem(422, "NO_TEXT", "没有可读取的正文，请使用文本版或先进行 OCR", "file")
        doc = dict(id=uuid4().hex, filename=filename, format=fmt, chunk_count=len(chunks),
                   char_count=sum(len(text) for text, _ in chunks),
                   created_at=datetime.now(timezone.utc).isoformat())
        return dict(document=self.repo.save(doc, digest, chunks), duplicate=False,
                    warnings=warnings)

    def list_documents(self):
        return self.repo.list_documents()

    def detail(self, doc_id, offset=0, limit=20):
        if type(offset) is not int or offset < 0:
            invalid("offset 必须是非负整数", "offset")
        if type(limit) is not int or not 1 <= limit <= 100:
            invalid("limit 必须是 1 至 100 的整数", "limit")
        document = self.repo.get_document(doc_id)
        if not document:
            raise Problem(404, "DOCUMENT_NOT_FOUND", "资料已不存在")
        total, chunks = self.repo.list_chunks(doc_id, offset, limit)
        return dict(document=document, chunks=chunks, total=total,
                    offset=offset, limit=limit)

    def stats(self):
        return self.repo.stats()

    def delete(self, doc_id):
        if not self.repo.delete(doc_id):
            raise Problem(404, "DOCUMENT_NOT_FOUND", "资料已不存在")
        return dict(deleted_id=doc_id)
