from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import JobProfile, User
from app.schemas import JobAnalyzeRequest, JobProfileResponse, WorkspaceListResponse, WorkspaceSummary
from app.services.job_analysis import analyze_job
from app.services import workspaces

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=WorkspaceListResponse)
def list_workspaces(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> WorkspaceListResponse:
    profiles = workspaces.list_profiles(db, user.id)
    active = workspaces.get_active_profile(db, user)
    active_id = active.id if active else None
    return WorkspaceListResponse(
        active_id=active_id,
        workspaces=[
            WorkspaceSummary(
                id=p.id,
                company=p.company,
                role=p.role,
                interview_date=p.interview_date,
                created_at=p.created_at,
                is_active=p.id == active_id,
            )
            for p in profiles
        ],
    )


@router.post("/{profile_id}/activate", response_model=WorkspaceSummary)
def activate_workspace(
    profile_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> WorkspaceSummary:
    try:
        profile = workspaces.set_active_profile(db, user, profile_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return WorkspaceSummary(
        id=profile.id,
        company=profile.company,
        role=profile.role,
        interview_date=profile.interview_date,
        created_at=profile.created_at,
        is_active=True,
    )


@router.post("/analyze", response_model=JobProfileResponse, status_code=status.HTTP_201_CREATED)
def create_job_analysis(
    payload: JobAnalyzeRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> JobProfile:
    analysis = analyze_job(payload)
    profile = JobProfile(
        user_id=user.id,
        company=analysis.company,
        role=analysis.role,
        interview_date=analysis.interview_date,
        job_description=payload.job_description,
        extracted_skills=analysis.extracted_skills,
        seniority=analysis.seniority,
        responsibilities=analysis.responsibilities,
    )
    db.add(profile)
    db.flush()
    user.active_job_profile_id = profile.id
    db.add(user)
    db.commit()
    db.refresh(profile)
    return profile
