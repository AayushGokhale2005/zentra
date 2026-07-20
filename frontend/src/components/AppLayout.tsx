import { useState } from 'react'
import { Navigate, NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Box,
  Building2,
  ChevronsUpDown,
  Code2,
  FileText,
  BookOpen,
  LogOut,
  Mic,
  Moon,
  Plus,
  Settings,
  Sun,
  Trophy,
  UserRound,
} from 'lucide-react'
import { IntakeModal } from './IntakeModal'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useWorkspace } from '../context/WorkspaceContext'

function initials(name: string) {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('')
}

export function AppLayout() {
  const { user, loading, signOut } = useAuth()
  const { company, role, workspaces, activeId, activate, refresh } = useWorkspace()
  const { isDark, toggleTheme } = useTheme()
  const navigate = useNavigate()
  const [intake, setIntake] = useState(false)
  const [pickerOpen, setPickerOpen] = useState(false)

  if (loading) return <div className="page loading-page">Loading…</div>
  if (!user) return <Navigate to="/signin" replace />

  function handleSignOut() {
    signOut()
    navigate('/signin')
  }

  async function switchWorkspace(id: string) {
    setPickerOpen(false)
    if (id === activeId) return
    await activate(id)
    navigate('/app/lessons')
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-top">
          <div className="sidebar-brand-row">
            <NavLink to="/" className="logo sidebar-logo">
              <span className="brand-icon">
                <Box size={15} strokeWidth={2} />
              </span>
              Zentra
            </NavLink>
            <button
              type="button"
              className="theme-toggle"
              onClick={toggleTheme}
              aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
              title={isDark ? 'Light mode' : 'Dark mode'}
            >
              <span className={`theme-toggle-thumb ${isDark ? 'is-dark' : ''}`}>
                {isDark ? <Moon size={13} strokeWidth={2.25} /> : <Sun size={13} strokeWidth={2.25} />}
              </span>
            </button>
          </div>

          <div className="sidebar-workspace">
            <span className="sidebar-workspace-label">
              <Building2 size={11} strokeWidth={2} /> Workspace
            </span>
            <button
              type="button"
              className="workspace-switcher"
              onClick={() => setPickerOpen((v) => !v)}
              aria-expanded={pickerOpen}
            >
              <span>
                <strong>{company ?? 'No workspace'}</strong>
                <small>{role ?? 'Paste a job to create one'}</small>
              </span>
              <ChevronsUpDown size={14} strokeWidth={2} />
            </button>

            {pickerOpen && (
              <div className="workspace-menu">
                {workspaces.length === 0 ? (
                  <p className="workspace-menu-empty">No workspaces yet</p>
                ) : (
                  workspaces.map((ws) => (
                    <button
                      key={ws.id}
                      type="button"
                      className={`workspace-menu-item ${ws.id === activeId ? 'is-active' : ''}`}
                      onClick={() => void switchWorkspace(ws.id)}
                    >
                      <strong>{ws.company}</strong>
                      <small>{ws.role}</small>
                    </button>
                  ))
                )}
                <button
                  type="button"
                  className="workspace-menu-item workspace-menu-new"
                  onClick={() => {
                    setPickerOpen(false)
                    setIntake(true)
                  }}
                >
                  <Plus size={13} strokeWidth={2.25} /> New workspace
                </button>
              </div>
            )}

            <div className="sidebar-workspace-actions">
              <button className="sidebar-add-btn" type="button" onClick={() => setIntake(true)}>
                <Plus size={13} strokeWidth={2.25} /> New workspace
              </button>
            </div>
          </div>
        </div>

        <nav className="sidebar-nav">
          <p className="sidebar-section">In this workspace</p>
          <NavLink to="/app/lessons" className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
            <BookOpen size={15} strokeWidth={1.75} /> Lessons
          </NavLink>
          <NavLink to="/app/resume" className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
            <UserRound size={15} strokeWidth={1.75} /> Resume Coach
          </NavLink>
          <NavLink to="/app/coding" className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
            <Code2 size={15} strokeWidth={1.75} /> Live coding
          </NavLink>
          <NavLink to="/app/interview" className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
            <Mic size={15} strokeWidth={1.75} /> Mock interview
          </NavLink>
          <NavLink to="/app/notes" className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
            <FileText size={15} strokeWidth={1.75} /> Notes
          </NavLink>
          <NavLink to="/app/leaderboard" className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
            <Trophy size={15} strokeWidth={1.75} /> Leaderboard
          </NavLink>

          <p className="sidebar-section">Account</p>
          <NavLink to="/app/settings" className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
            <Settings size={15} strokeWidth={1.75} /> Settings
          </NavLink>
        </nav>

        <div className="nav-bottom">
          <div className="user-row">
            <div className="avatar">{initials(user.name)}</div>
            <div>
              <b>{user.name}</b>
              <small>{user.email}</small>
            </div>
          </div>
          <button className="nav-link sign-out" type="button" onClick={handleSignOut}>
            <LogOut size={15} strokeWidth={1.75} /> Sign out
          </button>
        </div>
      </aside>
      <Outlet />
      {intake && (
        <IntakeModal
          title="Create a workspace"
          description="Paste a job description. Each job becomes its own workspace with lessons, live coding, and mock interviews."
          submitLabel="Create workspace"
          onClose={() => setIntake(false)}
          onSaved={() => {
            void refresh()
            navigate('/app/lessons')
          }}
        />
      )}
    </div>
  )
}
