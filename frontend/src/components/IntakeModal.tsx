import { useState, type FormEvent } from 'react'
import { X } from 'lucide-react'
import { api } from '../lib/api'

const DEFAULT_DESCRIPTION =
  'Paste the job description. If an LLM key is configured in Settings, the agent builds the plan. Otherwise a deterministic fallback plan is used.'

export function IntakeModal({
  onClose,
  onSaved,
  title = 'Set your interview target',
  description = DEFAULT_DESCRIPTION,
  submitLabel = 'Analyze & create plan',
}: {
  onClose: () => void
  onSaved: () => void
  title?: string
  description?: string
  submitLabel?: string
}) {
  const [company, setCompany] = useState('')
  const [role, setRole] = useState('')
  const [date, setDate] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const profile = await api.analyzeJob({
        company,
        role,
        interview_date: date,
        job_description: jobDescription,
      })
      await api.createPlan(profile.id)
      onSaved()
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save target')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <form className="modal" onSubmit={submit} onClick={(e) => e.stopPropagation()}>
        <button className="icon-btn close" type="button" onClick={onClose} aria-label="Close">
          <X size={18} />
        </button>
        <h2>{title}</h2>
        <p>{description}</p>
        {error && <p className="form-error">{error}</p>}
        <div className="field-row">
          <label>
            Company
            <input value={company} onChange={(e) => setCompany(e.target.value)} required />
          </label>
          <label>
            Role
            <input value={role} onChange={(e) => setRole(e.target.value)} required />
          </label>
        </div>
        <label>
          Interview date
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
        </label>
        <label>
          Job description
          <textarea
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            minLength={20}
            required
            placeholder="Paste the full job description…"
          />
        </label>
        <button className="btn btn-primary btn-full" type="submit" disabled={submitting}>
          {submitting ? 'Building plan…' : submitLabel}
        </button>
      </form>
    </div>
  )
}
