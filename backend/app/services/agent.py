"""Agent service: job planning, lesson creation, live coding, mock interviews.

Uses the user's BYOK OpenAI-compatible provider (OpenAI default).
Falls back to deterministic planners when no LLM key is configured.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import JobProfile, LearningNode, User, UserSettings
from app.services import planner_agent, resume_coach, workspaces
from app.services.elevenlabs import synthesize_speech_base64
from app.services.llm import LLMClient
from app.services.llm_providers import DEFAULT_LLM_BASE_URL, DEFAULT_LLM_MODEL
from app.services.planner import plan_for
from app.services.secrets import decrypt_secret


def get_user_settings(db: Session, user_id: str) -> UserSettings | None:
    return db.get(UserSettings, user_id)


def require_llm(db: Session, user: User) -> LLMClient:
    settings = get_user_settings(db, user.id)
    if settings is None or not settings.llm_api_key_encrypted:
        raise HTTPException(
            status_code=400,
            detail="Add an OpenAI (or compatible) API key in Settings to use agent features.",
        )
    return LLMClient(
        base_url=settings.llm_base_url or DEFAULT_LLM_BASE_URL,
        api_key=decrypt_secret(settings.llm_api_key_encrypted),
        model=settings.llm_model or DEFAULT_LLM_MODEL,
    )


def active_learning_node(db: Session, user: User, profile: JobProfile | None = None) -> LearningNode | None:
    active_profile = profile or workspaces.get_active_profile(db, user)
    if active_profile is None:
        return None
    return workspaces.active_node_for_profile(db, active_profile.id)


def build_plan_nodes(
    db: Session,
    user: User,
    profile: JobProfile,
    daily_minutes: int,
) -> tuple[str, int, list[dict[str, object]], bool]:
    """Return strategy, readiness, nodes, used_llm."""
    resume = resume_coach.get_resume(db, user_id=user.id, job_profile_id=profile.id)
    resume_block = resume_coach.resume_context_block(resume)
    focus_topics: list[str] = []
    if resume and isinstance(resume.coaching, dict):
        focus_topics = [str(x) for x in (resume.coaching.get("focus_topics") or []) if str(x).strip()]

    settings = get_user_settings(db, user.id)
    if settings is None or not settings.llm_api_key_encrypted:
        strategy, readiness, nodes = plan_for(profile, daily_minutes, focus_topics=focus_topics)
        return strategy, readiness, nodes, False

    client = require_llm(db, user)
    days = max(0, (profile.interview_date - date.today()).days)
    prompt = f"""You are Zentra's interview prep planner.
Create a focused learning plan from this job target AND the candidate's resume coach context.

Company: {profile.company}
Role: {profile.role}
Interview date: {profile.interview_date} ({days} days away)
Seniority hint: {profile.seniority}
Extracted skills: {", ".join(profile.extracted_skills) or "none"}
Job description:
{profile.job_description[:6000]}

{resume_block or "No resume on file yet—plan from the job description only."}

Daily study minutes available: {daily_minutes}

Return JSON only with this shape:
{{
  "strategy": "blitz|focused|curriculum",
  "readiness_score": 0-100 integer estimate of current readiness before studying,
  "nodes": [
    {{
      "topic": "short topic name",
      "objective": "one-sentence learning objective",
      "estimated_minutes": integer
    }}
  ]
}}

Rules:
- 4 to 8 nodes
- Order from foundational to advanced for THIS role
- Prefer skills and systems mentioned in the job description
- If resume gaps/focus topics exist, prioritize closing those gaps early
- Include at least one node that helps the candidate practice stories/impact from their resume when resume context is present
- Keep topics interview-practical
"""
    data = client.chat_json(
        [
            {"role": "system", "content": "You return strict JSON for interview prep planning."},
            {"role": "user", "content": prompt},
        ]
    )
    raw_nodes = data.get("nodes") or []
    if not isinstance(raw_nodes, list) or not raw_nodes:
        strategy, readiness, nodes = plan_for(profile, daily_minutes, focus_topics=focus_topics)
        return strategy, readiness, nodes, False

    nodes: list[dict[str, object]] = []
    for index, item in enumerate(raw_nodes[:8]):
        if not isinstance(item, dict):
            continue
        topic = str(item.get("topic") or f"Topic {index + 1}")[:120]
        objective = str(item.get("objective") or "Practice core interview patterns.")[:255]
        minutes = int(item.get("estimated_minutes") or daily_minutes)
        nodes.append(
            {
                "topic": topic,
                "objective": objective,
                "position": len(nodes),
                "estimated_minutes": max(15, min(240, minutes)),
                "status": "active" if len(nodes) == 0 else "locked",
            }
        )
    if not nodes:
        strategy, readiness, fallback = plan_for(profile, daily_minutes, focus_topics=focus_topics)
        return strategy, readiness, fallback, False

    strategy = str(data.get("strategy") or "curriculum")[:32]
    readiness = int(data.get("readiness_score") or 55)
    readiness = max(0, min(100, readiness))
    return strategy, readiness, nodes, True


def generate_lesson_bundle(
    db: Session, user: User, node: LearningNode, profile: JobProfile
) -> dict[str, Any]:
    """Planner agent creates lesson + matching live coding question together."""
    client = require_llm(db, user)
    resume = resume_coach.get_resume(db, user_id=user.id, job_profile_id=profile.id)
    return planner_agent.plan_lesson_bundle(
        client,
        node=node,
        profile=profile,
        resume_context=resume_coach.resume_context_block(resume, max_chars=2500),
    )


def review_lesson_answer(
    db: Session,
    user: User,
    *,
    lesson: dict[str, Any],
    answer: str,
) -> dict[str, Any]:
    client = require_llm(db, user)
    prompt = f"""You are reviewing a learner's written answer for an interview prep lesson.

