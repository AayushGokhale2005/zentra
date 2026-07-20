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
}

export interface DashboardData {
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
