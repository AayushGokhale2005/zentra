import { useEffect, useState } from 'react'
import { Crown, Medal, Trophy } from 'lucide-react'
import { StudioHeader } from '../components/StudioChrome'
import { api } from '../lib/api'
import type { LeaderboardData } from '../types'

function initials(name: string) { return name.split(' ').filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toUpperCase() }

export function LeaderboardPage() {
  const [data, setData] = useState<LeaderboardData | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { api.leaderboard().then(setData).catch((err: unknown) => setError(err instanceof Error ? err.message : 'Unable to load leaderboard')) }, [])
  const leader = data?.entries[0]
  return <main className="main studio leaderboard-page"><StudioHeader kicker="Community" title="Leaderboard" meta="A little momentum goes a long way." />
    <div className="leaderboard-shell">
      <section className="leaderboard-hero"><div><span className="leaderboard-kicker"><Trophy size={14} /> This week’s momentum</span><h2>{leader ? `${leader.name} is setting the pace.` : 'Start the first streak.'}</h2><p>Earn XP by completing focused lessons. Your progress is measured against everyone preparing with Zentra.</p></div><div className="leaderboard-trophy"><Crown size={35} /></div></section>
      {error ? <p className="form-error">{error}</p> : !data ? <p className="muted">Loading the leaderboard…</p> : <section className="leaderboard-list"><div className="leaderboard-list-head"><span>Rank</span><span>Learner</span><span>Lessons</span><span>XP</span></div>{data.entries.map((entry) => <div className={`leaderboard-row ${entry.is_current_user ? 'is-you' : ''}`} key={`${entry.rank}-${entry.name}`}><span className={`leaderboard-rank rank-${entry.rank}`}>{entry.rank <= 3 ? <Medal size={18} /> : entry.rank}</span><span className="leaderboard-person"><i>{initials(entry.name)}</i><b>{entry.name}{entry.is_current_user && <em>You</em>}</b></span><span>{entry.lessons_completed}</span><strong>{entry.total_xp.toLocaleString()} XP</strong></div>)}</section>}
    </div>
  </main>
}
