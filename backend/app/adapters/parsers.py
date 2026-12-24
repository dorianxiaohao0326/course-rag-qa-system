"""资料解析与切分。

支持 PDF 文本层、DOCX 段落与表格、PPTX 文本框/表格/备注、
Markdown 标题结构与纯文本。每个块保留原始位置，引用可回溯到
页 / 段 / 幻灯片 / 行。
"""
import re
from io import BytesIO
from zipfile import ZipFile

from docx import Document
from pptx import Presentation
from pypdf import PdfReader

MAX_CHUNK = 500
OVERLAP = 60


def _office_guard(stream):
    with ZipFile(stream) as archive:
        if sum(i.file_size for i in archive.infolist()) > 120_000_000:
            raise ValueError("Oversized Office document")
    stream.seek(0)


def _text_blocks(raw, fmt):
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
                title = re.sub(r"[*_`]+", "", header[1]).strip()
        else:
            group.append(line)


def _docx_texts(stream):
    document = Document(stream)
    for paragraph in document.paragraphs:
        yield paragraph.text
    # 表格内容单独成块，避免课程表/对比表这类关键信息丢失。
    for table in document.tables:
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cells):
                rows.append(" | ".join(cells))
        if rows:
            yield "\n".join(rows)


def _pptx_texts(stream):
    for slide in Presentation(stream).slides:
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame and shape.text.strip():
                parts.append(shape.text.strip())
            if shape.has_table:
                for row in shape.table.rows:
                    cells = [cell.text.strip() for cell in row.cells]
                    if any(cells):
                        parts.append(" | ".join(cells))
        if slide.has_notes_slide:
            notes = slide.notes_slide.placeholders[1].text.strip() \
                if len(slide.notes_slide.placeholders) > 1 else ""
            if notes:
                parts.append("备注：" + notes)
        yield "\n".join(parts)


def blocks(raw, fmt, warnings):
    stream = BytesIO(raw)
    if fmt in ("docx", "pptx"):
        _office_guard(stream)
    if fmt in ("md", "txt"):
        yield from _text_blocks(raw, fmt)
        return
    if fmt == "pdf":
        unit, label = "page", "页"
        texts = (p.extract_text() or "" for p in PdfReader(stream).pages)
    elif fmt == "docx":
        unit, label = "paragraph", "段"
        texts = _docx_texts(stream)
    else:
        unit, label = "slide", "张幻灯片"
        texts = _pptx_texts(stream)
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
        end = min(offset + MAX_CHUNK, len(text))
        if end < len(text):
            # 优先在句末/分号/换行处切分，避免把一句话拦腰截断。
            boundary = max(text.rfind(c, offset + 300, end) for c in "。！？；\n")
            if boundary >= 0:
                end = boundary + 1
            # 尾巴太短时并入当前块，避免产生几十字的小片段。
            if len(text) - end < 80:
                end = len(text)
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
        line += text.count("\n", offset, end - OVERLAP)
        offset = end - OVERLAP
