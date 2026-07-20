import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export function LandingPage() {
  const { user } = useAuth()

  return (
    <div className="page landing">
      <header className="topbar">
        <Link to="/" className="logo">
          Zentra
        </Link>
        <nav className="topbar-nav">
          {user ? (
            <Link to="/app" className="btn btn-primary">
              Open workspace
            </Link>
          ) : (
            <>
              <Link to="/signin" className="btn btn-ghost">
                Sign in
              </Link>
              <Link to="/signup" className="btn btn-primary">
                Get started
              </Link>
            </>
          )}
        </nav>
      </header>

      <section className="hero">
        <div className="hero-copy">
          <p className="brand-mark">Zentra</p>
          <h1>Interview prep built around the job you want.</h1>
          <p className="lede">
            Paste a job description. Get a focused plan. Study what actually matters before the interview.
          </p>
          <div className="hero-actions">
            <Link to={user ? '/app' : '/signup'} className="btn btn-primary btn-lg">
              Start preparing <ArrowRight size={18} />
            </Link>
            {!user && (
              <Link to="/signin" className="btn btn-ghost btn-lg">
                Sign in
              </Link>
            )}
          </div>
        </div>
        <div className="hero-visual" aria-hidden="true">
          <div className="hero-panel">
            <div className="hero-panel-bar">
              <span />
              <span />
              <span />
            </div>
            <div className="hero-panel-body">
              <div className="hero-line wide" />
              <div className="hero-line mid" />
              <div className="hero-line short" />
              <div className="hero-blocks">
                <div />
                <div />
                <div />
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="feature-strip">
        <div>
          <h2>Role-matched paths</h2>
          <p>Plans adapt to the skills in your target job description.</p>
        </div>
        <div>
          <h2>Clear daily focus</h2>
          <p>One next lesson at a time—no sprawling curriculum noise.</p>
        </div>
        <div>
          <h2>Progress you can trust</h2>
          <p>Readiness and XP reflect real study sessions, not guesswork.</p>
        </div>
      </section>

      <footer className="site-footer">
        <span className="logo">Zentra</span>
        <span>Interview preparation for serious candidates.</span>
      </footer>
    </div>
  )
}
