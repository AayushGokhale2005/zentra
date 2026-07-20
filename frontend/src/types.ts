export interface User {
  id: string
  name: string
  email: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface LearningNode {
  id: string
  topic: string
  objective: string
  position: number
  estimated_minutes: number
  status: string
  resources?: { title?: string; url?: string; snippet?: string; source?: string }[]
}

export interface DashboardData {
  job_profile_id: string | null
  company: string | null
  role: string | null
  interview_date: string | null
  readiness_score: number
  total_xp: number
  focus_minutes: number
  current_node: LearningNode | null
  nodes: LearningNode[]
  weak_topics: string[]
  has_profile: boolean
  workspace_count: number
}

export interface LeaderboardEntry { rank: number; name: string; total_xp: number; lessons_completed: number; is_current_user: boolean }
export interface LeaderboardData { entries: LeaderboardEntry[]; current_user_rank: number | null }

export interface WorkspaceSummary {
  id: string
  company: string
  role: string
  interview_date: string
  created_at: string
  is_active: boolean
}

export interface WorkspaceList {
  active_id: string | null
  workspaces: WorkspaceSummary[]
}

export interface JobProfileResult {
  id: string
  company: string
  role: string
  interview_date: string
  extracted_skills: string[]
  seniority: string
  responsibilities: string[]
  created_at: string
}

export interface LlmProvider {
  id: string
  name: string
  base_url: string
  models: string[]
  docs_url?: string
}

export interface UserSettings {
  llm_base_url: string
  llm_model: string
  llm_api_key_set: boolean
  llm_api_key_masked: string | null
  elevenlabs_api_key_set: boolean
  elevenlabs_api_key_masked: string | null
  elevenlabs_voice_id: string
  provider_id?: string
  providers?: LlmProvider[]
  provider_hint: string
}

export interface LessonContent {
  learning_node_id: string
  content: {
    title?: string
    summary?: string
    concepts?: string[]
    worked_example?: string
    practice_prompt?: string
    checklist?: string[]
    topic?: string
    objective?: string
    coding_focus?: string
    coding_problem?: Record<string, unknown>
    articles?: { title?: string; url?: string; snippet?: string; source?: string }[]
  }
  coding_session_id?: string | null
  coding_problem?: Record<string, unknown> | null
}

export interface Note {
  id: string
  job_profile_id: string
  title: string
  body: string
  created_at: string
  updated_at: string
}

export interface ResumeChatMessage {
  role: 'user' | 'assistant' | string
  content: string
}

export interface ResumePendingEdit {
  id: string
  title: string
  rationale?: string
  section?: string
  after?: string
}

export interface ResumeCoachData {
  id: string
  job_profile_id: string
  filename?: string | null
  raw_text: string
  draft_text?: string
  tokens?: Record<string, unknown>
  coaching: Record<string, unknown>
  chat_messages?: ResumeChatMessage[]
  pending_edits?: ResumePendingEdit[]
  has_resume: boolean
  has_pdf?: boolean
  created_at?: string | null
  updated_at?: string | null
}

export interface ResumeChatResult {
  reply: string
  messages: ResumeChatMessage[]
  pending_edits: ResumePendingEdit[]
  ready_to_accept: boolean
  coaching: Record<string, unknown>
}

export interface ResumeBuildEvent {
  phase: 'applying' | 'structuring' | 'writing_latex' | 'compiling' | 'done' | 'error' | string
  message: string
  pdf_url?: string
  bytes?: number
}
