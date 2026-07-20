import { Link } from 'react-router-dom'
import { ArrowDownRight, ArrowRight, Box, Check, Moon, Sparkles, Sun } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'

export function LandingPage() {
  const { user } = useAuth()
  const { isDark, toggleTheme } = useTheme()
  const destination = user ? '/app' : '/signup'

  return (
    <div className="page landing landing-editorial">
      <header className="landing-nav">
        <Link to="/" className="landing-wordmark"><span>Z</span> Zentra</Link>
        <div className="landing-nav-actions">
          <button type="button" className="landing-theme-toggle" onClick={toggleTheme} aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}>{isDark ? <Moon size={16} /> : <Sun size={16} />}</button>
          {user ? <Link to="/app" className="landing-nav-link">Open workspace <ArrowRight size={15} /></Link> : <><Link to="/signin" className="landing-nav-link landing-signin">Sign in</Link><Link to="/signup" className="landing-nav-link">Get started <ArrowRight size={15} /></Link></>}
        </div>
      </header>

      <main>
        <section className="editorial-hero">
          <div className="editorial-hero-image" role="img" aria-label="A professional preparing for an interview at a desk" />
          <div className="editorial-hero-shade" />
          <div className="editorial-hero-copy">
            <p className="hero-brand">Zentra<span>.</span></p>
            <h1>Make the room<br />feel familiar.</h1>
            <p>Interview preparation for the role you actually want.</p>
            <Link to={destination} className="hero-cta">Build your prep plan <ArrowRight size={18} /></Link>
          </div>
          <div className="hero-scroll-cue"><span>Scroll to prepare</span><ArrowDownRight size={17} /></div>
          <p className="hero-side-note">A better way to arrive ready.</p>
        </section>

        <section className="landing-statement">
          <p className="landing-index">01 / The focus</p>
          <div><h2>Every role asks for something different.<br />Your preparation should too.</h2><p>Paste a job description. Zentra turns it into the work worth doing before your interview.</p></div>
        </section>

        <section className="landing-plan-preview">
          <div className="plan-preview-copy"><p className="landing-index">02 / The path</p><h2>A plan with<br />a point of view.</h2><p>One role. One clear path. Lessons, live practice, and feedback that keep your attention where it matters.</p><Link to={destination} className="text-link">Explore the workspace <ArrowRight size={16} /></Link></div>
          <div className="plan-surface" aria-label="Zentra lesson path preview">
            <div className="plan-surface-top"><span><Box size={14} /> Zentra</span><small>Product Designer · Northstar</small></div>
            <div className="plan-surface-title"><p>YOUR PREP PATH</p><strong>Four focused sessions<br />before Friday.</strong></div>
            <ol className="plan-list">
              <li className="complete"><span><Check size={13} /></span><div><b>Product thinking</b><small>Complete · 25 min</small></div></li>
              <li className="active"><span>02</span><div><b>Designing with data</b><small>Now · 35 min</small></div><em>Current</em></li>
              <li><span>03</span><div><b>Case study storytelling</b><small>Next · 30 min</small></div></li>
              <li><span>04</span><div><b>Interview rehearsal</b><small>Friday · 45 min</small></div></li>
            </ol>
          </div>
        </section>

        <section className="landing-principles">
          <p className="landing-index">03 / The difference</p>
          <div className="principles-list"><article><span>01</span><h3>Relevant, not relentless.</h3><p>No generic curriculum. Just the knowledge and practice your role calls for.</p></article><article><span>02</span><h3>Practice with purpose.</h3><p>Sharpen your story, your thinking, and your technical instincts in context.</p></article><article><span>03</span><h3>Progress you can feel.</h3><p>See what is covered, what is next, and where a little more work will change the outcome.</p></article></div>
        </section>

        <section className="landing-final"><p><Sparkles size={14} /> Your next role starts here</p><h2>You already have the ambition.<br />Bring the preparation.</h2><Link to={destination} className="final-cta">Start with your role <ArrowRight size={20} /></Link></section>
      </main>
      <footer className="landing-footer"><Link to="/" className="landing-wordmark"><span>Z</span> Zentra</Link><div><Link to="/privacy">Privacy & data</Link><span>© {new Date().getFullYear()} Zentra</span></div></footer>
    </div>
  )
}
