"""Conversational resume coaching, LaTeX rendering, and PDF compile."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Any, Iterator

from sqlalchemy.orm import Session

from app.models import JobProfile, ResumeProfile
from app.services.llm import LLMClient

PDF_DIR = Path(__file__).resolve().parents[2] / "data" / "resume_pdfs"


def pdf_path_for(resume_id: str) -> Path:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    return PDF_DIR / f"{resume_id}.pdf"


def has_pdf(resume_id: str) -> bool:
    path = pdf_path_for(resume_id)
    return path.is_file() and path.stat().st_size > 0


def opening_coach_message(coaching: dict[str, Any], *, company: str, role: str) -> str:
    summary = str(coaching.get("summary") or "").strip()
    score = coaching.get("alignment_score")
    tips = coaching.get("rewrite_tips") or []
    gaps = coaching.get("gaps") or []
    lines = [
        f"I've reviewed your resume against the {role} role at {company}.",
    ]
    if score is not None:
        lines.append(f"Alignment score: **{score}/100**.")
    if summary:
        lines.append(summary)
    if gaps:
        lines.append("Main gaps to tighten:")
        for item in gaps[:4]:
            lines.append(f"- {item}")
    if tips:
        lines.append("Quick rewrite ideas:")
        for item in tips[:4]:
            lines.append(f"- {item}")
    lines.append(
        "Tell me what you want to improve (bullets, skills, summary, ordering), "
        "or ask me to propose concrete edits. When you're happy, hit **Accept changes** "
        "and I'll write a polished LaTeX resume and open the PDF."
    )
    return "\n".join(lines)


def seed_chat_from_coaching(
    *,
    coaching: dict[str, Any],
    company: str,
    role: str,
) -> list[dict[str, str]]:
    return [
        {
            "role": "assistant",
            "content": opening_coach_message(coaching, company=company, role=role),
        }
    ]


def chat_turn(
    client: LLMClient,
    *,
    profile: JobProfile,
    resume: ResumeProfile,
    user_message: str,
) -> dict[str, Any]:
    history = list(resume.chat_messages or [])
    draft = (resume.draft_text or resume.raw_text or "")[:9000]
    coaching = resume.coaching if isinstance(resume.coaching, dict) else {}
    pending = list(resume.pending_edits or [])

    system = (
        "You are Zentra's conversational resume coach. Be direct, specific, and collaborative. "
        "Ground every suggestion in THIS job description. "
        "When you propose concrete resume changes, put them in pending_edits. "
        "Set ready_to_accept true when the draft is good enough to generate a LaTeX PDF. "
        "Return JSON only."
    )
    prompt = f"""Company: {profile.company}
Role: {profile.role}
Job description:
{profile.job_description[:4500]}

Current coaching snapshot:
{json.dumps({k: coaching.get(k) for k in ('summary', 'alignment_score', 'gaps', 'rewrite_tips', 'focus_topics') if k in coaching}, ensure_ascii=False)}

Current resume draft:
{draft}

Existing pending edits:
{json.dumps(pending[:12], ensure_ascii=False)}

Recent chat (last turns):
{json.dumps(history[-10:], ensure_ascii=False)}

User message:
{user_message}

Return JSON:
{{
  "reply": "conversational markdown reply to the user",
  "pending_edits": [
    {{
      "id": "short-id",
      "title": "short label",
      "rationale": "why this helps for THIS JD",
      "section": "summary|experience|skills|education|other",
      "after": "full replacement text for that change"
    }}
  ],
  "ready_to_accept": false,
  "draft_patch": "optional full updated draft text if you rewrote large parts, else empty string"
}}
Merge with prior pending_edits when still relevant; replace obsolete ones. Keep at most 8 edits.
"""
    data = client.chat_json(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ]
    )

    reply = str(data.get("reply") or "Happy to keep refining — what should we tackle next?").strip()
    edits_raw = data.get("pending_edits") or []
    edits: list[dict[str, Any]] = []
    if isinstance(edits_raw, list):
        for item in edits_raw[:8]:
            if not isinstance(item, dict):
                continue
            after = str(item.get("after") or "").strip()
            if not after:
                continue
            edits.append(
                {
                    "id": str(item.get("id") or uuid.uuid4().hex[:8]),
                    "title": str(item.get("title") or "Edit")[:120],
                    "rationale": str(item.get("rationale") or "")[:240],
                    "section": str(item.get("section") or "other")[:40],
                    "after": after[:2000],
                }
            )

    draft_patch = str(data.get("draft_patch") or "").strip()
    ready = bool(data.get("ready_to_accept")) or len(edits) > 0

    return {
        "reply": reply[:4000],
        "pending_edits": edits,
        "ready_to_accept": ready,
        "draft_patch": draft_patch[:12000] if draft_patch else "",
    }


def apply_pending_edits(draft: str, edits: list[dict[str, Any]]) -> str:
    """Append accepted edit blocks into the draft for structured generation."""
    if not edits:
        return draft
    blocks = [draft.strip()]
    blocks.append("\n\n--- ACCEPTED IMPROVEMENTS ---\n")
    for edit in edits:
        title = str(edit.get("title") or "Edit")
        section = str(edit.get("section") or "other")
        after = str(edit.get("after") or "").strip()
        if not after:
            continue
        blocks.append(f"[{section.upper()}] {title}\n{after}\n")
    return "\n".join(blocks).strip()


def structure_resume(
    client: LLMClient,
    *,
    profile: JobProfile,
    draft: str,
) -> dict[str, Any]:
    prompt = f"""Turn this resume draft into structured JSON for a clean one-page LaTeX resume
