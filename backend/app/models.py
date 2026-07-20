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
    active_job_profile_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    job_profiles: Mapped[list["JobProfile"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    study_sessions: Mapped[list["StudySession"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    settings: Mapped["UserSettings | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class UserSettings(Base):
    __tablename__ = "user_settings"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    llm_base_url: Mapped[str] = mapped_column(String(255), default="https://api.openai.com/v1")
    llm_model: Mapped[str] = mapped_column(String(120), default="gpt-4o-mini")
    llm_api_key_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    elevenlabs_api_key_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    elevenlabs_voice_id: Mapped[str] = mapped_column(String(64), default="JBFqnCBsd6RMkjVDRZzb")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    user: Mapped[User] = relationship(back_populates="settings")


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
    resources: Mapped[list] = mapped_column(JSON, default=list)
    plan: Mapped[InterviewPlan] = relationship(back_populates="nodes")


class Note(Base):
    __tablename__ = "notes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    job_profile_id: Mapped[str] = mapped_column(String(36), index=True)
    title: Mapped[str] = mapped_column(String(255), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ResumeProfile(Base):
    """One resume coach record per workspace (job profile)."""

    __tablename__ = "resume_profiles"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    job_profile_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, default="")
    draft_text: Mapped[str] = mapped_column(Text, default="")
    latex_source: Mapped[str] = mapped_column(Text, default="")
    tokens: Mapped[dict] = mapped_column(JSON, default=dict)
    coaching: Mapped[dict] = mapped_column(JSON, default=dict)
    chat_messages: Mapped[list] = mapped_column(JSON, default=list)
    pending_edits: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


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


class LessonContent(Base):
    __tablename__ = "lesson_contents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    learning_node_id: Mapped[str] = mapped_column(ForeignKey("learning_nodes.id"), unique=True, index=True)
    content: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CodingSession(Base):
    __tablename__ = "coding_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    job_profile_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    learning_node_id: Mapped[str | None] = mapped_column(ForeignKey("learning_nodes.id"), nullable=True, index=True)
    problem: Mapped[dict] = mapped_column(JSON, default=dict)
    submission: Mapped[str | None] = mapped_column(Text, nullable=True)
    review: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MockInterviewSession(Base):
    __tablename__ = "mock_interview_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    job_profile_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    script: Mapped[dict] = mapped_column(JSON, default=dict)
    transcript: Mapped[list] = mapped_column(JSON, default=list)
    current_question_index: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
