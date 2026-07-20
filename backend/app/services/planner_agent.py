"""Planner agent: coordinates lesson + coding bundles and interview turns."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import JobProfile, LearningNode, User
from app.services.llm import LLMClient


def plan_lesson_bundle(
    client: LLMClient,
    *,
    node: LearningNode,
    profile: JobProfile,
    resume_context: str = "",
) -> dict[str, Any]:
    """One planning pass that produces a lesson and a matching live-coding problem."""
    prompt = f"""You are Zentra's lesson planner agent.
Plan ONE study unit for this interview prep node. Include teaching content AND a live coding question.
Do not ask the learner what to practice—decide the coding focus yourself from the topic and role.

Role: {profile.role} at {profile.company}
Topic: {node.topic}
Objective: {node.objective}
Target minutes: {node.estimated_minutes}
Skills from job: {", ".join(profile.extracted_skills) or "general software engineering"}

{resume_context or "No resume context."}

When resume context exists, connect examples and the practice question to the candidate's background where natural.

Return JSON only:
{{
  "lesson": {{
    "title": "lesson title",
    "summary": "2-3 sentence overview in markdown",
    "concepts": ["concept 1", "concept 2", "concept 3"],
    "worked_example": "worked example in markdown (code fences allowed)",
    "practice_prompt": "one clear written question the learner must answer in their own words",
    "checklist": ["exit criterion 1", "exit criterion 2"]
  }},
  "coding_problem": {{
    "title": "problem title",
    "difficulty": "easy|medium|hard",
    "prompt": "full problem statement in markdown",
    "constraints": ["constraint"],
    "examples": [{{"input": "...", "output": "...", "explanation": "..."}}],
    "hints": ["hint 1", "hint 2"],
    "starter_code": "python starter with TODO",
    "solution_outline": "brief approach without full spoilers"
  }},
  "coding_focus": "one short phrase describing why this coding problem matches the lesson"
}}

Important: practice_prompt must be a question the learner can type an answer to. Use markdown in summary/worked_example/prompt fields when helpful.
"""
    data = client.chat_json(
        [
            {
                "role": "system",
                "content": (
                    "You are a planner agent. Always return both a lesson and a coding problem "
                    "that reinforce the same topic. Never ask the user what to practice."
                ),
            },
            {"role": "user", "content": prompt},
        ]
    )
    lesson_raw = data.get("lesson") if isinstance(data.get("lesson"), dict) else {}
    coding_raw = data.get("coding_problem") if isinstance(data.get("coding_problem"), dict) else {}

    lesson = {
        "title": str(lesson_raw.get("title") or node.topic),
        "summary": str(lesson_raw.get("summary") or node.objective),
        "concepts": [str(x) for x in (lesson_raw.get("concepts") or [])][:8],
        "worked_example": str(lesson_raw.get("worked_example") or ""),
        "practice_prompt": str(lesson_raw.get("practice_prompt") or ""),
        "checklist": [str(x) for x in (lesson_raw.get("checklist") or [])][:6],
        "topic": node.topic,
        "objective": node.objective,
        "coding_focus": str(data.get("coding_focus") or node.topic),
    }
    coding_problem = {
        "title": str(coding_raw.get("title") or f"{node.topic} challenge"),
        "difficulty": str(coding_raw.get("difficulty") or "medium"),
        "prompt": str(coding_raw.get("prompt") or ""),
        "constraints": [str(x) for x in (coding_raw.get("constraints") or [])],
        "examples": coding_raw.get("examples") if isinstance(coding_raw.get("examples"), list) else [],
        "hints": [str(x) for x in (coding_raw.get("hints") or [])],
        "starter_code": str(coding_raw.get("starter_code") or "def solve():\n    pass\n"),
        "solution_outline": str(coding_raw.get("solution_outline") or ""),
        "topic": node.topic,
        "learning_node_id": node.id,
    }
    return {"lesson": lesson, "coding_problem": coding_problem}


def plan_coding_from_active_node(
    client: LLMClient,
    *,
    profile: JobProfile | None,
    node: LearningNode | None,
) -> dict[str, Any]:
    """Pick a coding problem without asking the user for a topic."""
    if node is not None and profile is not None:
        bundle = plan_lesson_bundle(client, node=node, profile=profile, resume_context="")
        return bundle["coding_problem"]

    role = profile.role if profile else "Software Engineer"
    company = profile.company if profile else "a tech company"
    skills = ", ".join(profile.extracted_skills) if profile and profile.extracted_skills else "algorithms"
    prompt = f"""You are Zentra's planner agent.
Choose and write ONE live coding interview problem for a {role} interview at {company}.
Decide the topic yourself from these skills: {skills}.
Do not ask the candidate what they want.

