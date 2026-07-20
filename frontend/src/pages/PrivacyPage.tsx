import { Link } from 'react-router-dom'

export function PrivacyPage() {
  return (
    <div className="page legal-page">
      <header className="topbar">
        <Link to="/" className="logo">
          Zentra
        </Link>
        <Link to="/" className="btn btn-ghost">
          Back
        </Link>
      </header>

      <article className="legal-content">
        <h1>Privacy & data collection</h1>
        <p className="lede">
          Zentra is designed around bring-your-own-key (BYOK) AI. Your provider credentials stay under your control.
        </p>

        <h2>What we store locally</h2>
        <ul>
          <li>Account email, name, and password hash</li>
          <li>Job targets, generated plans, lessons, coding sessions, and mock interview scripts</li>
          <li>Encrypted LLM and ElevenLabs API keys you save in Settings</li>
        </ul>

        <h2>Bring your own key</h2>
        <p>
          LLM calls use the OpenAI-compatible endpoint you configure (default{' '}
          <a href="https://docs.ollama.com/cloud" target="_blank" rel="noreferrer">
            Ollama Cloud
          </a>
          : <code>https://ollama.com/v1</code>). Keys are encrypted at rest in the local SQLite database and are never
          shown in full again after saving.
        </p>

        <h2>What we send to third parties</h2>
        <ul>
          <li>
            <strong>Your LLM provider</strong> — job descriptions, lesson prompts, coding problems, and interview
            scripts when you use agent features
          </li>
          <li>
            <strong>ElevenLabs</strong> — spoken interview lines only, when you start voice playback in mock interviews
          </li>
        </ul>

        <h2>What we do not do</h2>
        <ul>
          <li>We do not sell your data</li>
          <li>We do not use a shared platform LLM key for your private prep content</li>
          <li>We do not train models on your submissions</li>
        </ul>

        <h2>Local testing database</h2>
        <p>
          In development, data lives in <code>backend/zentra.db</code>. Delete that file to wipe local accounts and
          saved keys.
        </p>

        <p className="legal-note">
          Questions about privacy: treat this local build as a development environment. Harden encryption, secrets
          management, and retention before any production deployment.
        </p>
      </article>
    </div>
  )
}
