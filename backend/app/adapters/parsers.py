import re
from io import BytesIO
from zipfile import ZipFile

from docx import Document
from pptx import Presentation
from pypdf import PdfReader


def blocks(raw, fmt, warnings):
    stream = BytesIO(raw)
    if fmt in ("docx", "pptx"):
        with ZipFile(stream) as archive:
            if sum(i.file_size for i in archive.infolist()) > 120_000_000:
                raise ValueError("Oversized Office document")
        stream.seek(0)
    if fmt in ("md", "txt"):
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("gb18030")
        if "\0" in text:
            raise ValueError("Binary file")
        title, group = None, []
        for i, line in enumerate(text.splitlines() + [""], 1):
            header = fmt == "md" and re.match(r"^#{1,6}\s+(.+)", line)
            if not line.strip() or header:
                if group:
                    yield "\n".join(group), "line", i - len(group), title
                    group = []
                if header:
                    title = header[1].strip()
            elif line.strip():
                group.append(line)
        return
    if fmt == "pdf":
        unit, label = "page", "页"
        texts = (p.extract_text() or "" for p in PdfReader(stream).pages)
    elif fmt == "docx":
        unit, label = "paragraph", "段"
        texts = (p.text for p in Document(stream).paragraphs)
    else:
        unit, label = "slide", "张幻灯片"
        texts = ("\n".join(s.text for s in slide.shapes if s.has_text_frame)
                 for slide in Presentation(stream).slides)
    for i, text in enumerate(texts, 1):
        if text.strip():
            yield text.strip(), unit, i, None
        elif unit != "paragraph":
            warnings.append(f"第 {i} {label}未提取到正文")


def split(block):
    text, unit, number, title = block
    offset = 0
    line = number
    while offset < len(text):
        end = min(offset + 500, len(text))
        if end < len(text):
            boundary = max(text.rfind(c, offset + 300, end) for c in "。！？\n")
            if boundary >= 0:
                end = boundary + 1
        part = text[offset:end]
        if part.strip():
            start = stop = number
            if unit == "line":
                leading = part[:len(part) - len(part.lstrip())]
                start = line + leading.count("\n")
                stop = line + part.rstrip().count("\n")
            yield part.strip(), dict(unit=unit, start=start, end=stop, title=title)
        if end == len(text):
            break
        line += text.count("\n", offset, end - 60)
        offset = end - 60
