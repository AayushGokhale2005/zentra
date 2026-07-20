import { useCallback, useEffect, useRef, useState } from 'react'

/** Visual orb whose glow/scale tracks Web Audio analyser levels from ElevenLabs playback. */
export function VoiceOrb({ level, speaking, listening }: { level: number; speaking: boolean; listening: boolean }) {
  const scale = 1 + level * 0.18

  return (
    <div className={`voice-orb-wrap ${speaking ? 'is-speaking' : ''} ${listening ? 'is-listening' : ''}`}>
      <div className="voice-orb" style={{ transform: `scale(${scale})` }} aria-hidden="true">
        <span className="voice-orb-glow" />
        <span className="voice-orb-ring r1" />
        <span className="voice-orb-ring r2" />
        <span className="voice-orb-ring r3" />
        <span className="voice-orb-core" />
      </div>
      <p className="voice-orb-label">
        {speaking ? 'Interviewer speaking…' : listening ? 'Your turn — type a response' : 'Ready'}
      </p>
    </div>
  )
}

export function useAudioLevel() {
  const [level, setLevel] = useState(0)
  const frameRef = useRef<number | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const contextRef = useRef<AudioContext | null>(null)
  const sourceRef = useRef<MediaElementAudioSourceNode | null>(null)
  const attachedEl = useRef<HTMLAudioElement | null>(null)

  const stopMeter = useCallback(() => {
    if (frameRef.current != null) {
      cancelAnimationFrame(frameRef.current)
      frameRef.current = null
    }
    setLevel(0)
  }, [])

  const attach = useCallback(
    async (audio: HTMLAudioElement) => {
      stopMeter()
      const AudioCtx =
        window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      if (!contextRef.current) {
        contextRef.current = new AudioCtx()
      }
      const ctx = contextRef.current
      if (ctx.state === 'suspended') {
        await ctx.resume()
      }

      if (attachedEl.current !== audio) {
        if (sourceRef.current && attachedEl.current && attachedEl.current !== audio) {
          await ctx.close()
          contextRef.current = new AudioCtx()
          sourceRef.current = null
          analyserRef.current = null
        }
        const activeCtx = contextRef.current
        if (activeCtx.state === 'suspended') await activeCtx.resume()
        sourceRef.current = activeCtx.createMediaElementSource(audio)
        const analyser = activeCtx.createAnalyser()
        analyser.fftSize = 256
        analyserRef.current = analyser
        sourceRef.current.connect(analyser)
        analyser.connect(activeCtx.destination)
        attachedEl.current = audio
      }

      const analyser = analyserRef.current
      if (!analyser) return
      const data = new Uint8Array(analyser.frequencyBinCount)

      const tick = () => {
        analyser.getByteFrequencyData(data)
        let sum = 0
        for (let i = 0; i < data.length; i += 1) sum += data[i]
        const avg = sum / (data.length * 255)
        setLevel(Math.min(1, avg * 2.2))
        frameRef.current = requestAnimationFrame(tick)
      }
      tick()
    },
    [stopMeter],
  )

  useEffect(() => () => stopMeter(), [stopMeter])

  return { attach, stopMeter, level }
}
