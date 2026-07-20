from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import InterviewPlan, JobProfile, LearningNode, User
from app.schemas import PlanCreateRequest, PlanResponse
from app.services.planner import plan_for

router = APIRouter(prefix="/plan", tags=["plans"])


@router.post("/create", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(payload: PlanCreateRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> InterviewPlan:
    profile = db.get(JobProfile, payload.job_profile_id)
    if profile is None or profile.user_id != user.id:
        raise HTTPException(status_code=404, detail="Job profile not found")
    strategy, readiness, nodes = plan_for(profile, payload.daily_minutes)
    plan = InterviewPlan(job_profile_id=profile.id, strategy=strategy, daily_minutes=payload.daily_minutes, readiness_score=readiness)
    db.add(plan)
    db.flush()
    db.add_all([LearningNode(plan_id=plan.id, **node) for node in nodes])
    db.commit()
    db.refresh(plan)
    return plan
