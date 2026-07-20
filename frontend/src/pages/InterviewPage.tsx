import { useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Mic, Play, Send, Settings, UserRound } from 'lucide-react'
import { StudioHeader } from '../components/StudioChrome'
import { VoiceOrb, useAudioLevel } from '../components/VoiceOrb'
import { api } from '../lib/api'
import { useWorkspace } from '../context/WorkspaceContext'

interface InterviewQuestion {
  id: string
  type: string
  question: string
  evaluation_notes: string
}

interface InterviewScript {
  opening: string
  closing: string
  questions: InterviewQuestion[]
  role?: string
  company?: string
}

interface ChatLine {
  role: 'interviewer' | 'candidate'
  text: string
}

export function InterviewPage() {
  const { data } = useWorkspace()
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [script, setScript] = useState<InterviewScript | null>(null)
  const [lines, setLines] = useState<ChatLine[]>([])
  const [answer, setAnswer] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const [listening, setListening] = useState(false)
  const [done, setDone] = useState(false)
  const [feedback, setFeedback] = useState('')
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const { attach, stopMeter, level } = useAudioLevel()

  async function playBase64(audioBase64: string | null | undefined, mime = 'audio/mpeg') {
    if (!audioBase64) return
    setSpeaking(true)
    setListening(false)
    const src = `data:${mime};base64,${audioBase64}`
    if (audioRef.current) {
      audioRef.current.pause()
    }
    const audio = new Audio(src)
    audioRef.current = audio
    await attach(audio)
    await new Promise<void>((resolve, reject) => {
      audio.onended = () => resolve()
      audio.onerror = () => reject(new Error('Audio playback failed'))
      void audio.play().catch(reject)
    })
    stopMeter()
    setSpeaking(false)
  }

  async function start() {
    setLoading(true)
    setError('')
    setDone(false)
    setFeedback('')
    setAnswer('')
    try {
      const result = await api.startInterview()
      const nextScript = result.script as unknown as InterviewScript
      setSessionId(result.session_id)
      setScript(nextScript)
      setLines([{ role: 'interviewer', text: nextScript.opening }])

      await playBase64(result.opening_audio_base64, result.mime_type)

      const first = nextScript.questions[0]
      if (first) {
        setLines((prev) => [...prev, { role: 'interviewer', text: first.question }])
        const spoken = await api.speakInterview(first.question)
        await playBase64(spoken.audio_base64, spoken.mime_type)
      }
      setListening(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start mock interview')
      setSpeaking(false)
      setListening(false)
    } finally {
      setLoading(false)
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (!sessionId || !answer.trim() || speaking || !listening || done) return
    const text = answer.trim()
    setAnswer('')
    setListening(false)
    setLines((prev) => [...prev, { role: 'candidate', text }])
    setLoading(true)
    setError('')
    try {
      const result = await api.replyInterview(sessionId, text)
      setFeedback(result.feedback)
      setLines((prev) => [...prev, { role: 'interviewer', text: result.spoken_reply }])
      await playBase64(result.audio_base64, result.mime_type)

      if (result.next_question && !result.done) {
        setLines((prev) => [...prev, { role: 'interviewer', text: String(result.next_question?.question ?? '') }])
        if (result.next_question_audio_base64) {
          await playBase64(result.next_question_audio_base64, result.mime_type)
        } else if (result.next_question.question) {
          try {
            const spoken = await api.speakInterview(String(result.next_question.question))
            await playBase64(spoken.audio_base64, spoken.mime_type)
          } catch {
            /* text-only fallback */
          }
        }
        setListening(true)
      } else if (result.done) {
        setDone(true)
        setListening(false)
      } else {
        setListening(true)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to continue interview')
      setListening(true)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="main studio interview-main">
      <StudioHeader
        kicker={
          <>
            <Mic size={12} strokeWidth={2} /> Practice
          </>
        }
        title="Mock interview"
        meta={
          data.has_profile
            ? `${data.company} · ${data.role} · The interviewer speaks, then waits for your typed answer.`
            : 'The interviewer speaks, then waits for your typed answer.'
        }
        actions={
          <Link to="/app/settings" className="btn btn-secondary btn-app">
            <Settings size={14} strokeWidth={2} /> Settings
          </Link>
        }
      />

      {error && <p className="form-error">{error}</p>}

      {!script ? (
        <section className="studio-shell studio-center interview-start">
          <VoiceOrb level={0} speaking={false} listening={false} />
          <p className="muted">
            Requires an LLM key for fluent dialogue and an ElevenLabs key for voice. Configure both in Settings.
          </p>
          <button className="btn btn-primary btn-app" type="button" onClick={() => void start()} disabled={loading}>
            <Play size={14} strokeWidth={2} /> {loading ? 'Preparing…' : 'Start mock interview'}
          </button>
        </section>
      ) : (
        <div className="studio-shell interview-shell">
          <section className="studio-pane studio-pane-soft interview-stage-visual">
            <VoiceOrb level={level} speaking={speaking} listening={listening && !done} />
            <p className="muted center">
              {script.company} · {script.role}
            </p>
            {feedback && <p className="interview-feedback">{feedback}</p>}
          </section>

          <section className="studio-pane interview-chat">
            <div className="chat-log">
              {lines.map((line, index) => (
                <div key={`${line.role}-${index}`} className={`chat-bubble ${line.role}`}>
                  <span className="chat-role">
                    {line.role === 'interviewer' ? (
                      <>
                        <Mic size={11} strokeWidth={2} /> Interviewer
                      </>
                    ) : (
                      <>
                        <UserRound size={11} strokeWidth={2} /> You
                      </>
                    )}
                  </span>
                  <p>{line.text}</p>
                </div>
              ))}
            </div>

            {done ? (
              <div className="settings-actions">
                <p className="muted">Interview complete.</p>
                <button className="btn btn-primary btn-app" type="button" onClick={() => void start()} disabled={loading}>
                  <Play size={14} strokeWidth={2} /> Start another
                </button>
              </div>
            ) : (
              <form className="interview-reply" onSubmit={onSubmit}>
                <textarea
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  placeholder={
                    speaking
                      ? 'Wait for the interviewer to finish…'
                      : listening
                        ? 'Type your answer…'
                        : 'Preparing next turn…'
                  }
                  disabled={!listening || speaking || loading}
                  rows={4}
                />
                <button
                  className="btn btn-primary btn-app"
                  type="submit"
                  disabled={!listening || speaking || loading || !answer.trim()}
                >
                  <Send size={14} strokeWidth={2} /> {loading ? 'Sending…' : 'Send answer'}
                </button>
              </form>
            )}
          </section>
        </div>
      )}
    </main>
  )
}
