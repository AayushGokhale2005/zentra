from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import LearningNode, StudySession, User
from app.schemas import LessonCompleteRequest, LessonStartRequest, StudySessionResponse

router = APIRouter(prefix="/lesson", tags=["learning"])


def owned_node(db: Session, user: User, node_id: str) -> LearningNode:
    statement = select(LearningNode).where(LearningNode.id == node_id)
    node = db.scalar(statement)
    if node is None:
        raise HTTPException(status_code=404, detail="Learning node not found")
    # The parent relations make ownership verification explicit and prevent cross-user writes.
    if node.plan.job_profile.user_id != user.id:
        raise HTTPException(status_code=404, detail="Learning node not found")
    return node


@router.post("/start", response_model=StudySessionResponse)
def start_lesson(payload: LessonStartRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> StudySession:
    node = owned_node(db, user, payload.learning_node_id)
    node.status = "active"
    session = StudySession(user_id=user.id, learning_node_id=node.id)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.post("/complete", response_model=StudySessionResponse)
def complete_lesson(payload: LessonCompleteRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> StudySession:
    node = owned_node(db, user, payload.learning_node_id)
    session = db.scalar(select(StudySession).where(StudySession.user_id == user.id, StudySession.learning_node_id == node.id, StudySession.status == "started").order_by(StudySession.started_at.desc()))
    if session is None:
        raise HTTPException(status_code=409, detail="Start the lesson before completing it")
    session.status, session.completed_at = "completed", datetime.now(timezone.utc)
    session.earned_xp = 20 + round(payload.accuracy * 0.4)
    node.status = "mastered" if payload.accuracy >= 80 else "active"
    db.commit()
    db.refresh(session)
    return session
