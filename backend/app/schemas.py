from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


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


class SupabaseAuthRequest(BaseModel):
    access_token: str = Field(min_length=20, max_length=10_000)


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


class WorkspaceSummary(BaseModel):
    id: str
    company: str
    role: str
    interview_date: date
    created_at: datetime
    is_active: bool = False


class WorkspaceListResponse(BaseModel):
    active_id: str | None = None
    workspaces: list[WorkspaceSummary] = []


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
    resources: list[dict] = []

    model_config = {"from_attributes": True}

    @field_validator("resources", mode="before")
    @classmethod
    def coerce_resources(cls, value: object) -> list:
        return list(value) if isinstance(value, list) else []

    @classmethod
    def from_node(cls, node: object) -> "LearningNodeResponse":
        return cls.model_validate(node, from_attributes=True)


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
    job_profile_id: str | None = None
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
    workspace_count: int = 0


class LeaderboardEntry(BaseModel):
    rank: int
    name: str
    total_xp: int
    lessons_completed: int
    is_current_user: bool = False


class LeaderboardResponse(BaseModel):
    entries: list[LeaderboardEntry] = []
    current_user_rank: int | None = None


class SettingsUpdateRequest(BaseModel):
    llm_base_url: str | None = Field(default=None, max_length=255)
    llm_model: str | None = Field(default=None, max_length=120)
    llm_api_key: str | None = Field(default=None, max_length=512)
    clear_llm_api_key: bool = False
    elevenlabs_api_key: str | None = Field(default=None, max_length=512)
    clear_elevenlabs_api_key: bool = False
    elevenlabs_voice_id: str | None = Field(default=None, max_length=64)


class SettingsResponse(BaseModel):
    llm_base_url: str
    llm_model: str
    llm_api_key_set: bool
    llm_api_key_masked: str | None = None
    elevenlabs_api_key_set: bool
    elevenlabs_api_key_masked: str | None = None
    elevenlabs_voice_id: str
    provider_id: str = "openai"
    providers: list[dict] = []
    provider_hint: str = "Default is OpenAI. Switch to any OpenAI-compatible /v1 provider."


class LessonGenerateRequest(BaseModel):
    learning_node_id: str


class LessonContentResponse(BaseModel):
    learning_node_id: str
    content: dict
    coding_session_id: str | None = None
    coding_problem: dict | None = None


class LessonAnswerRequest(BaseModel):
    learning_node_id: str
    answer: str = Field(min_length=1, max_length=12_000)


class LessonAnswerResponse(BaseModel):
    learning_node_id: str
    score: int
    verdict: str
    feedback: str
    model_answer: str


class CodingStartRequest(BaseModel):
    learning_node_id: str | None = None


class CodingStartResponse(BaseModel):
    session_id: str
    problem: dict


class CodingSubmitRequest(BaseModel):
    session_id: str
    code: str = Field(min_length=1, max_length=50_000)


class CodingSubmitResponse(BaseModel):
    session_id: str
    review: dict


class MockInterviewStartResponse(BaseModel):
    session_id: str
    script: dict
    opening_audio_base64: str | None = None
    mime_type: str = "audio/mpeg"


class MockInterviewSpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class MockInterviewSpeakResponse(BaseModel):
    audio_base64: str
    mime_type: str = "audio/mpeg"


class MockInterviewReplyRequest(BaseModel):
    session_id: str
    answer: str = Field(min_length=1, max_length=8000)


class MockInterviewReplyResponse(BaseModel):
    session_id: str
    spoken_reply: str
    audio_base64: str
    mime_type: str = "audio/mpeg"
    feedback: str = ""
    next_question: dict | None = None
    next_question_audio_base64: str | None = None
    status: str
    current_question_index: int
    done: bool = False


class NoteCreateRequest(BaseModel):
    title: str = Field(default="", max_length=255)
    body: str = Field(default="", max_length=200_000)


class NoteUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    body: str | None = Field(default=None, max_length=200_000)


class NoteResponse(BaseModel):
    id: str
    job_profile_id: str
    title: str
    body: str
    created_at: datetime
    updated_at: datetime


class ResumeResponse(BaseModel):
    id: str
    job_profile_id: str
    filename: str | None = None
    raw_text: str = ""
    draft_text: str = ""
    tokens: dict = {}
    coaching: dict = {}
    chat_messages: list[dict] = []
    pending_edits: list[dict] = []
    has_resume: bool = False
    has_pdf: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ResumeChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ResumeChatResponse(BaseModel):
    reply: str
    messages: list[dict] = []
    pending_edits: list[dict] = []
    ready_to_accept: bool = False
    coaching: dict = {}
