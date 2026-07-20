import type { AuthResponse, DashboardData, JobProfileResult, User } from '../types'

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
  if (!headers.has('Content-Type') && options.body) {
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
  me() {
    return request<User>('/auth/me')
  },
  dashboard() {
    return request<DashboardData>('/dashboard')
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
}
