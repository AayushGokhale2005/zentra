import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def uuid_str() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    job_profiles: Mapped[list["JobProfile"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    study_sessions: Mapped[list["StudySession"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class JobProfile(Base):
    __tablename__ = "job_profiles"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    company: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(160))
    interview_date: Mapped[date] = mapped_column(Date)
    job_description: Mapped[str] = mapped_column(Text)
    extracted_skills: Mapped[list[str]] = mapped_column(JSON, default=list)
    seniority: Mapped[str] = mapped_column(String(32), default="mid")
    responsibilities: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    user: Mapped[User] = relationship(back_populates="job_profiles")
    plans: Mapped[list["InterviewPlan"]] = relationship(back_populates="job_profile", cascade="all, delete-orphan")


class InterviewPlan(Base):
    __tablename__ = "interview_plans"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    job_profile_id: Mapped[str] = mapped_column(ForeignKey("job_profiles.id"), index=True)
    strategy: Mapped[str] = mapped_column(String(32))
    daily_minutes: Mapped[int] = mapped_column(Integer)
    readiness_score: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    job_profile: Mapped[JobProfile] = relationship(back_populates="plans")
    nodes: Mapped[list["LearningNode"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan", order_by="LearningNode.position"
    )


class LearningNode(Base):
    __tablename__ = "learning_nodes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    plan_id: Mapped[str] = mapped_column(ForeignKey("interview_plans.id"), index=True)
    topic: Mapped[str] = mapped_column(String(120))
    objective: Mapped[str] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer)
    estimated_minutes: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="locked")
    plan: Mapped[InterviewPlan] = relationship(back_populates="nodes")


class StudySession(Base):
    __tablename__ = "study_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    learning_node_id: Mapped[str] = mapped_column(ForeignKey("learning_nodes.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="started")
    earned_xp: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    user: Mapped[User] = relationship(back_populates="study_sessions")
