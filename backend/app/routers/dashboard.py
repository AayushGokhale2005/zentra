from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import LearningNode, StudySession, User
from app.schemas import DashboardResponse, LearningNodeResponse
from app.services import workspaces

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> DashboardResponse:
    profiles = workspaces.list_profiles(db, user.id)
    profile = workspaces.get_active_profile(db, user)
    if profile is None:
        return DashboardResponse(workspace_count=0)

    plan = workspaces.latest_plan(db, profile.id)
    node_ids = [node.id for node in (plan.nodes if plan else [])]
    total_xp = 0
    completed_sessions = 0
    if node_ids:
        total_xp = (
            db.scalar(
                select(func.coalesce(func.sum(StudySession.earned_xp), 0)).where(
                    StudySession.user_id == user.id, StudySession.learning_node_id.in_(node_ids)
                )
            )
            or 0
        )
        completed_sessions = (
            db.scalar(
                select(func.count())
                .select_from(StudySession)
                .where(
                    StudySession.user_id == user.id,
                    StudySession.status == "completed",
                    StudySession.learning_node_id.in_(node_ids),
                )
            )
            or 0
        )

    nodes: list[LearningNode] = plan.nodes if plan else []
    current = next((node for node in nodes if node.status == "active"), None)
    weak_topics = [node.topic for node in nodes if node.status in ("active", "locked")][:3]

    return DashboardResponse(
        job_profile_id=profile.id,
        company=profile.company,
        role=profile.role,
        interview_date=profile.interview_date,
        readiness_score=plan.readiness_score if plan else 0,
        total_xp=total_xp,
        focus_minutes=completed_sessions * 20,
        current_node=LearningNodeResponse.from_node(current) if current else None,
        nodes=[LearningNodeResponse.from_node(node) for node in nodes],
        weak_topics=weak_topics,
        has_profile=True,
        workspace_count=len(profiles),
    )