targeted at {profile.role} at {profile.company}.

Job skills: {", ".join(profile.extracted_skills[:16]) or "n/a"}
JD excerpt:
{profile.job_description[:2500]}

Resume draft:
{draft[:10000]}

Return JSON only:
{{
  "name": "",
  "headline": "",
  "email": "",
  "phone": "",
  "location": "",
  "links": ["url or label"],
  "summary": "2-3 sentences tailored to the JD",
  "skills": ["skill"],
  "experience": [
    {{
      "company": "",
      "title": "",
      "dates": "",
      "bullets": ["impact bullet"]
    }}
  ],
  "education": [
    {{
      "school": "",
      "degree": "",
      "dates": "",
      "details": ""
    }}
  ],
  "projects": [
    {{
      "name": "",
      "bullets": ["bullet"]
    }}
  ]
}}
Use only truthful content from the draft. Prefer quantified bullets. Keep it one page.
"""
    data = client.chat_json(
        [
            {
                "role": "system",
                "content": "You structure resumes for LaTeX generation. Return JSON only. Never invent employers.",
            },
            {"role": "user", "content": prompt},
        ]
    )
    return data if isinstance(data, dict) else {}


def _tex_escape(value: str) -> str:
    text = value or ""
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def render_latex(data: dict[str, Any]) -> str:
    name = _tex_escape(str(data.get("name") or "Candidate"))
    headline = _tex_escape(str(data.get("headline") or ""))
    email = _tex_escape(str(data.get("email") or ""))
    phone = _tex_escape(str(data.get("phone") or ""))
    location = _tex_escape(str(data.get("location") or ""))
    links = [_tex_escape(str(x)) for x in (data.get("links") or []) if str(x).strip()][:4]
    summary = _tex_escape(str(data.get("summary") or ""))
    skills = [_tex_escape(str(x)) for x in (data.get("skills") or []) if str(x).strip()][:18]

    contact_bits = [x for x in [email, phone, location, *links] if x]
    contact = " | ".join(contact_bits)

    exp_blocks: list[str] = []
    for job in (data.get("experience") or [])[:4]:
        if not isinstance(job, dict):
            continue
        company = _tex_escape(str(job.get("company") or ""))
        title = _tex_escape(str(job.get("title") or ""))
        dates = _tex_escape(str(job.get("dates") or ""))
        bullets = [_tex_escape(str(b)) for b in (job.get("bullets") or []) if str(b).strip()][:5]
        if not (company or title or bullets):
            continue
        items = "\n".join(f"  \\item {b}" for b in bullets) or "  \\item Contribution details"
        exp_blocks.append(
            f"\\textbf{{{title}}}\\hfill {dates}\\\\\n"
            f"\\textit{{{company}}}\n"
            f"\\begin{{itemize}}\n{items}\n\\end{{itemize}}"
        )

    edu_blocks: list[str] = []
    for edu in (data.get("education") or [])[:3]:
        if not isinstance(edu, dict):
            continue
        school = _tex_escape(str(edu.get("school") or ""))
        degree = _tex_escape(str(edu.get("degree") or ""))
        dates = _tex_escape(str(edu.get("dates") or ""))
        details = _tex_escape(str(edu.get("details") or ""))
        if not (school or degree):
            continue
        line = f"\\textbf{{{degree}}}\\hfill {dates}\\\\\n\\textit{{{school}}}"
        if details:
            line += f"\\\\\n{details}"
        edu_blocks.append(line)

    project_blocks: list[str] = []
    for project in (data.get("projects") or [])[:3]:
        if not isinstance(project, dict):
            continue
        pname = _tex_escape(str(project.get("name") or ""))
        bullets = [_tex_escape(str(b)) for b in (project.get("bullets") or []) if str(b).strip()][:4]
        if not pname:
            continue
        items = "\n".join(f"  \\item {b}" for b in bullets) or "  \\item Project highlight"
        project_blocks.append(
            f"\\textbf{{{pname}}}\n"
            f"\\begin{{itemize}}\n{items}\n\\end{{itemize}}"
        )

    skills_line = ", ".join(skills) if skills else ""

    def section(title: str, body: str) -> str:
        if not body.strip():
            return ""
        return f"\\section*{{{title}}}\n{body}\n"

    body = "\n".join(
        [
            section("Summary", summary),
            section("Skills", skills_line),
            section("Experience", "\n\\vspace{0.35em}\n".join(exp_blocks)),
            section("Projects", "\n\\vspace{0.35em}\n".join(project_blocks)),
            section("Education", "\n\\vspace{0.35em}\n".join(edu_blocks)),
        ]
    )

    return rf"""\documentclass[10pt,letterpaper]{{article}}
