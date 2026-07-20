import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { KeyRound, Mic, Save, Shield, Sparkles, Trash2 } from 'lucide-react'
import { StudioHeader } from '../components/StudioChrome'
import { api } from '../lib/api'
import type { LlmProvider, UserSettings } from '../types'

const FALLBACK_PROVIDERS: LlmProvider[] = [
  {
    id: 'openai',
    name: 'OpenAI',
    base_url: 'https://api.openai.com/v1',
    models: ['gpt-4o-mini', 'gpt-4o', 'gpt-4.1', 'gpt-4.1-mini', 'o4-mini'],
    docs_url: 'https://platform.openai.com/api-keys',
  },
  {
    id: 'ollama',
    name: 'Ollama Cloud',
    base_url: 'https://ollama.com/v1',
    models: ['gpt-oss:120b', 'qwen3.5:397b', 'glm-5.2', 'minimax-m3'],
    docs_url: 'https://docs.ollama.com/cloud',
  },
  {
    id: 'openrouter',
    name: 'OpenRouter',
    base_url: 'https://openrouter.ai/api/v1',
    models: ['openai/gpt-4o-mini', 'anthropic/claude-sonnet-4', 'google/gemini-2.5-flash'],
    docs_url: 'https://openrouter.ai/keys',
  },
  {
    id: 'custom',
    name: 'Custom OpenAI-compatible',
    base_url: '',
    models: [],
  },
]

function matchProvider(baseUrl: string, providers: LlmProvider[]) {
  const normalized = baseUrl.trim().replace(/\/$/, '').toLowerCase()
  return (
    providers.find((p) => p.id !== 'custom' && p.base_url.replace(/\/$/, '').toLowerCase() === normalized)?.id ??
    'custom'
  )
}

