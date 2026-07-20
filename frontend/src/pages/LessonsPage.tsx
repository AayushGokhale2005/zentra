import { useState } from 'react'
import { IntakeModal } from '../components/IntakeModal'
import { useAuth } from '../context/AuthContext'
import { useWorkspace } from '../context/WorkspaceContext'
import { Dashboard } from './DashboardPage'

export function LessonsPage() {
  const { user } = useAuth()
  const { data, loading, error, refresh } = useWorkspace()
  const [intake, setIntake] = useState(false)

  if (!user) return null

  return (
    <>
      {error ? (
        <main className="main">
          <p className="form-error">{error}</p>
          <button className="btn btn-secondary" type="button" onClick={() => void refresh()}>
            Retry
          </button>
        </main>
      ) : loading && !data.has_profile ? (
        <main className="main">
          <p className="muted">Loading lessons…</p>
        </main>
      ) : (
        <Dashboard
          data={data}
          name={user.name}
          onChangeTarget={() => setIntake(true)}
          onLessonComplete={() => void refresh()}
        />
      )}
      {intake && (
        <IntakeModal
          title="Create a workspace"
          description="Paste a job description. Each job becomes its own workspace with lessons, live coding, notes, and mock interviews."
          submitLabel="Create workspace"
          onClose={() => setIntake(false)}
          onSaved={() => {
            void refresh()
          }}
        />
      )}
    </>
  )
}