\usepackage[margin=0.55in]{{geometry}}
\pagestyle{{empty}}
\setlength{{\parindent}}{{0pt}}
\setlength{{\itemsep}}{{0.15em}}
\setlength{{\parsep}}{{0pt}}
\setlength{{\topsep}}{{0.2em}}
\newcommand{{\ressection}}[1]{{%
  \vspace{{0.55em}}{{\large\bfseries #1}}\par\vspace{{0.15em}}\hrule\vspace{{0.35em}}%
}}
\begin{{document}}
\begin{{center}}
{{\LARGE\bfseries {name}}}\\[0.25em]
{{\large {headline}}}\\[0.35em]
{{\small {contact}}}
\end{{center}}
{body.replace("\\section*{", "\\ressection{")}
\end{{document}}
"""


def find_latex_engine() -> str | None:
    for name in ("pdflatex", "xelatex"):
        path = shutil.which(name)
        if path:
            return path
    # Common macOS TeX Live path
    for name in ("pdflatex", "xelatex"):
        candidate = Path("/Library/TeX/texbin") / name
        if candidate.is_file():
            return str(candidate)
    return None


def compile_latex_to_pdf(latex: str, *, resume_id: str) -> Path:
    engine = find_latex_engine()
    if engine is None:
        raise RuntimeError(
            "No LaTeX engine found. Install MacTeX/TeX Live (pdflatex) to generate PDFs."
        )

    out_pdf = pdf_path_for(resume_id)
    with tempfile.TemporaryDirectory(prefix="zentra_resume_") as tmp:
        tmp_dir = Path(tmp)
        tex_path = tmp_dir / "resume.tex"
        tex_path.write_text(latex, encoding="utf-8")
        cmd = [
            engine,
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-output-directory",
            str(tmp_dir),
            str(tex_path),
        ]
        # Two passes for refs/links stability
        for _ in range(2):
            result = subprocess.run(
                cmd,
                cwd=tmp_dir,
                capture_output=True,
                text=True,
                timeout=90,
            )
            if result.returncode != 0:
                log = (result.stdout or "")[-1500:] + "\n" + (result.stderr or "")[-800:]
                raise RuntimeError(f"LaTeX compile failed:\n{log}")
        built = tmp_dir / "resume.pdf"
        if not built.is_file():
            raise RuntimeError("LaTeX finished but PDF was not produced.")
        shutil.copyfile(built, out_pdf)
    return out_pdf


def accept_and_build_stream(
    db: Session,
    *,
    client: LLMClient,
    profile: JobProfile,
    resume: ResumeProfile,
) -> Iterator[str]:
    """Yield NDJSON status events while building the LaTeX PDF."""

    def event(phase: str, message: str, **extra: Any) -> str:
        payload = {"phase": phase, "message": message, **extra}
        return json.dumps(payload, ensure_ascii=False) + "\n"

    yield event("applying", "Applying accepted changes to your draft…")
    edits = list(resume.pending_edits or [])
    base = (resume.draft_text or resume.raw_text or "").strip()
    if not base:
        yield event("error", "Upload a resume before generating a PDF.")
        return
    draft = apply_pending_edits(base, edits)
    resume.draft_text = draft
    db.add(resume)
    db.commit()

    yield event("structuring", "Structuring sections for the target role…")
    structured = structure_resume(client, profile=profile, draft=draft)

    yield event("writing_latex", "Writing LaTeX source…")
    latex = render_latex(structured)
    resume.latex_source = latex
    db.add(resume)
    db.commit()

    yield event("compiling", "Compiling PDF with LaTeX…")
    try:
        path = compile_latex_to_pdf(latex, resume_id=resume.id)
    except Exception as exc:  # noqa: BLE001 - surface compile errors to UI
        yield event("error", str(exc)[:1200])
        return

    # Clear pending edits after successful build; keep a coach note in chat
    resume.pending_edits = []
    messages = list(resume.chat_messages or [])
    messages.append(
        {
            "role": "assistant",
            "content": (
                "Accepted your changes and generated a LaTeX resume PDF. "
                "Opening it now — we can keep iterating if you want another pass."
            ),
        }
    )
    resume.chat_messages = messages
    db.add(resume)
    db.commit()

    yield event(
        "done",
        "Resume PDF ready",
        pdf_url=f"/resume/pdf",
        bytes=path.stat().st_size,
    )