export function SettingsPage() {
  const [settings, setSettings] = useState<UserSettings | null>(null)
  const [providerId, setProviderId] = useState('openai')
  const [llmBaseUrl, setLlmBaseUrl] = useState('https://api.openai.com/v1')
  const [llmModel, setLlmModel] = useState('gpt-4o-mini')
  const [llmApiKey, setLlmApiKey] = useState('')
  const [elevenKey, setElevenKey] = useState('')
  const [voiceId, setVoiceId] = useState('JBFqnCBsd6RMkjVDRZzb')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const providers = settings?.providers?.length ? settings.providers : FALLBACK_PROVIDERS
  const activeProvider = useMemo(
    () => providers.find((p) => p.id === providerId) ?? providers[providers.length - 1],
    [providers, providerId],
  )
  const modelSuggestions = activeProvider?.models?.length
    ? activeProvider.models
    : ['gpt-4o-mini', 'gpt-4o', 'gpt-4.1']

  useEffect(() => {
    api
      .getSettings()
      .then((data) => {
        setSettings(data)
        setLlmBaseUrl(data.llm_base_url)
        setLlmModel(data.llm_model)
        setVoiceId(data.elevenlabs_voice_id)
        const list = data.providers?.length ? data.providers : FALLBACK_PROVIDERS
        setProviderId(data.provider_id || matchProvider(data.llm_base_url, list))
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load settings'))
  }, [])

  function onProviderChange(nextId: string) {
    setProviderId(nextId)
    const provider = providers.find((p) => p.id === nextId)
    if (!provider || provider.id === 'custom') return
    setLlmBaseUrl(provider.base_url)
    if (provider.models[0]) setLlmModel(provider.models[0])
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setError('')
    setMessage('')
    try {
      const updated = await api.updateSettings({
        llm_base_url: llmBaseUrl,
        llm_model: llmModel,
        llm_api_key: llmApiKey || undefined,
        elevenlabs_api_key: elevenKey || undefined,
        elevenlabs_voice_id: voiceId,
      })
      setSettings(updated)
      setLlmApiKey('')
      setElevenKey('')
      setProviderId(updated.provider_id || matchProvider(updated.llm_base_url, updated.providers ?? providers))
      setMessage('Settings saved.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save settings')
    } finally {
      setSaving(false)
    }
  }

  async function clearLlmKey() {
    const updated = await api.updateSettings({ clear_llm_api_key: true })
    setSettings(updated)
    setMessage('LLM API key cleared.')
  }

  async function clearElevenKey() {
    const updated = await api.updateSettings({ clear_elevenlabs_api_key: true })
    setSettings(updated)
    setMessage('ElevenLabs API key cleared.')
  }

  return (
    <main className="main studio">
      <StudioHeader
        kicker={
          <>
            <KeyRound size={12} strokeWidth={2} /> Settings
          </>
        }
        title="Providers & keys"
        meta="OpenAI is the default. Switch providers anytime. Keys stay encrypted on the server."
      />

      <form className="studio-shell settings-shell" onSubmit={onSubmit}>
        {error && <p className="form-error">{error}</p>}
        {message && <p className="form-success">{message}</p>}

        <section className="studio-pane settings-section">
          <h2 className="settings-heading">
            <Sparkles size={15} strokeWidth={1.75} /> LLM provider
          </h2>
          <p className="muted">
            Default is{' '}
            <a href="https://platform.openai.com/api-keys" target="_blank" rel="noreferrer">
              OpenAI
            </a>
            . Any OpenAI-compatible <code>/v1/chat/completions</code> endpoint also works.
          </p>

          <label>
            Provider
            <select value={providerId} onChange={(e) => onProviderChange(e.target.value)}>
              {providers.map((provider) => (
                <option key={provider.id} value={provider.id}>
                  {provider.name}
                </option>
              ))}
            </select>
          </label>

          <label>
            Base URL
            <input
              value={llmBaseUrl}
              onChange={(e) => {
                setLlmBaseUrl(e.target.value)
                setProviderId(matchProvider(e.target.value, providers))
              }}
              required
              disabled={providerId !== 'custom' && Boolean(activeProvider?.base_url)}
            />
          </label>
          <label>
            Model
            <input value={llmModel} onChange={(e) => setLlmModel(e.target.value)} list="model-suggestions" required />
            <datalist id="model-suggestions">
              {modelSuggestions.map((model) => (
                <option value={model} key={model} />
              ))}
            </datalist>
          </label>
          <label>
            API key {settings?.llm_api_key_set ? `(saved: ${settings.llm_api_key_masked})` : '(not set)'}
            <input
              type="password"
              value={llmApiKey}
              onChange={(e) => setLlmApiKey(e.target.value)}
              placeholder={
                settings?.llm_api_key_set
                  ? 'Leave blank to keep current key'
                  : providerId === 'openai'
                    ? 'Paste OpenAI API key'
                    : 'Paste API key'
              }
              autoComplete="off"
            />
          </label>
          {activeProvider?.docs_url ? (
            <p className="muted">
              Get a key:{' '}
              <a href={activeProvider.docs_url} target="_blank" rel="noreferrer">
                {activeProvider.name} docs
              </a>
            </p>
          ) : null}
          {settings?.llm_api_key_set && (
            <button className="btn btn-secondary btn-app" type="button" onClick={() => void clearLlmKey()}>
              <Trash2 size={14} strokeWidth={2} /> Clear LLM key
            </button>
          )}
        </section>

        <section className="studio-pane studio-pane-soft settings-section">
          <h2 className="settings-heading">
            <Mic size={15} strokeWidth={1.75} /> ElevenLabs
          </h2>
          <p className="muted">Used only to speak interviewer lines during mock interviews.</p>
          <label>
            API key {settings?.elevenlabs_api_key_set ? `(saved: ${settings.elevenlabs_api_key_masked})` : '(not set)'}
            <input
              type="password"
              value={elevenKey}
              onChange={(e) => setElevenKey(e.target.value)}
              placeholder={settings?.elevenlabs_api_key_set ? 'Leave blank to keep current key' : 'Paste ElevenLabs key'}
              autoComplete="off"
            />
          </label>
          <label>
            Voice ID
            <input value={voiceId} onChange={(e) => setVoiceId(e.target.value)} required />
          </label>
          {settings?.elevenlabs_api_key_set && (
            <button className="btn btn-secondary btn-app" type="button" onClick={() => void clearElevenKey()}>
              <Trash2 size={14} strokeWidth={2} /> Clear ElevenLabs key
            </button>
          )}
        </section>

        <div className="studio-pane settings-actions-bar">
          <button className="btn btn-primary btn-app" type="submit" disabled={saving}>
            <Save size={14} strokeWidth={2} /> {saving ? 'Saving…' : 'Save settings'}
          </button>
          <Link to="/privacy" className="btn btn-ghost btn-app">
            <Shield size={14} strokeWidth={2} /> Privacy & data
          </Link>
        </div>
      </form>
    </main>
  )
}
