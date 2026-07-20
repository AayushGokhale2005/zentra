import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  Check,
  FileText,
  FileUp,
  LoaderCircle,
  RefreshCw,
  Send,
  Sparkles,
  Target,
  Upload,
  UserRound,
} from 'lucide-react'
import { Markdown } from '../components/Markdown'
import { StudioEmpty, StudioHeader } from '../components/StudioChrome'
import { api } from '../lib/api'
import type { ResumeBuildEvent, ResumeChatMessage, ResumeCoachData, ResumePendingEdit } from '../types'
import { useWorkspace } from '../context/WorkspaceContext'

const BUILD_PHASES = [
  { id: 'applying', label: 'Applying edits' },
  { id: 'structuring', label: 'Structuring resume' },
  { id: 'writing_latex', label: 'Writing LaTeX' },
  { id: 'compiling', label: 'Compiling PDF' },
] as const

export function ResumeCoachPage() {
  const { data, refresh } = useWorkspace()
  const [resume, setResume] = useState<ResumeCoachData | null>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [rebuilding, setRebuilding] = useState(false)
  const [chatInput, setChatInput] = useState('')
  const [chatting, setChatting] = useState(false)
  const [building, setBuilding] = useState(false)
  const [buildEvent, setBuildEvent] = useState<ResumeBuildEvent | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const inputRef = useRef<HTMLInputElement | null>(null)
  const chatEndRef = useRef<HTMLDivElement | null>(null)

  const messages: ResumeChatMessage[] = resume?.chat_messages ?? []
  const pendingEdits: ResumePendingEdit[] = resume?.pending_edits ?? []
  const coaching = resume?.coaching ?? {}
  const tokens = resume?.tokens ?? {}
  const matched = asStringList(tokens.matched_job_skills)

  useEffect(() => {
    if (!data.has_profile) {
      setLoading(false)
      return
    }
    setLoading(true)
    setError('')
    void api
      .getResume()
      .then((row) => setResume(row))
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to load resume'))
      .finally(() => setLoading(false))
  }, [data.has_profile, data.job_profile_id])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length, building, buildEvent?.message])

  async function onFileChange(file: File | null) {
    if (!file) return
    setUploading(true)
    setError('')
    setNotice('')
    setBuildEvent(null)
    try {
      const row = await api.uploadResume(file)
      setResume(row)
      setNotice(`Tokenized “${file.name}”. Let’s coach it against this JD.`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to upload resume')
    } finally {
      setUploading(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  async function onChat(event: FormEvent) {
    event.preventDefault()
    const text = chatInput.trim()
    if (!text || chatting || building) return
    setChatting(true)
    setError('')
    setChatInput('')
    setResume((prev) =>
      prev
        ? {
            ...prev,
            chat_messages: [...(prev.chat_messages ?? []), { role: 'user', content: text }],
          }
        : prev,
    )
    try {
      const result = await api.chatResume(text)
      setResume((prev) =>
        prev
          ? {
              ...prev,
              chat_messages: result.messages,
              pending_edits: result.pending_edits,
              coaching: result.coaching ?? prev.coaching,
            }
          : prev,
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to chat with resume coach')
    } finally {
      setChatting(false)
    }
  }

  async function acceptChanges() {
    if (building) return
    setBuilding(true)
    setError('')
    setNotice('')
    setBuildEvent({ phase: 'applying', message: 'Starting…' })
    try {
      const last = await api.acceptResumeChanges((event) => {
        setBuildEvent(event)
        if (event.phase === 'error') {
          setError(event.message)
        }
      })
      if (last?.phase === 'done') {
        setNotice('LaTeX resume compiled. Opening PDF…')
        const refreshed = await api.getResume()
        setResume(refreshed)
        await api.openResumePdf()
      } else if (last?.phase === 'error') {
        setError(last.message)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to generate PDF')
    } finally {
      setBuilding(false)
    }
  }

  async function rebuildPlan() {
    setRebuilding(true)
    setError('')
    setNotice('')
    try {
      await api.rebuildPlan()
      await refresh()
      setNotice('Lesson plan rebuilt using resume focus topics from this job description.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to rebuild plan')
    } finally {
      setRebuilding(false)
    }
  }

  if (!data.has_profile) {
    return (
      <main className="main studio">
        <StudioEmpty
          icon={<UserRound size={22} strokeWidth={1.6} />}
          title="Resume Coach needs a workspace"
        >
          <p>Create a workspace from a job description first, then upload your resume file.</p>
        </StudioEmpty>
      </main>
    )
  }

  const phaseIndex = BUILD_PHASES.findIndex((p) => p.id === buildEvent?.phase)
  const showAccept = Boolean(resume?.has_resume && (pendingEdits.length > 0 || messages.length > 1))

  return (
    <main className="main studio">
      <StudioHeader
        kicker={
          <>
            <UserRound size={12} strokeWidth={2} /> Resume Coach
          </>
        }
        title="Conversational resume coaching"
        meta={
          <>
            <Target size={13} strokeWidth={1.75} /> {data.company} · {data.role}
            {coaching.alignment_score != null ? ` · ${String(coaching.alignment_score)}/100 fit` : ''}
          </>
        }
        actions={
          resume?.has_pdf ? (
            <button type="button" className="btn btn-secondary btn-app" onClick={() => void api.openResumePdf()}>
              <FileText size={14} /> Open PDF
            </button>
          ) : null
        }
      />

      {error ? <p className="form-error">{error}</p> : null}
      {notice ? <p className="form-success">{notice}</p> : null}

      {loading ? (
        <p className="muted">Loading resume…</p>
      ) : (
        <div className={`studio-shell resume-chat-shell ${building ? 'is-building' : ''}`}>
          <aside className="studio-pane studio-rail resume-side">
            <h2>Resume file</h2>
            <p className="muted">Upload PDF, DOCX, or TXT. Then chat about improvements for this JD.</p>

            <label className={`resume-dropzone ${uploading ? 'is-busy' : ''}`}>
              <input
                ref={inputRef}
                type="file"
                accept=".pdf,.docx,.txt,.md,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
                disabled={uploading || building}
                onChange={(e) => void onFileChange(e.target.files?.[0] ?? null)}
              />
              <Upload size={20} strokeWidth={1.75} />
              <strong>{uploading ? 'Tokenizing & coaching…' : 'Drop or choose a resume'}</strong>
              <span>PDF, DOCX, or TXT · up to 8MB</span>
            </label>

            {resume?.has_resume ? (
              <div className="resume-file-meta">
                <FileUp size={14} strokeWidth={2} />
                <div>
                  <b>{resume.filename || 'Uploaded resume'}</b>
                  <small>
                    {String(tokens.word_count ?? '—')} words
                    {matched.length ? ` · ${matched.length} JD skills matched` : ''}
                  </small>
                </div>
              </div>
            ) : null}

            {pendingEdits.length > 0 ? (
              <div className="resume-edits">
                <p className="studio-rail-label">Pending edits</p>
                <ul>
                  {pendingEdits.map((edit) => (
                    <li key={edit.id}>
                      <b>{edit.title}</b>
                      {edit.rationale ? <span>{edit.rationale}</span> : null}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}

            <div className="settings-actions">
              <button
                className="btn btn-secondary btn-app"
                type="button"
                onClick={() => void rebuildPlan()}
                disabled={rebuilding || !resume?.has_resume || building}
              >
                {rebuilding ? <RefreshCw size={14} className="spin" /> : <RefreshCw size={14} />}
                {rebuilding ? 'Rebuilding…' : 'Rebuild lesson plan'}
              </button>
            </div>
          </aside>

          <section className="resume-chat-pane">
            {!resume?.has_resume ? (
              <div className="studio-empty">
                <Sparkles size={22} strokeWidth={1.6} />
                <h1>Upload to start the conversation</h1>
                <p>I’ll review your resume against this job description and coach you through rewrites.</p>
              </div>
            ) : (
              <>
                <div className="resume-chat-log">
                  {messages.map((line, index) => (
                    <div key={`${line.role}-${index}`} className={`resume-bubble ${line.role}`}>
                      <span className="resume-bubble-role">
                        {line.role === 'user' ? 'You' : 'Coach'}
                      </span>
                      <div className="resume-bubble-body">
                        <Markdown>{line.content}</Markdown>
                      </div>
                    </div>
                  ))}
                  {chatting ? (
                    <div className="resume-bubble assistant is-typing">
                      <span className="resume-bubble-role">Coach</span>
                      <p>Thinking…</p>
                    </div>
                  ) : null}
                  <div ref={chatEndRef} />
                </div>

                <div className="resume-chat-footer">
                  {showAccept ? (
                    <button
                      type="button"
                      className="btn btn-primary btn-app resume-accept"
                      onClick={() => void acceptChanges()}
                      disabled={building || chatting}
                    >
                      {building ? <LoaderCircle size={14} className="spin" /> : <Check size={14} />}
                      {building ? 'Writing resume…' : 'Accept changes'}
                    </button>
                  ) : null}

                  <form className="resume-chat-form" onSubmit={onChat}>
                    <textarea
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      placeholder="Ask for stronger bullets, a tighter summary, skill ordering…"
                      rows={2}
                      disabled={chatting || building}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && !e.shiftKey) {
                          e.preventDefault()
                          e.currentTarget.form?.requestSubmit()
                        }
                      }}
                    />
                    <button
                      className="btn btn-primary btn-app"
                      type="submit"
                      disabled={chatting || building || !chatInput.trim()}
                    >
                      <Send size={14} />
                    </button>
                  </form>
                </div>
              </>
            )}
          </section>

          {building || buildEvent ? (
            <div className={`resume-status-bar ${buildEvent?.phase === 'error' ? 'is-error' : ''} ${buildEvent?.phase === 'done' ? 'is-done' : ''}`}>
              <div className="resume-status-main">
                {buildEvent?.phase === 'done' ? (
                  <Check size={14} />
                ) : buildEvent?.phase === 'error' ? (
                  <span className="resume-status-dot" />
                ) : (
                  <LoaderCircle size={14} className="spin" />
                )}
                <span>{buildEvent?.message || 'Working…'}</span>
              </div>
              <div className="resume-status-phases" aria-hidden="true">
                {BUILD_PHASES.map((phase, index) => {
                  const active = phase.id === buildEvent?.phase
                  const done =
                    buildEvent?.phase === 'done' || (phaseIndex >= 0 && index < phaseIndex)
                  return (
                    <span
                      key={phase.id}
                      className={`resume-status-phase ${active ? 'is-active' : ''} ${done ? 'is-done' : ''}`}
                    >
                      {phase.label}
                    </span>
                  )
                })}
              </div>
            </div>
          ) : null}
        </div>
      )}
    </main>
  )
}

function asStringList(value: unknown): string[] {
  if (!Array.isArray(value)) return []
  return value.map((item) => String(item)).filter(Boolean)
}
