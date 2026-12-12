"""Extract text from PDF, DOCX, TXT or MD and split it into numbered clauses.

Same principle as DocParseAI: deterministic code around the model. Every clause keeps
its number and page, so a finding can point back to the exact place in the document.
"""
import io
import re

from docx import Document as DocxDocument
from pypdf import PdfReader

CLAUSE_RE = re.compile(r"^\s*(\d+(?:\.\d+)*)[.)]\s+(.*\S)")


def extract_pages(filename: str, data: bytes) -> list[str]:
    name = filename.lower()
    if name.endswith(".pdf"):
        return [page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages]
    if name.endswith(".docx"):
        doc = DocxDocument(io.BytesIO(data))
        return ["\n".join(p.text for p in doc.paragraphs)]
    return [data.decode("utf-8", errors="replace")]


def split_clauses(pages: list[str]) -> list[dict]:
    clauses: list[dict] = []
    for page_no, text in enumerate(pages, start=1):
        for line in text.splitlines():
            match = CLAUSE_RE.match(line)
            if match:
                clauses.append({"ref": match.group(1), "page": page_no, "text": match.group(2).strip()})
            elif clauses and line.strip():
                # Continuation line of the previous clause (PDF line wrapping)
                clauses[-1]["text"] += " " + line.strip()
    return clauses
