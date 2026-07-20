"""Resolve the user's active interview workspace (JobProfile)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import InterviewPlan, JobProfile, LearningNode, User


def list_profiles(db: Session, user_id: str) -> list[JobProfile]:
    return list(
        db.scalars(select(JobProfile).where(JobProfile.user_id == user_id).order_by(JobProfile.created_at.desc()))
    )


def get_active_profile(db: Session, user: User) -> JobProfile | None:
    if user.active_job_profile_id:
        profile = db.get(JobProfile, user.active_job_profile_id)
        if profile is not None and profile.user_id == user.id:
            return profile
    profile = db.scalar(
        select(JobProfile).where(JobProfile.user_id == user.id).order_by(JobProfile.created_at.desc())
    )
    if profile is not None and user.active_job_profile_id != profile.id:
        user.active_job_profile_id = profile.id
        db.add(user)
        db.commit()
        db.refresh(user)
    return profile


def set_active_profile(db: Session, user: User, profile_id: str) -> JobProfile:
    profile = db.get(JobProfile, profile_id)
    if profile is None or profile.user_id != user.id:
        raise ValueError("Workspace not found")
    user.active_job_profile_id = profile.id
    db.add(user)
    db.commit()
    db.refresh(user)
    return profile


def latest_plan(db: Session, profile_id: str) -> InterviewPlan | None:
    return db.scalar(
        select(InterviewPlan)
        .options(selectinload(InterviewPlan.nodes))
        .where(InterviewPlan.job_profile_id == profile_id)
        .order_by(InterviewPlan.created_at.desc())
    )


def active_node_for_profile(db: Session, profile_id: str) -> LearningNode | None:
    plan = latest_plan(db, profile_id)
    if plan is None:
        return None
    return next((node for node in plan.nodes if node.status == "active"), None)
