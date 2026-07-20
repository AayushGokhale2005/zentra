from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import InterviewPlan, JobProfile, LearningNode, LessonContent, User
from app.schemas import PlanCreateRequest, PlanResponse
from app.services import workspaces
from app.services.agent import build_plan_nodes
from app.services.web_search import search_related_articles

router = APIRouter(prefix="/plan", tags=["plans"])


def _create_plan_for_profile(
    db: Session,
    user: User,
    profile: JobProfile,
    daily_minutes: int,
) -> InterviewPlan:
    strategy, readiness, nodes, _used_llm = build_plan_nodes(db, user, profile, daily_minutes)
    plan = InterviewPlan(
        job_profile_id=profile.id,
        strategy=strategy,
        daily_minutes=daily_minutes,
        readiness_score=readiness,
    )
    db.add(plan)
    db.flush()

    role_hint = f"{profile.role} {profile.company}"
    for node in nodes:
        query = f"{node['topic']} {role_hint} interview preparation"
        resources = search_related_articles(query, limit=4)
        db.add(
            LearningNode(
                plan_id=plan.id,
                topic=node["topic"],
                objective=node["objective"],
                position=node["position"],
                estimated_minutes=node["estimated_minutes"],
                status=node["status"],
                resources=resources,
            )
        )
    db.commit()
    loaded = workspaces.latest_plan(db, profile.id)
    assert loaded is not None
    return loaded


@router.post("/create", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: PlanCreateRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> InterviewPlan:
    profile = db.get(JobProfile, payload.job_profile_id)
    if profile is None or profile.user_id != user.id:
        raise HTTPException(status_code=404, detail="Job profile not found")
    return _create_plan_for_profile(db, user, profile, payload.daily_minutes)


@router.post("/rebuild", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def rebuild_plan(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> InterviewPlan:
    """Rebuild the active workspace plan using current resume coach context."""
    profile = workspaces.get_active_profile(db, user)
    if profile is None:
        raise HTTPException(status_code=400, detail="Create a workspace first.")
    old = workspaces.latest_plan(db, profile.id)
    daily_minutes = old.daily_minutes if old is not None else 45
    if old is not None:
        node_ids = [n.id for n in old.nodes]
        if node_ids:
            for lesson in db.scalars(select(LessonContent).where(LessonContent.learning_node_id.in_(node_ids))):
                db.delete(lesson)
        db.delete(old)
        db.commit()
    return _create_plan_for_profile(db, user, profile, daily_minutes)
