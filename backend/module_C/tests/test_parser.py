import pytest
import pymupdf

from backend.config import ROOT
from backend.module_C import parser, service
from backend.module_C.schemas import TextPage


def test_bom_nul_and_path():
    raw = "\ufeff 甲\x00乙\n丙 ".encode()
    assert parser.parse_pages(raw, r"C:\fakepath\笔记.TxT") == [TextPage(None, "甲乙\n丙")]


def test_sample_pages():
    pdf = (ROOT / "fixtures/index.pdf").read_bytes()
    pages = parser.parse_pages(pdf, "index.PDF")
    assert [p.page_no for p in pages] == [1, 2]
    assert "Cosine" in pages[1].content


def test_physical_page_numbers():
    with pymupdf.open() as doc:
        doc.new_page().insert_text((60, 60), "first")
        doc.new_page()
        doc.new_page().insert_text((60, 60), "last")
        raw = doc.tobytes()
    assert parser.parse_pages(raw, "a.pdf") == [TextPage(1, "first"), TextPage(3, "last")]


def test_empty_pdf():
    with pymupdf.open() as doc:
        doc.new_page()
        with pytest.raises(ValueError):
            service.prepare_chunks(doc.tobytes(), "blank.pdf")


@pytest.mark.parametrize("raw, name", [
    (b"", "a.txt"), (b"\x00 \r\n", "a.txt"), (b"\xff", "a.txt"),
    (b"%PDF-broken", "bad.pdf"), (b"text", "a.doc"), (b"x", ".txt"),
    (b"x", "a\tb.txt"), (b"x", "a" * 252 + ".txt"),
])
def test_reject_before_inference(raw, name, monkeypatch):
    monkeypatch.setattr(service.embeddings, "encode_pages", lambda _: pytest.fail("调用了模型"))
    with pytest.raises(ValueError):
        service.prepare_chunks(raw, name)


def test_file_limit():
    with pytest.raises(ValueError):
        parser.parse_pages(b"x" * (20 * 1024**2 + 1), "big.txt")
