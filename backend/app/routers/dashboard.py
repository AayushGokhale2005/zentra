from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import get_current_user
from app.models import InterviewPlan, JobProfile, StudySession, User
from app.schemas import DashboardResponse, LearningNodeResponse

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> DashboardResponse:
    profile = db.scalar(
        select(JobProfile).where(JobProfile.user_id == user.id).order_by(JobProfile.created_at.desc())
    )
    if profile is None:
        return DashboardResponse()

    plan = db.scalar(
        select(InterviewPlan)
        .options(selectinload(InterviewPlan.nodes))
        .where(InterviewPlan.job_profile_id == profile.id)
        .order_by(InterviewPlan.created_at.desc())
    )
    total_xp = (
        db.scalar(select(func.coalesce(func.sum(StudySession.earned_xp), 0)).where(StudySession.user_id == user.id))
        or 0
    )
    completed_sessions = (
        db.scalar(
            select(func.count())
            .select_from(StudySession)
            .where(StudySession.user_id == user.id, StudySession.status == "completed")
        )
        or 0
    )
    nodes = plan.nodes if plan else []
    current = next((node for node in nodes if node.status == "active"), None)
    active_or_incomplete = [node.topic for node in nodes if node.status in ("active", "locked")]
    weak_topics = active_or_incomplete[:3]

    return DashboardResponse(
        company=profile.company,
        role=profile.role,
        interview_date=profile.interview_date,
        readiness_score=plan.readiness_score if plan else 0,
        total_xp=total_xp,
        focus_minutes=completed_sessions * 20,
        current_node=LearningNodeResponse.model_validate(current, from_attributes=True) if current else None,
        nodes=[LearningNodeResponse.model_validate(node, from_attributes=True) for node in nodes],
        weak_topics=weak_topics,
        has_profile=True,
    )
