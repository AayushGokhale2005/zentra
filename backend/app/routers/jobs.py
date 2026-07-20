from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import JobProfile, User
from app.schemas import JobAnalyzeRequest, JobProfileResponse
from app.services.job_analysis import analyze_job

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/analyze", response_model=JobProfileResponse, status_code=status.HTTP_201_CREATED)
def create_job_analysis(
    payload: JobAnalyzeRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> JobProfile:
    analysis = analyze_job(payload)
    profile = JobProfile(user_id=user.id, company=analysis.company, role=analysis.role,
                         interview_date=analysis.interview_date, job_description=payload.job_description,
                         extracted_skills=analysis.extracted_skills, seniority=analysis.seniority,
                         responsibilities=analysis.responsibilities)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile
