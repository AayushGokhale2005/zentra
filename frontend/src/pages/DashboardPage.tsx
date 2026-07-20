import { ArrowRight, CalendarDays, Clock3, Flame, LockKeyhole, Play, Target } from 'lucide-react'
import type { DashboardData } from '../types'

function formatDate(value: string | null) {
  if (!value) return '—'
  return new Date(value + 'T00:00:00').toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

function greeting() {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
}

function todayLabel() {
  return new Date().toLocaleDateString(undefined, {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
  }).toUpperCase()
}

export function Dashboard({
  data,
  name,
  onChangeTarget,
}: {
  data: DashboardData
  name: string
  onChangeTarget: () => void
}) {
  const days = data.interview_date
    ? Math.max(0, Math.ceil((new Date(data.interview_date + 'T00:00:00').getTime() - Date.now()) / 86400000))
    : null

  if (!data.has_profile) {
    return (
      <main className="main" id="overview">
        <header className="main-header">
          <div>
            <div className="eyebrow">{todayLabel()}</div>
            <h1>
              {greeting()}, {name.split(' ')[0]}
            </h1>
            <p>Set an interview target to generate your learning path.</p>
          </div>
        </header>
        <section className="empty-state">
          <h2>No interview target yet</h2>
          <p>Add a company, role, date, and job description. We will build a plan from the skills in the posting.</p>
          <button className="btn btn-primary" type="button" onClick={onChangeTarget}>
            Set interview target
          </button>
        </section>
      </main>
    )
  }

  const current = data.current_node

  return (
    <main className="main" id="overview">
      <header className="main-header">
        <div>
          <div className="eyebrow">{todayLabel()}</div>
          <h1>
            {greeting()}, {name.split(' ')[0]}
          </h1>
          <p>Your plan updates from completed lessons and the job you target.</p>
        </div>
        <button className="btn btn-secondary" type="button" onClick={onChangeTarget}>
          <Target size={16} /> Change target
        </button>
      </header>

      <section className="hero-grid">
        <article className="panel countdown">
          <div className="hero-top">
            <span>
              <small>Your next interview</small>
              <b>
                {data.company} · {data.role}
              </b>
            </span>
            <span className="date">
              <CalendarDays size={15} /> {formatDate(data.interview_date)}
            </span>
          </div>
          <div className="count-body">
            <div>
              <strong>{days ?? '—'}</strong>
              <span>days left</span>
            </div>
            <div className="count-copy">
              <b>Stay on the active node in your path.</b>
              <p>Complete lessons to raise readiness and unlock the next topic.</p>
            </div>
          </div>
        </article>

        <article className="panel readiness">
          <div className="readiness-top">
            <span>Interview readiness</span>
            <b>{data.readiness_score}%</b>
          </div>
          <div className="gauge">
            <span style={{ width: `${Math.min(100, Math.max(0, data.readiness_score))}%` }} />
          </div>
          <p>
            Based on your current plan. Finish active topics to improve this score.
          </p>
        </article>
      </section>

      <section className="stats">
        <article className="stat">
          <div className="stat-icon">
            <Flame size={18} />
          </div>
          <div>
            <b>{data.total_xp.toLocaleString()}</b>
            <span>Total XP</span>
          </div>
        </article>
        <article className="stat">
          <div className="stat-icon">
            <Clock3 size={18} />
          </div>
          <div>
            <b>{data.focus_minutes}m</b>
            <span>Focus time</span>
          </div>
        </article>
        <article className="stat">
          <div className="stat-icon">
            <Target size={18} />
          </div>
          <div>
            <b>{data.nodes.filter((n) => n.status === 'mastered').length}</b>
            <span>Topics mastered</span>
          </div>
        </article>
      </section>

      <section className="section-head">
        <div>
          <span className="eyebrow">Today</span>
          <h2>Continue your path</h2>
        </div>
      </section>

      <section className="today-grid">
        {current ? (
          <article className="panel next-lesson">
            <div className="lesson-content">
              <div className="lesson-meta">
                <span>
                  {current.topic} · Node {current.position + 1}
                </span>
                <span>{current.estimated_minutes} min</span>
              </div>
              <h3>{current.objective}</h3>
              <p>This is your active learning node. Start a session from the API-backed plan.</p>
              <button className="btn btn-primary" type="button" disabled title="Lesson player coming next">
                <Play size={15} fill="currentColor" /> Resume lesson
              </button>
            </div>
          </article>
        ) : (
          <article className="panel next-lesson">
            <div className="lesson-content">
              <h3>No active lesson</h3>
              <p>All current nodes are complete, or a new plan is needed.</p>
              <button className="btn btn-secondary" type="button" onClick={onChangeTarget}>
                Update target <ArrowRight size={16} />
              </button>
            </div>
          </article>
        )}
      </section>

      <section className="lower-grid">
        <article className="panel">
          <div className="panel-head">
            <div>
              <span className="eyebrow">Roadmap</span>
              <h2>Interview path</h2>
            </div>
          </div>
          {data.nodes.length === 0 ? (
            <p className="muted">No plan nodes yet.</p>
          ) : (
            <div className="topic-row">
              {data.nodes.map((node) => (
                <div className={`topic ${node.status}`} key={node.id}>
                  <div className="topic-symbol">
                    {node.status === 'locked' ? <LockKeyhole size={14} /> : node.position + 1}
                  </div>
                  <b>{node.topic}</b>
                  <small>{node.status}</small>
                </div>
              ))}
            </div>
          )}
        </article>

        <aside className="panel">
          <div className="panel-head">
            <div>
              <span className="eyebrow">Focus next</span>
              <h2>Open topics</h2>
            </div>
          </div>
          {data.weak_topics.length === 0 ? (
            <p className="muted">No open topics remaining.</p>
          ) : (
            data.weak_topics.map((topic) => (
              <div className="weak-row" key={topic}>
                <span>{topic}</span>
              </div>
            ))
          )}
        </aside>
      </section>
    </main>
  )
}