Lesson title: {lesson.get('title')}
Topic: {lesson.get('topic')}
Objective: {lesson.get('objective')}
Practice question:
{lesson.get('practice_prompt')}

Learner answer:
{answer[:6000]}

Return JSON:
{{
  "score": 0-100,
  "verdict": "strong|solid|needs work",
  "feedback": "markdown feedback: what was good, what to improve",
  "model_answer": "a concise strong sample answer in markdown"
}}
"""
    data = client.chat_json(
        [
            {"role": "system", "content": "You are a rigorous but encouraging tutor. Return JSON only."},
            {"role": "user", "content": prompt},
        ]
    )
    return {
        "score": max(0, min(100, int(data.get("score") or 0))),
        "verdict": str(data.get("verdict") or "needs work"),
        "feedback": str(data.get("feedback") or ""),
        "model_answer": str(data.get("model_answer") or ""),
    }


def generate_coding_problem(db: Session, user: User, profile: JobProfile | None) -> dict[str, Any]:
    """Planner picks the topic—never asks the user."""
    client = require_llm(db, user)
    node = active_learning_node(db, user, profile)
    return planner_agent.plan_coding_from_active_node(client, profile=profile, node=node)


def review_coding_submission(
    db: Session,
    user: User,
    *,
    problem: dict[str, Any],
    code: str,
) -> dict[str, Any]:
    client = require_llm(db, user)
    prompt = f"""Review this live coding submission like an interviewer.

Problem:
{problem.get('title')}
{problem.get('prompt')}

Candidate code:
```
{code[:8000]}
```

Return JSON:
{{
  "score": 0-100,
  "verdict": "strong hire|hire|lean hire|no hire",
  "correctness": "short assessment",
  "complexity": "time/space notes",
  "style": "style notes",
  "improvements": ["actionable improvement"],
  "follow_up_question": "one interviewer follow-up"
}}
"""
    data = client.chat_json(
        [
            {"role": "system", "content": "You are a precise coding interviewer. Return JSON only."},
            {"role": "user", "content": prompt},
        ]
    )
    return {
        "score": max(0, min(100, int(data.get("score") or 0))),
        "verdict": str(data.get("verdict") or "lean hire"),
        "correctness": str(data.get("correctness") or ""),
        "complexity": str(data.get("complexity") or ""),
        "style": str(data.get("style") or ""),
        "improvements": [str(x) for x in (data.get("improvements") or [])],
        "follow_up_question": str(data.get("follow_up_question") or ""),
    }


def generate_mock_interview(db: Session, user: User, profile: JobProfile | None) -> dict[str, Any]:
    client = require_llm(db, user)
    resume = None
    if profile is not None:
        resume = resume_coach.get_resume(db, user_id=user.id, job_profile_id=profile.id)
    script = planner_agent.plan_interview_script(
        client,
        profile=profile,
        resume_context=resume_coach.resume_context_block(resume, max_chars=3000),
    )
    if profile is not None:
        script["job_profile_id"] = profile.id
    return script


def continue_mock_interview(
    db: Session,
    user: User,
    *,
    script: dict[str, Any],
    transcript: list[dict[str, str]],
    current_question_index: int,
    answer: str,
) -> dict[str, Any]:
    client = require_llm(db, user)
    resume_context = ""
    profile_id = script.get("job_profile_id")
    if isinstance(profile_id, str) and profile_id:
        resume = resume_coach.get_resume(db, user_id=user.id, job_profile_id=profile_id)
        resume_context = resume_coach.resume_context_block(resume, max_chars=2000)
    return planner_agent.plan_interview_turn(
        client,
        script=script,
        transcript=transcript,
        current_question_index=current_question_index,
        answer=answer,
        resume_context=resume_context,
    )


def speak_interview_line(db: Session, user: User, text: str) -> str:
    settings = get_user_settings(db, user.id)
    if settings is None or not settings.elevenlabs_api_key_encrypted:
        raise HTTPException(
            status_code=400,
            detail="Add an ElevenLabs API key in Settings for mock interview voice.",
        )
    api_key = decrypt_secret(settings.elevenlabs_api_key_encrypted)
    voice_id = settings.elevenlabs_voice_id or None
    return synthesize_speech_base64(api_key=api_key, text=text, voice_id=voice_id)
