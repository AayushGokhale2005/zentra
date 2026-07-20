import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '../lib/api'
import type { DashboardData, WorkspaceSummary } from '../types'
import { useAuth } from './AuthContext'

interface WorkspaceContextValue {
  data: DashboardData
  workspaces: WorkspaceSummary[]
  activeId: string | null
  company: string | null
  role: string | null
  loading: boolean
  error: string
  refresh: () => Promise<void>
  activate: (id: string) => Promise<void>
}

const empty: DashboardData = {
  job_profile_id: null,
  company: null,
  role: null,
  interview_date: null,
  readiness_score: 0,
  total_xp: 0,
  focus_minutes: 0,
  current_node: null,
  nodes: [],
  weak_topics: [],
  has_profile: false,
  workspace_count: 0,
}

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null)

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  const [data, setData] = useState<DashboardData>(empty)
  const [workspaces, setWorkspaces] = useState<WorkspaceSummary[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const refresh = useCallback(async () => {
    if (!user) {
      setData(empty)
      setWorkspaces([])
      setActiveId(null)
      return
    }
    setLoading(true)
    setError('')
    try {
      const [dash, list] = await Promise.all([api.dashboard(), api.listWorkspaces()])
      setData(dash)
      setWorkspaces(list.workspaces)
      setActiveId(list.active_id ?? dash.job_profile_id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load workspace')
    } finally {
      setLoading(false)
    }
  }, [user])

  const activate = useCallback(
    async (id: string) => {
      setLoading(true)
      setError('')
      try {
        await api.activateWorkspace(id)
        await refresh()
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to switch workspace')
        setLoading(false)
      }
    },
    [refresh],
  )

  useEffect(() => {
    void refresh()
  }, [refresh])

  return (
    <WorkspaceContext.Provider
      value={{
        data,
        workspaces,
        activeId,
        company: data.company,
        role: data.role,
        loading,
        error,
        refresh,
        activate,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  )
}

export function useWorkspace() {
  const ctx = useContext(WorkspaceContext)
  if (!ctx) throw new Error('useWorkspace must be used within WorkspaceProvider')
  return ctx
}
