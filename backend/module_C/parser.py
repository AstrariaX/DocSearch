"""只解析内存中的文本层，不访问上传者提供的路径。"""
from threading import Lock

import pymupdf

from .schemas import TextPage

# FastAPI 的同步入口可能由多个工作线程并发调用。
_pdf_lock = Lock()


def _pdf_pages(data: bytes) -> list[TextPage]:
    try:
        with _pdf_lock, pymupdf.open(stream=data, filetype="pdf") as pdf:
            if not pdf.is_pdf or pdf.needs_pass or pdf.is_repaired:
                raise ValueError("PDF 已损坏或加密")
            return [TextPage(i, page.get_text()) for i, page in enumerate(pdf, 1)]
    except (RuntimeError, ValueError, pymupdf.mupdf.FzErrorBase) as exc:
        raise ValueError("无法读取 PDF 文本层") from exc


def parse_pages(file_bytes: bytes, filename: str) -> list[TextPage]:
    if not isinstance(file_bytes, bytes) or not 1 <= len(file_bytes) <= 20 * 1024**2:
        raise ValueError("文档须为 1 字节至 20 MiB")
    if not isinstance(filename, str):
        raise ValueError("文件名无效")
    name = filename.replace("\\", "/").split("/")[-1].strip()
    stem, _, suffix = name.rpartition(".")
    if not stem.strip() or len(name) > 255 or not name.isprintable():
        raise ValueError("文件名无效")
    if suffix.lower() == "txt":
        try:
            pages = [TextPage(None, file_bytes.decode("utf-8-sig"))]
        except UnicodeDecodeError as exc:
            raise ValueError("TXT 须使用 UTF-8 编码") from exc
    elif suffix.lower() == "pdf":
        pages = _pdf_pages(file_bytes)
    else:
        raise ValueError("仅支持 PDF 和 TXT")

    cleaned = []
    for page in pages:
        content = page.content.replace("\x00", "").strip()
        if content:
            cleaned.append(TextPage(page.page_no, content))
    if not cleaned:
        raise ValueError("文档没有可提取的文本")
    return cleaned
