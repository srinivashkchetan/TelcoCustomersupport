"""Ingest and normalise NovaCell's three knowledge sources into Documents.

Sources (FR-3.1):
  1. Public FAQ            -> data/faq.csv
  2. Resolved tickets      -> data/tickets.db (SQLite)
  3. PDF user guide        -> data/telecom_guide.pdf

Re-ingestion happens on process start, so publishing content is "edit the
source + restart" — well within the freshness SLA for this reference build
(FR-3.3, §5.5). A production system would index incrementally behind the Ops
console; the Document shape here is what that index would store.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from pathlib import Path

from .config import Settings
from .models import Document, SourceType


# --------------------------------------------------------------------------- #
# FAQ
# --------------------------------------------------------------------------- #
def load_faq(path: Path) -> list[Document]:
    docs: list[Document] = []
    if not path.exists():
        return docs
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            qid = (row.get("id") or "").strip()
            question = (row.get("question") or "").strip()
            answer = (row.get("answer") or "").strip()
            category = (row.get("category") or "general").strip() or "general"
            if not question and not answer:
                continue
            docs.append(
                Document(
                    id=f"FAQ-{qid or len(docs) + 1}",
                    source_type=SourceType.FAQ,
                    title=f"FAQ: {question}",
                    # Include both the question and answer so retrieval can match
                    # on either the customer's phrasing or the answer content.
                    text=f"Q: {question}\nA: {answer}",
                    category=category,
                    citation="NovaCell FAQ",
                )
            )
    return docs


# --------------------------------------------------------------------------- #
# Resolved tickets
# --------------------------------------------------------------------------- #
def load_tickets(path: Path) -> list[Document]:
    docs: list[Document] = []
    if not path.exists():
        return docs
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT ticket_id, category, issue_type, description, resolution, status "
            "FROM tickets WHERE status = 'resolved'"
        ).fetchall()
    except sqlite3.Error:
        rows = []
    finally:
        conn.close()

    for row in rows:
        ticket_id = row["ticket_id"]
        issue = (row["issue_type"] or "").strip()
        description = (row["description"] or "").strip()
        resolution = (row["resolution"] or "").strip()
        docs.append(
            Document(
                id=ticket_id or f"TK-{len(docs) + 1}",
                source_type=SourceType.TICKET,
                title=f"Resolved ticket: {issue}",
                text=(
                    f"Issue: {issue}\n"
                    f"Customer reported: {description}\n"
                    f"How it was resolved: {resolution}"
                ),
                category=(row["category"] or "general").strip() or "general",
                citation=f"Resolved support ticket {ticket_id}",
            )
        )
    return docs


# --------------------------------------------------------------------------- #
# PDF user guide
# --------------------------------------------------------------------------- #
_HEADING_RE = re.compile(r"^\s*(\d+(?:\.\d+)*)[.)]?\s+([A-Z][^\n]{2,80})$")


def _extract_pdf_pages(path: Path) -> list[str]:
    """Return the text of each PDF page. Empty list if the PDF can't be read."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return []
    if not path.exists():
        return []

    pages: list[str] = []
    pdf = pdfium.PdfDocument(str(path))
    try:
        for page in pdf:
            textpage = page.get_textpage()
            try:
                pages.append(textpage.get_text_range())
            finally:
                textpage.close()
            page.close()
    finally:
        pdf.close()
    return pages


def _clean(text: str) -> str:
    # Collapse runs of whitespace but keep paragraph breaks meaningful.
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _chunk_page(text: str, max_chars: int = 700) -> list[str]:
    """Split one page into ~max_chars chunks on sentence boundaries."""
    text = _clean(text)
    if not text:
        return []
    # Sentence-ish split that keeps step markers ("Step 1 -") attached.
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if not sentence.strip():
            continue
        if len(current) + len(sentence) + 1 > max_chars and current:
            chunks.append(current.strip())
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current.strip():
        chunks.append(current.strip())
    return chunks


def load_guide(path: Path) -> list[Document]:
    docs: list[Document] = []
    pages = _extract_pdf_pages(path)
    for page_no, page_text in enumerate(pages, start=1):
        # Best-effort section label: the most recent heading-looking line.
        section = ""
        for line in page_text.splitlines():
            m = _HEADING_RE.match(line.strip())
            if m:
                section = m.group(2).strip()
                break
        for idx, chunk in enumerate(_chunk_page(page_text), start=1):
            label = section or f"page {page_no}"
            docs.append(
                Document(
                    id=f"GUIDE-p{page_no}-{idx}",
                    source_type=SourceType.GUIDE,
                    title=f"User guide: {label}",
                    text=chunk,
                    category="guide",
                    citation=f"NovaCell User Guide (p.{page_no})",
                )
            )
    return docs


# --------------------------------------------------------------------------- #
# Combined corpus
# --------------------------------------------------------------------------- #
def load_corpus(settings: Settings) -> list[Document]:
    """Ingest all three sources into a single list of Documents."""
    corpus: list[Document] = []
    corpus.extend(load_faq(settings.faq_path))
    corpus.extend(load_tickets(settings.tickets_path))
    corpus.extend(load_guide(settings.guide_path))
    return corpus
