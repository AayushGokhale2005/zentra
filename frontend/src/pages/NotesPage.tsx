import { useCallback, useEffect, useRef, useState } from 'react'
import { FileText, Plus, Trash2 } from 'lucide-react'
import { StudioEmpty, StudioHeader } from '../components/StudioChrome'
import { api } from '../lib/api'
import type { Note } from '../types'
import { useWorkspace } from '../context/WorkspaceContext'

export function NotesPage() {
  const { data, activeId } = useWorkspace()
  const [notes, setNotes] = useState<Note[]>([])
  const [activeNoteId, setActiveNoteId] = useState<string | null>(null)
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const saveTimer = useRef<number | null>(null)
  const bodyRef = useRef<HTMLTextAreaElement | null>(null)

  const activeNote = notes.find((n) => n.id === activeNoteId) ?? null

  const loadNotes = useCallback(async () => {
    if (!data.has_profile) {
      setNotes([])
      setActiveNoteId(null)
      setLoading(false)
      return
    }
    setLoading(true)
    setError('')
    try {
      const list = await api.listNotes()
      setNotes(list)
      setActiveNoteId((prev) => {
        if (prev && list.some((n) => n.id === prev)) return prev
        return list[0]?.id ?? null
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load notes')
    } finally {
      setLoading(false)
    }
  }, [data.has_profile, activeId])

  useEffect(() => {
    void loadNotes()
  }, [loadNotes])

  useEffect(() => {
    if (!activeNote) {
      setTitle('')
      setBody('')
      return
    }
    setTitle(activeNote.title)
    setBody(activeNote.body)
  }, [activeNote?.id])

  function queueSave(nextTitle: string, nextBody: string, noteId: string) {
    if (saveTimer.current) window.clearTimeout(saveTimer.current)
    saveTimer.current = window.setTimeout(() => {
      void (async () => {
        setSaving(true)
        try {
          const updated = await api.updateNote(noteId, { title: nextTitle, body: nextBody })
          setNotes((prev) => prev.map((n) => (n.id === updated.id ? updated : n)))
        } catch (err) {
          setError(err instanceof Error ? err.message : 'Unable to save note')
        } finally {
          setSaving(false)
        }
      })()
    }, 450)
  }

  async function createNote() {
    setError('')
    try {
      const note = await api.createNote({ title: 'Untitled', body: '' })
      setNotes((prev) => [note, ...prev])
      setActiveNoteId(note.id)
      setTitle(note.title)
      setBody('')
      window.setTimeout(() => bodyRef.current?.focus(), 40)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create note')
    }
  }

  async function removeNote(id: string) {
    setError('')
    try {
      await api.deleteNote(id)
      setNotes((prev) => {
        const next = prev.filter((n) => n.id !== id)
        if (activeNoteId === id) setActiveNoteId(next[0]?.id ?? null)
        return next
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to delete note')
    }
  }

  if (!data.has_profile) {
    return (
      <main className="main studio">
        <StudioEmpty icon={<FileText size={22} strokeWidth={1.5} />} title="Notes live in a workspace">
          <p>Create a workspace from a job description first, then capture prep notes here.</p>
        </StudioEmpty>
      </main>
    )
  }

  return (
    <main className="main studio">
      <StudioHeader
        kicker="Notes"
        title={data.company ?? 'Workspace notes'}
        meta={[
          data.role,
          `${notes.length} page${notes.length === 1 ? '' : 's'}`,
          saving ? 'Saving…' : null,
        ]
          .filter(Boolean)
          .join(' · ')}
        actions={
          <button type="button" className="btn btn-secondary btn-app" onClick={() => void createNote()}>
            <Plus size={14} strokeWidth={2} /> New page
          </button>
        }
      />

      <div className="studio-shell notes-shell">
        <aside className="notes-rail studio-rail">
          <div className="notes-rail-head">
            <p className="studio-rail-label">Pages</p>
            <button type="button" className="notes-icon-btn" onClick={() => void createNote()} aria-label="New note">
              <Plus size={16} strokeWidth={2} />
            </button>
          </div>
          {loading ? <p className="notes-rail-muted">Loading…</p> : null}
          {!loading && notes.length === 0 ? (
            <button type="button" className="notes-rail-empty" onClick={() => void createNote()}>
              <Plus size={14} strokeWidth={2} /> New page
            </button>
          ) : null}
          <ul className="notes-list">
            {notes.map((note) => (
              <li key={note.id}>
                <button
                  type="button"
                  className={`notes-list-item ${note.id === activeNoteId ? 'is-active' : ''}`}
                  onClick={() => setActiveNoteId(note.id)}
                >
                  <FileText size={14} strokeWidth={1.75} />
                  <span>{note.title.trim() || 'Untitled'}</span>
                </button>
              </li>
            ))}
          </ul>
        </aside>

        <section className="notes-editor">
          {error ? <p className="form-error">{error}</p> : null}
          {!activeNote ? (
            <div className="studio-empty notes-blank">
              <h1>No pages yet</h1>
              <p>Click + to start a page for this workspace.</p>
              <button type="button" className="btn btn-primary btn-app" onClick={() => void createNote()}>
                <Plus size={14} strokeWidth={2} /> New page
              </button>
            </div>
          ) : (
            <>
              <div className="notes-editor-meta">
                <span>{saving ? 'Saving…' : 'Saved'}</span>
                <button
                  type="button"
                  className="notes-icon-btn danger"
                  onClick={() => void removeNote(activeNote.id)}
                  aria-label="Delete note"
                >
                  <Trash2 size={15} strokeWidth={1.75} />
                </button>
              </div>
              <input
                className="notes-title"
                value={title}
                placeholder="Untitled"
                onChange={(e) => {
                  const next = e.target.value
                  setTitle(next)
                  queueSave(next, body, activeNote.id)
                }}
              />
              <textarea
                ref={bodyRef}
                className="notes-body"
                value={body}
                placeholder="Type something… Use this space for interview stories, system design outlines, or reminders."
                onChange={(e) => {
                  const next = e.target.value
                  setBody(next)
                  queueSave(title, next, activeNote.id)
                }}
              />
            </>
          )}
        </section>
      </div>
    </main>
  )
}
