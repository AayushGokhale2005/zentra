import { useEffect, useMemo, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  ChevronDown,
  ChevronRight,
  Code2,
  Lightbulb,
  ListChecks,
  RefreshCw,
  Send,
} from 'lucide-react'
import { Markdown } from '../components/Markdown'
import { CodeEditor } from '../components/CodeEditor'
import { StudioHeader } from '../components/StudioChrome'
import { api } from '../lib/api'
import { useWorkspace } from '../context/WorkspaceContext'

type Example = {
  input?: string
  output?: string
  explanation?: string
}

export function CodingPage() {
  const { data } = useWorkspace()
  const [searchParams] = useSearchParams()
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [problem, setProblem] = useState<Record<string, unknown> | null>(null)
  const [code, setCode] = useState('')
  const [review, setReview] = useState<Record<string, unknown> | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [leftTab, setLeftTab] = useState<'description' | 'hints'>('description')
  const [consoleOpen, setConsoleOpen] = useState(true)
  const startedRef = useRef(false)
  const starterRef = useRef('')

  const difficulty = String(problem?.difficulty ?? 'medium').toLowerCase()
  const examples = useMemo(() => {
    const raw = problem?.examples
    return Array.isArray(raw) ? (raw as Example[]) : []
  }, [problem])
  const constraints = useMemo(() => {
    const raw = problem?.constraints
    return Array.isArray(raw) ? (raw as string[]) : []
  }, [problem])
  const hints = useMemo(() => {
    const raw = problem?.hints
    return Array.isArray(raw) ? (raw as string[]) : []
  }, [problem])

  async function startSession(nodeId?: string | null) {
    setLoading(true)
    setError('')
    setReview(null)
    setLeftTab('description')
    try {
      const result = await api.startCoding(nodeId || undefined)
      setSessionId(result.session_id)
      setProblem(result.problem)
      const starter = String(result.problem.starter_code ?? 'def solve():\n    pass\n')
      starterRef.current = starter
      setCode(starter)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start coding session')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (startedRef.current) return
    startedRef.current = true
    const fromQuery = searchParams.get('node')
    const nodeId = fromQuery || data.current_node?.id || null
    void startSession(nodeId)
  }, [data.current_node?.id, searchParams])

  async function submit() {
    if (!sessionId) return
    setLoading(true)
    setError('')
    setConsoleOpen(true)
    try {
      const result = await api.submitCoding(sessionId, code)
      setReview(result.review)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to review submission')
    } finally {
      setLoading(false)
    }
  }

  function resetCode() {
    setCode(starterRef.current || 'def solve():\n    pass\n')
    setReview(null)
  }

  return (
    <main className="main studio coding-workspace">
      <StudioHeader
        kicker={
          <>
            <Code2 size={12} strokeWidth={2} /> Live coding
          </>
        }
        title={problem ? String(problem.title ?? 'Problem') : 'Practice problem'}
        meta={
          data.has_profile
            ? `${data.company} · ${data.role}${problem?.topic ? ` · ${String(problem.topic)}` : ''}`
            : 'Generate a role-aligned coding problem and get interview-style feedback.'
        }
        actions={
          <button
            type="button"
            className="btn btn-secondary btn-app"
            onClick={() => void startSession(data.current_node?.id)}
            disabled={loading}
          >
            <RefreshCw size={14} strokeWidth={2} /> New problem
          </button>
        }
      />

      {error && <p className="form-error coding-banner-error">{error}</p>}

      {loading && !problem ? (
        <div className="studio-shell studio-center lc-loading">
          <RefreshCw size={16} strokeWidth={2} className="spin" />
          <span>Generating problem…</span>
        </div>
      ) : problem ? (
        <div className="studio-shell lc-shell">
          <aside className="lc-left studio-rail">
            <div className="lc-tabs">
              <button
                type="button"
                className={leftTab === 'description' ? 'lc-tab active' : 'lc-tab'}
                onClick={() => setLeftTab('description')}
              >
                <ListChecks size={14} strokeWidth={2} /> Description
              </button>
              <button
                type="button"
                className={leftTab === 'hints' ? 'lc-tab active' : 'lc-tab'}
                onClick={() => setLeftTab('hints')}
              >
                <Lightbulb size={14} strokeWidth={2} /> Hints
                {hints.length > 0 ? <span className="lc-tab-count">{hints.length}</span> : null}
              </button>
            </div>

            <div className="lc-left-scroll">
              {leftTab === 'description' ? (
                <>
                  <div className="lc-problem-head">
                    <div className="lc-meta-row">
                      <span className={`lc-diff lc-diff-${difficulty}`}>{difficulty}</span>
                      {problem.topic ? <span className="lc-topic">{String(problem.topic)}</span> : null}
                    </div>
                  </div>

                  <div className="lc-body">
                    <Markdown>{String(problem.prompt ?? '')}</Markdown>
                  </div>

                  {examples.length > 0 && (
                    <div className="lc-section">
                      {examples.map((ex, i) => (
                        <div className="lc-example" key={`${ex.input ?? ''}-${i}`}>
                          <h3>Example {i + 1}:</h3>
                          <pre className="lc-io">
                            <strong>Input:</strong> {ex.input ?? '—'}
                            {'\n'}
                            <strong>Output:</strong> {ex.output ?? '—'}
                            {ex.explanation ? `\nExplanation: ${ex.explanation}` : ''}
                          </pre>
                        </div>
                      ))}
                    </div>
                  )}

                  {constraints.length > 0 && (
                    <div className="lc-section">
                      <h3>Constraints:</h3>
                      <ul className="lc-list">
                        {constraints.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              ) : (
                <div className="lc-section">
                  {hints.length === 0 ? (
                    <p className="lc-muted">No hints for this problem.</p>
                  ) : (
                    <ul className="lc-list lc-hints">
                      {hints.map((item, i) => (
                        <li key={item}>
                          <span className="lc-hint-n">Hint {i + 1}</span>
                          {item}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>
          </aside>

          <section className="lc-right">
            <div className="lc-editor-bar">
              <div className="lc-lang">
                <Code2 size={14} strokeWidth={2} />
                <select aria-label="Language" defaultValue="python" disabled>
                  <option value="python">Python3</option>
                </select>
              </div>
              <button type="button" className="lc-bar-btn" onClick={resetCode} disabled={loading}>
                <RefreshCw size={13} strokeWidth={2} /> Reset
              </button>
            </div>

            <CodeEditor value={code} onChange={setCode} ariaLabel="Code editor" />

            <div className="lc-console">
              <button
                type="button"
                className="lc-console-toggle"
                onClick={() => setConsoleOpen((v) => !v)}
              >
                {consoleOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                Console
                {review ? (
                  <span className={`lc-verdict-chip ${(String(review.verdict) || '').toLowerCase()}`}>
                    {String(review.verdict)} · {String(review.score)}/100
                  </span>
                ) : null}
              </button>

              {consoleOpen && (
                <div className="lc-console-body">
                  {!review && !error ? (
                    <p className="lc-muted">Submit your solution to see interview feedback here.</p>
                  ) : null}
                  {review && (
                    <div className="lc-review">
                      <p>{String(review.correctness ?? '')}</p>
                      {review.complexity ? <p>{String(review.complexity)}</p> : null}
                      {review.style ? <p>{String(review.style)}</p> : null}
                      {Array.isArray(review.improvements) && (review.improvements as string[]).length > 0 && (
                        <>
                          <h4>Improvements</h4>
                          <ul className="lc-list">
                            {(review.improvements as string[]).map((item) => (
                              <li key={item}>{item}</li>
                            ))}
                          </ul>
                        </>
                      )}
                      {review.follow_up_question ? (
                        <p>
                          <strong>Follow-up:</strong> {String(review.follow_up_question)}
                        </p>
                      ) : null}
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="lc-actions">
              <button
                type="button"
                className="btn btn-primary btn-app lc-submit"
                onClick={() => void submit()}
                disabled={loading || !sessionId}
              >
                <Send size={14} strokeWidth={2} /> {loading ? 'Submitting…' : 'Submit'}
              </button>
            </div>
          </section>
        </div>
      ) : null}
    </main>
  )
}