Return JSON:
{{
  "title": "problem title",
  "difficulty": "easy|medium|hard",
  "prompt": "full problem statement",
  "constraints": ["constraint"],
  "examples": [{{"input": "...", "output": "...", "explanation": "..."}}],
  "hints": ["hint 1", "hint 2"],
  "starter_code": "python starter function with TODO",
  "solution_outline": "brief approach without full spoilers",
  "topic": "chosen topic"
}}
"""
    data = client.chat_json(
        [
            {"role": "system", "content": "You plan coding drills. Never ask the user what to practice."},
            {"role": "user", "content": prompt},
        ]
    )
    return {
        "title": str(data.get("title") or "Coding challenge"),
        "difficulty": str(data.get("difficulty") or "medium"),
        "prompt": str(data.get("prompt") or ""),
        "constraints": [str(x) for x in (data.get("constraints") or [])],
        "examples": data.get("examples") if isinstance(data.get("examples"), list) else [],
        "hints": [str(x) for x in (data.get("hints") or [])],
        "starter_code": str(data.get("starter_code") or "def solve():\n    pass\n"),
        "solution_outline": str(data.get("solution_outline") or ""),
        "topic": str(data.get("topic") or "algorithms"),
    }


def plan_interview_script(
    client: LLMClient,
    *,
    profile: JobProfile | None,
    resume_context: str = "",
) -> dict[str, Any]:
    role = profile.role if profile else "Software Engineer"
    company = profile.company if profile else "the company"
    jd = profile.job_description[:4000] if profile else "General software engineering interview"
    prompt = f"""Create a fluent spoken mock interview for {role} at {company}.

Job context:
{jd}

{resume_context or "No resume on file—keep questions role-general but still specific to the JD."}

Return JSON:
{{
  "opening": "natural spoken greeting (2-4 sentences, conversational, not robotic)",
  "questions": [
    {{
      "id": "q1",
      "type": "behavioral|technical|system_design",
      "question": "natural spoken question (1-3 sentences)",
      "evaluation_notes": "what a strong answer includes"
    }}
  ],
  "closing": "natural spoken wrap-up"
}}

Exactly 4 questions. Write like a real interviewer speaking aloud—warm, clear, fluent.
If resume context exists:
- Include at least one behavioral question grounded in their experience/story angles
- Probe at least one technical area tied to resume strengths or gaps
- Do not invent employers or projects that are not implied by the resume
"""
    data = client.chat_json(
        [
            {"role": "system", "content": "You write fluent spoken interview scripts. Return JSON only."},
            {"role": "user", "content": prompt},
        ]
    )
    questions = data.get("questions") if isinstance(data.get("questions"), list) else []
    normalized = []
    for index, item in enumerate(questions[:4]):
        if not isinstance(item, dict):
            continue
        normalized.append(
            {
                "id": str(item.get("id") or f"q{index + 1}"),
                "type": str(item.get("type") or "technical"),
                "question": str(item.get("question") or ""),
                "evaluation_notes": str(item.get("evaluation_notes") or ""),
            }
        )
    return {
        "opening": str(data.get("opening") or f"Welcome. Today we will interview for the {role} role."),
        "questions": normalized,
        "closing": str(data.get("closing") or "Thanks for your time. That concludes the interview."),
        "role": role,
        "company": company,
    }


def plan_interview_turn(
    client: LLMClient,
    *,
    script: dict[str, Any],
    transcript: list[dict[str, str]],
    current_question_index: int,
    answer: str,
    resume_context: str = "",
) -> dict[str, Any]:
    """After a candidate answer, decide acknowledgment + whether to advance."""
    questions = script.get("questions") if isinstance(script.get("questions"), list) else []
    current = questions[current_question_index] if 0 <= current_question_index < len(questions) else None
    remaining = max(0, len(questions) - current_question_index - 1)
    prompt = f"""You are a fluent mock interviewer mid-conversation.

Interview role: {script.get('role')} at {script.get('company')}
Current question: {current.get('question') if isinstance(current, dict) else 'N/A'}
Evaluation notes: {current.get('evaluation_notes') if isinstance(current, dict) else ''}
Candidate answer:
{answer[:4000]}

{resume_context or ""}

Questions remaining after this one: {remaining}
Transcript so far: {transcript[-6:]}

Return JSON:
{{
  "spoken_reply": "1-3 fluent spoken sentences acknowledging the answer, then either a short follow-up OR a natural bridge to the next topic. Do not dump a long lecture.",
  "advance": true,
  "feedback": "one sentence private coaching note for the UI (not spoken)"
}}

Rules:
- If the answer is incomplete and remaining > 0, you may set advance=false and ask one clarifying follow-up in spoken_reply.
- Otherwise set advance=true.
- Sound natural and conversational.
- When resume context is present, lightly connect follow-ups to their background without sounding like you memorized the resume.
"""
    data = client.chat_json(
        [
            {"role": "system", "content": "You are a calm, fluent interviewer. Return JSON only."},
            {"role": "user", "content": prompt},
        ]
    )
    return {
        "spoken_reply": str(data.get("spoken_reply") or "Thanks. Let's continue."),
        "advance": bool(data.get("advance", True)),
        "feedback": str(data.get("feedback") or ""),
    }
