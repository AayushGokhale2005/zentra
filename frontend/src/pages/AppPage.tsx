import { useCallback, useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { IntakeModal } from '../components/IntakeModal'
import { Sidebar } from '../components/Sidebar'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import type { DashboardData } from '../types'
import { Dashboard } from './DashboardPage'

const emptyDashboard: DashboardData = {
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
}

export function AppPage() {
  const { user, loading } = useAuth()
  const [data, setData] = useState<DashboardData>(emptyDashboard)
  const [intake, setIntake] = useState(false)
  const [error, setError] = useState('')
  const [fetching, setFetching] = useState(true)

  const load = useCallback(async () => {
    setFetching(true)
    setError('')
    try {
      const dashboard = await api.dashboard()
      setData(dashboard)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard')
    } finally {
      setFetching(false)
    }
  }, [])

  useEffect(() => {
    if (user) void load()
  }, [user, load])

  if (loading) return <div className="page loading-page">Loading…</div>
  if (!user) return <Navigate to="/signin" replace />

  return (
    <div className="app-shell">
      <Sidebar company={data.company} role={data.role} />
      {error ? (
        <main className="main">
          <p className="form-error">{error}</p>
          <button className="btn btn-secondary" type="button" onClick={() => void load()}>
            Retry
          </button>
        </main>
      ) : fetching ? (
        <main className="main">
          <p className="muted">Loading dashboard…</p>
        </main>
      ) : (
        <Dashboard data={data} name={user.name} onChangeTarget={() => setIntake(true)} />
      )}
      {intake && <IntakeModal onClose={() => setIntake(false)} onSaved={() => void load()} />}
    </div>
  )
}
