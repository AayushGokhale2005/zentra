"""Resume coach: analyze resume against the active job and feed prep context."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import JobProfile, ResumeProfile, User
from app.services.llm import LLMClient


def get_resume(db: Session, *, user_id: str, job_profile_id: str) -> ResumeProfile | None:
    return db.scalar(
        select(ResumeProfile).where(
            ResumeProfile.user_id == user_id,
            ResumeProfile.job_profile_id == job_profile_id,
        )
    )


def resume_context_block(resume: ResumeProfile | None, *, max_chars: int = 3500) -> str:
    if resume is None or not (resume.raw_text or "").strip():
        return ""
    coaching = resume.coaching if isinstance(resume.coaching, dict) else {}
    tokens = resume.tokens if isinstance(getattr(resume, "tokens", None), dict) else {}
    parts = [
        "CANDIDATE RESUME CONTEXT (use this to personalize prep):",
        resume.raw_text[:max_chars],
    ]
    if tokens:
        keywords = tokens.get("keywords") or []
        matched = tokens.get("matched_job_skills") or []
        missing = tokens.get("missing_job_skills") or []
        if keywords:
            parts.append("Resume keywords: " + ", ".join(str(x) for x in keywords[:20]))
        if matched:
            parts.append("Skills matched to JD: " + ", ".join(str(x) for x in matched[:12]))
        if missing:
            parts.append("JD skills missing on resume: " + ", ".join(str(x) for x in missing[:12]))
    if coaching:
        strengths = coaching.get("strengths") or []
        gaps = coaching.get("gaps") or []
        stories = coaching.get("story_angles") or []
        focus = coaching.get("focus_topics") or []
        if strengths:
            parts.append("Coach strengths: " + "; ".join(str(x) for x in strengths[:6]))
        if gaps:
            parts.append("Coach gaps to close: " + "; ".join(str(x) for x in gaps[:6]))
        if stories:
            parts.append("Story angles: " + "; ".join(str(x) for x in stories[:5]))
        if focus:
            parts.append("Focus topics from resume: " + "; ".join(str(x) for x in focus[:8]))
        summary = coaching.get("summary")
        if summary:
            parts.append(f"Coach summary: {summary}")
    return "\n".join(parts)


def analyze_resume(
    client: LLMClient,
    *,
    profile: JobProfile,
    resume_text: str,
    tokens: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tokens = tokens or {}
    prompt = f"""You are Zentra's resume coach for interview prep.
The resume was uploaded and tokenized. Compare the resume to THIS workspace's job description and give actionable feedback.

Company: {profile.company}
Role: {profile.role}
Seniority hint: {profile.seniority}
Job skills: {", ".join(profile.extracted_skills) or "n/a"}
Job description:
{profile.job_description[:5000]}

Tokenized resume signals:
- keywords: {", ".join(str(x) for x in (tokens.get("keywords") or [])[:25])}
- matched JD skills: {", ".join(str(x) for x in (tokens.get("matched_job_skills") or [])[:15])}
- missing JD skills: {", ".join(str(x) for x in (tokens.get("missing_job_skills") or [])[:15])}
- sections found: {", ".join(str(s.get("name")) for s in (tokens.get("sections") or [])[:10] if isinstance(s, dict))}

Resume text:
{resume_text[:9000]}

Return JSON only:
{{
  "summary": "2-3 sentence fit assessment vs this job description",
  "alignment_score": 0-100,
  "jd_feedback": ["specific feedback on how the resume lines up with the JD"],
  "strengths": ["strength tied to the JD"],
  "gaps": ["skill or experience gap vs the JD"],
  "story_angles": ["behavioral story the candidate should prepare from their resume"],
  "focus_topics": ["study topics the lesson plan should prioritize"],
  "rewrite_tips": ["concrete resume improvement tip for THIS job"],
  "interview_hooks": ["facts from the resume an interviewer should probe"]
}}
"""
    data = client.chat_json(
        [
            {
                "role": "system",
                "content": "You are a precise resume coach for software interviews. Return JSON only.",
            },
            {"role": "user", "content": prompt},
        ]
    )

    def as_list(key: str) -> list[str]:
        raw = data.get(key) or []
        if not isinstance(raw, list):
            return []
        return [str(x)[:240] for x in raw if str(x).strip()][:8]

    return {
        "summary": str(data.get("summary") or "")[:800],
        "alignment_score": max(0, min(100, int(data.get("alignment_score") or 50))),
        "jd_feedback": as_list("jd_feedback"),
        "strengths": as_list("strengths"),
        "gaps": as_list("gaps"),
        "story_angles": as_list("story_angles"),
        "focus_topics": as_list("focus_topics"),
        "rewrite_tips": as_list("rewrite_tips"),
        "interview_hooks": as_list("interview_hooks"),
    }


def heuristic_coaching(
    profile: JobProfile,
    resume_text: str,
    tokens: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fallback when no LLM key is configured."""
    tokens = tokens or {}
    matched = [str(x) for x in (tokens.get("matched_job_skills") or [])]
    missing = [str(x) for x in (tokens.get("missing_job_skills") or [])]
    if not matched and not missing:
        text = resume_text.lower()
        matched = [s for s in profile.extracted_skills if s.lower() in text]
        missing = [s for s in profile.extracted_skills if s.lower() not in text][:5]

    return {
        "summary": (
            f"Matched {len(matched)} job skills from the uploaded resume for {profile.role} at {profile.company}. "
            "Add an LLM key in Settings for deeper JD feedback."
        ),
        "alignment_score": min(90, 40 + len(matched) * 8),
        "jd_feedback": [
            f"Resume already reflects: {', '.join(matched[:4])}" if matched else "Few JD keywords appear on the resume",
            f"Call out these JD skills more clearly: {', '.join(missing[:4])}" if missing else "Coverage looks broad",
        ],
        "strengths": [f"Resume mentions {s}" for s in matched[:5]] or ["Relevant experience present"],
        "gaps": [f"Little or no mention of {s}" for s in missing] or ["Clarify impact metrics"],
        "story_angles": [
            "Lead with your strongest project that overlaps this job description",
            "Prepare a conflict/ownership story from a past role",
        ],
        "focus_topics": missing[:4] or list(profile.extracted_skills[:4]) or ["System design fundamentals"],
        "rewrite_tips": [
            "Quantify outcomes (latency, revenue, users) next to each bullet",
            "Mirror keywords from the job description where truthful",
        ],
        "interview_hooks": matched[:4] or ["Past project ownership", "Technical depth in core stack"],
    }
