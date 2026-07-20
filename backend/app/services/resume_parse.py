"""Extract and tokenize resume files for coaching against a job description."""

from __future__ import annotations

import io
import re
from typing import Any

from fastapi import HTTPException

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_UPLOAD_BYTES = 8 * 1024 * 1024

SECTION_HINTS = (
    "experience",
    "work experience",
    "employment",
    "education",
    "skills",
    "projects",
    "summary",
    "objective",
    "certifications",
    "awards",
    "publications",
)


def _extension(filename: str) -> str:
    name = filename.lower().rsplit("/", 1)[-1]
    if "." not in name:
        return ""
    return "." + name.rsplit(".", 1)[-1]


def extract_text_from_upload(*, filename: str, data: bytes) -> str:
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="Resume file must be under 8MB.")

    ext = _extension(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Upload a PDF, DOCX, or TXT resume.",
        )

    try:
        if ext == ".pdf":
            text = _extract_pdf(data)
        elif ext == ".docx":
            text = _extract_docx(data)
        else:
            text = data.decode("utf-8", errors="ignore")
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Could not read resume file: {exc}") from exc

    cleaned = _normalize_whitespace(text)
    if len(cleaned) < 40:
        raise HTTPException(
            status_code=400,
            detail="Could not extract enough text from that file. Try a text-based PDF or DOCX.",
        )
    return cleaned


def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts)


def _extract_docx(data: bytes) -> str:
    from docx import Document

    document = Document(io.BytesIO(data))
    return "\n".join(p.text for p in document.paragraphs if p.text)


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def tokenize_resume(text: str, *, job_skills: list[str] | None = None) -> dict[str, Any]:
    """Break resume text into lightweight tokens for JD matching and coaching context."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    words = re.findall(r"[A-Za-z][A-Za-z0-9+.#-]{1,}", text)
    lower_words = [w.lower() for w in words]

    # Keyword frequency (skip very short / common noise)
    stop = {
        "the",
        "and",
        "for",
        "with",
        "from",
        "that",
        "this",
        "have",
        "been",
        "were",
        "will",
        "your",
        "into",
        "over",
        "under",
        "about",
        "using",
        "used",
        "also",
        "than",
        "then",
        "their",
        "they",
        "them",
        "such",
        "able",
        "work",
        "role",
        "team",
    }
    freq: dict[str, int] = {}
    for word in lower_words:
        if len(word) < 3 or word in stop:
            continue
        freq[word] = freq.get(word, 0) + 1
    keywords = [w for w, _ in sorted(freq.items(), key=lambda item: (-item[1], item[0]))[:40]]

    sections: list[dict[str, str]] = []
    current = "header"
    bucket: list[str] = []
    for line in lines:
        lowered = line.lower().strip(":")
        if any(lowered == hint or lowered.startswith(hint + " ") for hint in SECTION_HINTS) and len(line) < 48:
            if bucket:
                sections.append({"name": current, "text": "\n".join(bucket)[:2000]})
            current = line[:80]
            bucket = []
        else:
            bucket.append(line)
    if bucket:
        sections.append({"name": current, "text": "\n".join(bucket)[:2000]})

    job_skills = job_skills or []
    matched_skills = [skill for skill in job_skills if skill.lower() in text.lower()]
    missing_skills = [skill for skill in job_skills if skill.lower() not in text.lower()]

    # Chunk into overlapping windows for retrieval-style context
    tokens = re.findall(r"\S+", text)
    chunks: list[str] = []
    size, step = 80, 60
    for i in range(0, len(tokens), step):
        window = tokens[i : i + size]
        if not window:
            break
        chunks.append(" ".join(window))
        if len(chunks) >= 24:
            break

    return {
        "word_count": len(words),
        "line_count": len(lines),
        "keywords": keywords,
        "sections": sections[:12],
        "chunks": chunks,
        "matched_job_skills": matched_skills,
        "missing_job_skills": missing_skills[:12],
        "email": _first_match(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", text, flags=re.I),
        "phones": _all_matches(r"\+?\d[\d\s().-]{8,}\d", text)[:3],
    }


def _first_match(pattern: str, text: str, flags: int = 0) -> str | None:
    match = re.search(pattern, text, flags)
    return match.group(0) if match else None


def _all_matches(pattern: str, text: str) -> list[str]:
    return [m.group(0).strip() for m in re.finditer(pattern, text)]
