from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import CodingSession, LearningNode, LessonContent, MockInterviewSession, User
from app.schemas import (
    CodingStartRequest,
    CodingStartResponse,
    CodingSubmitRequest,
    CodingSubmitResponse,
    LessonAnswerRequest,
    LessonAnswerResponse,
    LessonContentResponse,
    LessonGenerateRequest,
    MockInterviewReplyRequest,
    MockInterviewReplyResponse,
    MockInterviewSpeakRequest,
    MockInterviewSpeakResponse,
    MockInterviewStartResponse,
)
from app.services import agent, workspaces
from app.services.web_search import search_related_articles

router = APIRouter(prefix="/agent", tags=["agent"])


def _owned_node(db: Session, user: User, node_id: str) -> LearningNode:
    node = db.get(LearningNode, node_id)
    if node is None or node.plan.job_profile.user_id != user.id:
        raise HTTPException(status_code=404, detail="Learning node not found")
    return node


@router.post("/lesson", response_model=LessonContentResponse)
def create_lesson(
    payload: LessonGenerateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> LessonContentResponse:
    node = _owned_node(db, user, payload.learning_node_id)
    existing = db.scalar(select(LessonContent).where(LessonContent.learning_node_id == node.id))
    if existing is not None:
        coding = db.scalar(
            select(CodingSession)
            .where(CodingSession.user_id == user.id, CodingSession.learning_node_id == node.id)
            .order_by(CodingSession.created_at.desc())
        )
        return LessonContentResponse(
            learning_node_id=node.id,
            content=existing.content,
            coding_session_id=coding.id if coding else None,
            coding_problem=coding.problem if coding else existing.content.get("coding_problem"),
        )

    profile = node.plan.job_profile
    bundle = agent.generate_lesson_bundle(db, user, node, profile)
    lesson = bundle["lesson"]
    coding_problem = bundle["coding_problem"]
    lesson["coding_problem"] = coding_problem

    articles = search_related_articles(
        f"{node.topic} {profile.role} {lesson.get('title') or node.objective}",
        limit=5,
    )
    # Prefer freshly searched articles; keep any plan-level resources as backup.
    if not articles and isinstance(node.resources, list):
        articles = list(node.resources)
    lesson["articles"] = articles
    if articles and not node.resources:
        node.resources = articles

    row = LessonContent(learning_node_id=node.id, content=lesson)
    coding = CodingSession(
        user_id=user.id,
        job_profile_id=profile.id,
        learning_node_id=node.id,
        problem=coding_problem,
    )
    db.add(row)
    db.add(coding)
    node.status = "active"
    db.commit()
    db.refresh(coding)
    return LessonContentResponse(
        learning_node_id=node.id,
        content=lesson,
        coding_session_id=coding.id,
        coding_problem=coding_problem,
    )


@router.post("/lesson/answer", response_model=LessonAnswerResponse)
def answer_lesson(
    payload: LessonAnswerRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> LessonAnswerResponse:
    node = _owned_node(db, user, payload.learning_node_id)
    existing = db.scalar(select(LessonContent).where(LessonContent.learning_node_id == node.id))
    if existing is None:
        raise HTTPException(status_code=404, detail="Generate the lesson before answering")
    review = agent.review_lesson_answer(db, user, lesson=existing.content, answer=payload.answer)
    if review["score"] >= 70:
        node.status = "mastered"
        # Unlock the next locked node if present.
        siblings = sorted(node.plan.nodes, key=lambda item: item.position)
        for sibling in siblings:
            if sibling.position > node.position and sibling.status == "locked":
                sibling.status = "active"
                break
        db.commit()
    return LessonAnswerResponse(learning_node_id=node.id, **review)


@router.post("/coding/start", response_model=CodingStartResponse)
def start_coding(
    payload: CodingStartRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> CodingStartResponse:
    # Prefer an existing lesson-bundled problem for the active/requested node.
    node_id = payload.learning_node_id
    profile = workspaces.get_active_profile(db, user)

    if node_id:
        node = _owned_node(db, user, node_id)
        profile = node.plan.job_profile
        existing = db.scalar(
            select(CodingSession)
            .where(CodingSession.user_id == user.id, CodingSession.learning_node_id == node.id)
            .order_by(CodingSession.created_at.desc())
        )
        if existing is not None and existing.submission is None:
            return CodingStartResponse(session_id=existing.id, problem=existing.problem)

    problem = agent.generate_coding_problem(db, user, profile)
    linked_node_id = problem.get("learning_node_id") or node_id
    session = CodingSession(
        user_id=user.id,
        job_profile_id=profile.id if profile else None,
        learning_node_id=linked_node_id,
        problem=problem,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return CodingStartResponse(session_id=session.id, problem=problem)


@router.post("/coding/submit", response_model=CodingSubmitResponse)
def submit_coding(
    payload: CodingSubmitRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> CodingSubmitResponse:
    session = db.get(CodingSession, payload.session_id)
    if session is None or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Coding session not found")
    review = agent.review_coding_submission(db, user, problem=session.problem, code=payload.code)
    session.submission = payload.code
    session.review = review
    db.commit()
    return CodingSubmitResponse(session_id=session.id, review=review)


@router.post("/interview/start", response_model=MockInterviewStartResponse)
def start_mock_interview(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MockInterviewStartResponse:
    profile = workspaces.get_active_profile(db, user)
    script = agent.generate_mock_interview(db, user, profile)
    session = MockInterviewSession(
        user_id=user.id,
        job_profile_id=profile.id if profile else None,
        script=script,
        transcript=[{"role": "interviewer", "text": script["opening"]}],
        current_question_index=0,
        status="awaiting_answer",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    opening_audio = None
    try:
        opening_audio = agent.speak_interview_line(db, user, script["opening"])
    except HTTPException:
        # Allow text-only interviews if ElevenLabs is not configured.
        opening_audio = None

    return MockInterviewStartResponse(
        session_id=session.id,
        script=script,
        opening_audio_base64=opening_audio,
    )


@router.post("/interview/speak", response_model=MockInterviewSpeakResponse)
def speak_mock_interview(
    payload: MockInterviewSpeakRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MockInterviewSpeakResponse:
    audio = agent.speak_interview_line(db, user, payload.text)
    return MockInterviewSpeakResponse(audio_base64=audio)


@router.post("/interview/reply", response_model=MockInterviewReplyResponse)
def reply_mock_interview(
    payload: MockInterviewReplyRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MockInterviewReplyResponse:
    session = db.get(MockInterviewSession, payload.session_id)
    if session is None or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Interview session not found")
    if session.status == "completed":
        raise HTTPException(status_code=409, detail="Interview already completed")

    script = session.script
    questions = script.get("questions") if isinstance(script.get("questions"), list) else []
    transcript = list(session.transcript or [])
    transcript.append({"role": "candidate", "text": payload.answer})

    turn = agent.continue_mock_interview(
        db,
        user,
        script=script,
        transcript=transcript,
        current_question_index=session.current_question_index,
        answer=payload.answer,
    )
    spoken_reply = turn["spoken_reply"]
    transcript.append({"role": "interviewer", "text": spoken_reply})

    next_question = None
    next_question_audio = None
    done = False
    index = session.current_question_index

    if turn["advance"]:
        index += 1
        if index < len(questions):
            next_question = questions[index]
            if isinstance(next_question, dict):
                transcript.append({"role": "interviewer", "text": str(next_question.get("question") or "")})
            session.status = "awaiting_answer"
        else:
            closing = str(script.get("closing") or "Thanks for your time.")
            spoken_reply = f"{spoken_reply} {closing}".strip()
            transcript.append({"role": "interviewer", "text": closing})
            session.status = "completed"
            done = True
            next_question = None
    else:
        session.status = "awaiting_answer"

    session.transcript = transcript
    session.current_question_index = min(index, max(0, len(questions) - 1)) if questions else 0
    if done:
        session.current_question_index = len(questions)
    db.commit()

    reply_audio = None
    try:
        reply_audio = agent.speak_interview_line(db, user, spoken_reply)
    except HTTPException:
        reply_audio = ""

    if next_question and isinstance(next_question, dict) and not done:
        try:
            next_question_audio = agent.speak_interview_line(db, user, str(next_question.get("question") or ""))
        except HTTPException:
            next_question_audio = None

    return MockInterviewReplyResponse(
        session_id=session.id,
        spoken_reply=spoken_reply,
        audio_base64=reply_audio or "",
        feedback=str(turn.get("feedback") or ""),
        next_question=next_question if isinstance(next_question, dict) else None,
        next_question_audio_base64=next_question_audio,
        status=session.status,
        current_question_index=session.current_question_index,
        done=done,
    )
