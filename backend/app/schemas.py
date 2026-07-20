from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field


class SignUpRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class SignInRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class JobAnalyzeRequest(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    role: str = Field(min_length=1, max_length=160)
    interview_date: date
    job_description: str = Field(min_length=20, max_length=50_000)


class JobAnalysis(BaseModel):
    company: str
    role: str
    interview_date: date
    extracted_skills: list[str]
    seniority: str
    responsibilities: list[str]


class JobProfileResponse(JobAnalysis):
    id: str
    created_at: datetime


class PlanCreateRequest(BaseModel):
    job_profile_id: str
    daily_minutes: int = Field(default=45, ge=15, le=240)


class LearningNodeResponse(BaseModel):
    id: str
    topic: str
    objective: str
    position: int
    estimated_minutes: int
    status: str


class PlanResponse(BaseModel):
    id: str
    strategy: str
    daily_minutes: int
    readiness_score: int
    nodes: list[LearningNodeResponse]


class LessonStartRequest(BaseModel):
    learning_node_id: str


class LessonCompleteRequest(BaseModel):
    learning_node_id: str
    accuracy: int = Field(ge=0, le=100)


class StudySessionResponse(BaseModel):
    id: str
    status: str
    earned_xp: int


class DashboardResponse(BaseModel):
    company: str | None = None
    role: str | None = None
    interview_date: date | None = None
    readiness_score: int = 0
    total_xp: int = 0
    focus_minutes: int = 0
    current_node: LearningNodeResponse | None = None
    nodes: list[LearningNodeResponse] = []
    weak_topics: list[str] = []
    has_profile: bool = False
