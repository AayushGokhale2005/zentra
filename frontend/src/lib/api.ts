import type {
  AuthResponse,
  DashboardData,
  JobProfileResult,
  LessonContent,
  Note,
  ResumeBuildEvent,
  ResumeChatResult,
  ResumeCoachData,
  User,
  UserSettings,
  WorkspaceList,
  WorkspaceSummary,
} from '../types'

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
const TOKEN_KEY = 'zentra_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (!headers.has('Content-Type') && options.body && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (!response.ok) {
    let detail = 'Request failed'
    try {
      const data = await response.json()
      detail = typeof data.detail === 'string' ? data.detail : detail
    } catch {
      /* ignore */
    }
    throw new Error(detail)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export const api = {
  signup(body: { name: string; email: string; password: string }) {
    return request<AuthResponse>('/auth/signup', { method: 'POST', body: JSON.stringify(body) })
  },
  signin(body: { email: string; password: string }) {
    return request<AuthResponse>('/auth/signin', { method: 'POST', body: JSON.stringify(body) })
  },
  signinWithSupabase(access_token: string) {
    return request<AuthResponse>('/auth/supabase', { method: 'POST', body: JSON.stringify({ access_token }) })
  },
  me() {
    return request<User>('/auth/me')
  },
  dashboard() {
    return request<DashboardData>('/dashboard')
  },
  leaderboard() {
    return request<import('../types').LeaderboardData>('/leaderboard')
  },
  listWorkspaces() {
    return request<WorkspaceList>('/jobs')
  },
  activateWorkspace(profile_id: string) {
    return request<WorkspaceSummary>(`/jobs/${profile_id}/activate`, { method: 'POST' })
  },
  analyzeJob(body: {
    company: string
    role: string
    interview_date: string
    job_description: string
  }) {
    return request<JobProfileResult>('/jobs/analyze', { method: 'POST', body: JSON.stringify(body) })
  },
  createPlan(job_profile_id: string, daily_minutes = 45) {
    return request<{ id: string }>('/plan/create', {
      method: 'POST',
      body: JSON.stringify({ job_profile_id, daily_minutes }),
    })
  },
  getSettings() {
    return request<UserSettings>('/settings')
  },
  updateSettings(body: {
    llm_base_url?: string
    llm_model?: string
    llm_api_key?: string
    clear_llm_api_key?: boolean
    elevenlabs_api_key?: string
    clear_elevenlabs_api_key?: boolean
    elevenlabs_voice_id?: string
  }) {
    return request<UserSettings>('/settings', { method: 'PUT', body: JSON.stringify(body) })
  },
  generateLesson(learning_node_id: string) {
    return request<LessonContent>('/agent/lesson', {
      method: 'POST',
      body: JSON.stringify({ learning_node_id }),
    })
  },
  answerLesson(learning_node_id: string, answer: string) {
    return request<{
      learning_node_id: string
      score: number
      verdict: string
      feedback: string
      model_answer: string
    }>('/agent/lesson/answer', {
      method: 'POST',
      body: JSON.stringify({ learning_node_id, answer }),
    })
  },
  startCoding(learning_node_id?: string) {
    return request<{ session_id: string; problem: Record<string, unknown> }>('/agent/coding/start', {
      method: 'POST',
      body: JSON.stringify({ learning_node_id: learning_node_id || null }),
    })
  },
  submitCoding(session_id: string, code: string) {
    return request<{ session_id: string; review: Record<string, unknown> }>('/agent/coding/submit', {
      method: 'POST',
      body: JSON.stringify({ session_id, code }),
    })
  },
  startInterview() {
    return request<{
      session_id: string
      script: Record<string, unknown>
      opening_audio_base64?: string | null
      mime_type: string
    }>('/agent/interview/start', {
      method: 'POST',
    })
  },
  speakInterview(text: string) {
    return request<{ audio_base64: string; mime_type: string }>('/agent/interview/speak', {
      method: 'POST',
      body: JSON.stringify({ text }),
    })
  },
  replyInterview(session_id: string, answer: string) {
    return request<{
      session_id: string
      spoken_reply: string
      audio_base64: string
      mime_type: string
      feedback: string
      next_question: { id?: string; type?: string; question?: string } | null
      next_question_audio_base64: string | null
      status: string
      current_question_index: number
      done: boolean
    }>('/agent/interview/reply', {
      method: 'POST',
      body: JSON.stringify({ session_id, answer }),
    })
  },
  listNotes() {
    return request<Note[]>('/notes')
  },
  createNote(body: { title?: string; body?: string } = {}) {
    return request<Note>('/notes', { method: 'POST', body: JSON.stringify(body) })
  },
  updateNote(id: string, body: { title?: string; body?: string }) {
    return request<Note>(`/notes/${id}`, { method: 'PUT', body: JSON.stringify(body) })
  },
  deleteNote(id: string) {
    return request<void>(`/notes/${id}`, { method: 'DELETE' })
  },
  getResume() {
    return request<ResumeCoachData>('/resume')
  },
  uploadResume(file: File) {
    const body = new FormData()
    body.append('file', file)
    return request<ResumeCoachData>('/resume/upload', { method: 'POST', body })
  },
  reanalyzeResume() {
    return request<ResumeCoachData>('/resume/reanalyze', { method: 'POST' })
  },
  chatResume(message: string) {
    return request<ResumeChatResult>('/resume/chat', {
      method: 'POST',
      body: JSON.stringify({ message }),
    })
  },
  async acceptResumeChanges(onEvent: (event: ResumeBuildEvent) => void) {
    const headers = new Headers()
    const token = getToken()
    if (token) headers.set('Authorization', `Bearer ${token}`)
    headers.set('Content-Type', 'application/json')

    const response = await fetch(`${API_BASE}/resume/accept`, {
      method: 'POST',
      headers,
      body: JSON.stringify({}),
    })
    if (!response.ok) {
      let detail = 'Unable to generate resume PDF'
      try {
        const data = await response.json()
        detail = typeof data.detail === 'string' ? data.detail : detail
      } catch {
        /* ignore */
      }
      throw new Error(detail)
    }

    const reader = response.body?.getReader()
    if (!reader) throw new Error('No response stream from resume builder')
    const decoder = new TextDecoder()
    let buffer = ''
    let last: ResumeBuildEvent | null = null

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() ?? ''
      for (const line of lines) {
        const trimmed = line.trim()
        if (!trimmed) continue
        try {
          const event = JSON.parse(trimmed) as ResumeBuildEvent
          last = event
          onEvent(event)
        } catch {
          /* ignore partial JSON */
        }
      }
    }
    if (buffer.trim()) {
      try {
        const event = JSON.parse(buffer.trim()) as ResumeBuildEvent
        last = event
        onEvent(event)
      } catch {
        /* ignore */
      }
    }
    return last
  },
  resumePdfUrl() {
    return `${API_BASE}/resume/pdf`
  },
  async openResumePdf() {
    const headers = new Headers()
    const token = getToken()
    if (token) headers.set('Authorization', `Bearer ${token}`)
    const response = await fetch(`${API_BASE}/resume/pdf`, { headers })
    if (!response.ok) throw new Error('Unable to open resume PDF')
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank', 'noopener,noreferrer')
    window.setTimeout(() => URL.revokeObjectURL(url), 60_000)
  },
  rebuildPlan() {
    return request<{ id: string }>('/plan/rebuild', { method: 'POST' })
  },
}
