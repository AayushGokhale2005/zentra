import { useState, type FormEvent } from 'react'
import { X } from 'lucide-react'
import { api } from '../lib/api'

export function IntakeModal({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [company, setCompany] = useState('')
  const [role, setRole] = useState('')
  const [date, setDate] = useState('')
  const [description, setDescription] = useState('')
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
        job_description: description,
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
        <h2>Set your interview target</h2>
        <p>We will extract skills and build a plan from the job description.</p>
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
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            minLength={20}
            required
            placeholder="Paste the full job description…"
          />
        </label>
        <button className="btn btn-primary btn-full" type="submit" disabled={submitting}>
          {submitting ? 'Building plan…' : 'Analyze & create plan'}
        </button>
      </form>
    </div>
  )
}
