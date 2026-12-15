"""运行一次生成原创、可提取文字的两页 PDF。"""
from pathlib import Path
import pymupdf

with pymupdf.open() as pdf:
    for line in ("B-tree indexes help range queries.", "Cosine distance ranks vectors."):
        pdf.new_page().insert_text((72, 90), line, fontsize=16)
    pdf.save(str(Path(__file__).with_name("index.pdf")))
