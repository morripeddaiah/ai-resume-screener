"""Multi-format resume text extraction and metadata parsing."""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Optional

from docx import Document
from pypdf import PdfReader

DEGREE_PATTERNS = [
    ("Ph.D", r"\bph\.?d\b|\bdoctorate\b"),
    ("M.Tech / M.E.", r"\bm\.?\s?tech\b|\bm\.?\s?e\b"),
    ("M.S. / M.Sc", r"\bm\.?\s?s\.?\b|\bm\.?\s?sc\b|\bmaster of science\b"),
    ("MCA", r"\bmca\b|\bmaster of computer applications\b"),
    ("MBA", r"\bmba\b"),
    ("B.Tech / B.E.", r"\bb\.?\s?tech\b|\bb\.?\s?e\.?\b|\bbachelor of technology\b|\bbachelor of engineering\b"),
    ("B.S. / B.Sc", r"\bb\.?\s?s\.?\b|\bb\.?\s?sc\b|\bbachelor of science\b"),
    ("BCA", r"\bbca\b|\bbachelor of computer applications\b"),
]

EXPERIENCE_REGEX = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)?",
    re.IGNORECASE,
)


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    """Extract plain text from PDF, DOCX, TXT, or MD resume bytes."""
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return clean_text("\n".join(pages))

    if ext == ".docx":
        doc = Document(io.BytesIO(content))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return clean_text("\n".join(parts))

    if ext in {".txt", ".md", ""}:
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            text = content.decode("latin-1", errors="ignore")
        return clean_text(text)

    raise ValueError(f"Unsupported file format '{ext}'. Please upload PDF, DOCX, or TXT files.")


def clean_text(text: str) -> str:
    """Normalize whitespace while keeping technical symbols intact."""
    normalized = text.replace("\x00", " ")
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def extract_experience_years(text: str) -> Optional[float]:
    """Return the highest stated years of experience found in resume text."""
    matches = [float(m.group(1)) for m in EXPERIENCE_REGEX.finditer(text)]
    plausible = [y for y in matches if 0 < y <= 45]
    return max(plausible) if plausible else None


def extract_education(text: str) -> list[str]:
    """Identify formal degree credentials mentioned in resume text."""
    found: list[str] = []
    for label, pattern in DEGREE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            found.append(label)
    return found
