import { useMemo, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  CircleDashed,
  Clock3,
  Code2,
  ExternalLink,
  LockKeyhole,
  Newspaper,
  Play,
  RefreshCw,
  Send,
  Target,
} from 'lucide-react'
import { LessonPathMap } from '../components/LessonPathMap'
import { Markdown } from '../components/Markdown'
import { StudioEmpty, StudioHeader } from '../components/StudioChrome'
import { api } from '../lib/api'
import type { DashboardData, LessonContent } from '../types'

type LessonTab = 'study' | 'practice' | 'reading'
type ArticleLink = { title?: string; url?: string; snippet?: string; source?: string }

function statusLabel(status: string) {
  if (status === 'mastered') return 'Done'
  if (status === 'active') return 'Now'
  return 'Next'
}

function StatusIcon({ status }: { status: string }) {
  if (status === 'mastered') return <CheckCircle2 size={14} strokeWidth={1.75} />
  if (status === 'active') return <CircleDashed size={14} strokeWidth={1.75} />
  return <LockKeyhole size={14} strokeWidth={1.75} />
}

export function Dashboard({
  data,
  name,
  onChangeTarget,
  onLessonComplete,
}: {
  data: DashboardData
  name: string
  onChangeTarget: () => void
  onLessonComplete?: () => void
}) {
  const [lesson, setLesson] = useState<LessonContent['content'] | null>(null)
  const [codingProblem, setCodingProblem] = useState<Record<string, unknown> | null>(null)
  const [lessonError, setLessonError] = useState('')
  const [lessonLoading, setLessonLoading] = useState(false)
  const [answer, setAnswer] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [tab, setTab] = useState<LessonTab>('study')
  const [selectedId, setSelectedId] = useState<string | null>(data.current_node?.id ?? data.nodes[0]?.id ?? null)
  const [feedback, setFeedback] = useState<{
    score: number
    verdict: string
    feedback: string
    model_answer: string
  } | null>(null)

  const days = data.interview_date
    ? Math.max(0, Math.ceil((new Date(data.interview_date + 'T00:00:00').getTime() - Date.now()) / 86400000))
    : null
  const current =
    data.nodes.find((n) => n.id === selectedId) ?? data.current_node ?? data.nodes[0] ?? null
  const firstName = name.split(' ')[0]
  const mastered = data.nodes.filter((n) => n.status === 'mastered').length

  const articles = useMemo(() => {
    if (!current) return [] as ArticleLink[]
    if (Array.isArray(lesson?.articles) && lesson.articles.length > 0) {
      return lesson.articles as ArticleLink[]
    }
    return (current.resources ?? []) as ArticleLink[]
  }, [current, lesson])

  function selectNode(id: string) {
    if (id === selectedId) return
    setSelectedId(id)
    setLesson(null)
    setCodingProblem(null)
    setFeedback(null)
    setAnswer('')
    setTab('study')
    setLessonError('')
  }

  async function loadLesson() {
    if (!current) return
    setLessonLoading(true)
    setLessonError('')
    setFeedback(null)
    setAnswer('')
    setTab('study')
    try {
      const result = await api.generateLesson(current.id)
      setLesson(result.content)
      setCodingProblem(result.coding_problem ?? result.content.coding_problem ?? null)
    } catch (err) {
      setLessonError(err instanceof Error ? err.message : 'Unable to generate lesson')
    } finally {
      setLessonLoading(false)
    }
  }

  async function submitAnswer(event: FormEvent) {
    event.preventDefault()
    if (!current || !answer.trim()) return
    setSubmitting(true)
    setLessonError('')
    try {
      const result = await api.answerLesson(current.id, answer.trim())
      setFeedback(result)
      onLessonComplete?.()
    } catch (err) {
      setLessonError(err instanceof Error ? err.message : 'Unable to review answer')
    } finally {
      setSubmitting(false)
    }
  }

  if (!data.has_profile) {
    return (
      <main className="main studio">
        <StudioEmpty
          icon={<Target size={22} strokeWidth={1.6} />}
          title={`Welcome, ${firstName}`}
          action={
            <button className="btn btn-primary btn-app" type="button" onClick={onChangeTarget}>
              Paste a job description
            </button>
          }
        >
          <p>Create a workspace from a job description to unlock lessons for that role.</p>
        </StudioEmpty>
      </main>
    )
  }

  return (
    <main className="main studio">
      <StudioHeader
        kicker="Lessons"
        title={data.company}
        meta={
          <>
            {data.role}
            {days != null ? ` · ${days}d left` : ''}
            {` · ${mastered}/${data.nodes.length || 0} done`}
            {` · ${data.readiness_score}% ready`}
          </>
        }
        actions={
          codingProblem && current ? (
            <Link to={`/app/coding?node=${current.id}`} className="btn btn-secondary btn-app">
              <Code2 size={14} strokeWidth={2} /> Coding
            </Link>
          ) : null
        }
      />

      <div className="studio-shell lesson-layout">
        <aside className="lesson-rail duo-rail" aria-label="Lesson path">
          {data.nodes.length > 0 ? (
            <LessonPathMap nodes={data.nodes} selectedId={current?.id ?? null} onSelect={selectNode} />
          ) : (
            <p className="muted">No lessons yet.</p>
          )}
        </aside>

        <section className="lesson-canvas">
          {!current ? (
            <div className="lesson-state">
              <h2>Path complete</h2>
              <p>All topics are done. Keep sharp with live coding or a mock interview.</p>
            </div>
          ) : !lesson ? (
            <div className="lesson-state lesson-start">
              <div className="lesson-pill-row">
                <span>
                  <BookOpen size={12} /> {current.topic}
                </span>
                <span>
                  <Clock3 size={12} /> {current.estimated_minutes} min
                </span>
              </div>
              <h2>{current.objective}</h2>
              <p>
                Generate one focused lesson for this step—study notes, practice question, and related reading in one
                place.
              </p>
              {lessonError && <p className="form-error">{lessonError}</p>}
              <button className="btn btn-primary btn-app" type="button" onClick={() => void loadLesson()} disabled={lessonLoading}>
                {lessonLoading ? <RefreshCw size={14} className="spin" /> : <Play size={14} />}
                {lessonLoading ? 'Generating…' : 'Generate lesson'}
              </button>
              {articles.length > 0 ? (
                <div className="lesson-reading-preview">
                  <p>
                    <Newspaper size={13} /> {articles.length} related articles ready
                  </p>
                </div>
              ) : null}
            </div>
          ) : (
            <>
              <div className="lesson-canvas-head">
                <div className="lesson-pill-row">
                  <span>
                    <BookOpen size={12} /> {current.topic}
                  </span>
                  <span>
                    <Clock3 size={12} /> {current.estimated_minutes} min
                  </span>
                  <span className={`lesson-status ${current.status}`}>
                    <StatusIcon status={current.status} />
                    {statusLabel(current.status)}
                  </span>
                </div>
                <h2>{lesson.title ?? current.objective}</h2>
              </div>

              <div className="lesson-tabs" role="tablist">
                <button type="button" className={tab === 'study' ? 'active' : ''} onClick={() => setTab('study')}>
                  Study
                </button>
                <button type="button" className={tab === 'practice' ? 'active' : ''} onClick={() => setTab('practice')}>
                  Practice
                </button>
                <button type="button" className={tab === 'reading' ? 'active' : ''} onClick={() => setTab('reading')}>
                  Reading
                  {articles.length > 0 ? <em>{articles.length}</em> : null}
                </button>
              </div>

              <div className="lesson-tab-body">
                {tab === 'study' ? (
                  <div className="lesson-prose">
                    <Markdown>{lesson.summary ?? ''}</Markdown>
                    {lesson.concepts && lesson.concepts.length > 0 ? (
                      <div className="lesson-concepts">
                        {lesson.concepts.map((item) => (
                          <span key={item}>{item}</span>
                        ))}
                      </div>
                    ) : null}
                    {lesson.worked_example ? (
                      <div className="lesson-example">
                        <h3>Worked example</h3>
                        <Markdown>{lesson.worked_example}</Markdown>
                      </div>
                    ) : null}
                    {codingProblem ? (
                      <Link to={`/app/coding?node=${current.id}`} className="lesson-coding-link">
                        <span>
                          <Code2 size={15} /> {String(codingProblem.title ?? 'Live coding ready')}
                        </span>
                        <ArrowRight size={14} />
                      </Link>
                    ) : null}
                  </div>
                ) : null}

                {tab === 'practice' ? (
                  <div className="lesson-practice">
                    {lesson.practice_prompt ? (
                      <form onSubmit={submitAnswer}>
                        <Markdown>{lesson.practice_prompt}</Markdown>
                        <textarea
                          value={answer}
                          onChange={(e) => setAnswer(e.target.value)}
                          placeholder="Write your answer…"
                          rows={7}
                          required
                          disabled={submitting}
                        />
                        {lessonError && <p className="form-error">{lessonError}</p>}
                        <div className="lesson-actions">
                          <button className="btn btn-primary btn-app" type="submit" disabled={submitting || !answer.trim()}>
                            <Send size={14} />
                            {submitting ? 'Reviewing…' : 'Submit answer'}
                          </button>
                          <button
                            className="btn btn-secondary btn-app"
                            type="button"
                            onClick={() => void loadLesson()}
                            disabled={lessonLoading}
                          >
                            <RefreshCw size={14} /> Regenerate
                          </button>
                        </div>
                      </form>
                    ) : (
                      <p className="muted">No practice prompt for this lesson.</p>
                    )}

                    {feedback ? (
                      <div className="lesson-feedback">
                        <strong>
                          {feedback.verdict} · {feedback.score}/100
                        </strong>
                        <Markdown>{feedback.feedback}</Markdown>
                        {feedback.model_answer ? (
                          <>
                            <h3>Sample answer</h3>
                            <Markdown>{feedback.model_answer}</Markdown>
                          </>
                        ) : null}
                      </div>
                    ) : null}
                  </div>
                ) : null}

                {tab === 'reading' ? (
                  <div className="lesson-reading">
                    {articles.length === 0 ? (
                      <p className="muted">No related articles yet for this topic.</p>
                    ) : (
                      <ul>
                        {articles.map((article) => (
                          <li key={article.url ?? article.title}>
                            <a href={article.url} target="_blank" rel="noreferrer">
                              <span>{article.title ?? article.url}</span>
                              <ExternalLink size={13} />
                            </a>
                            {article.snippet ? <p>{article.snippet}</p> : null}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ) : null}
              </div>
            </>
          )}
        </section>
      </div>
    </main>
  )
}
