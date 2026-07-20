import { LayoutDashboard, LogOut, Settings } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

function initials(name: string) {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('')
}

export function Sidebar({
  company,
  role,
}: {
  company: string | null
  role: string | null
}) {
  const { user, signOut } = useAuth()

  return (
    <aside className="sidebar">
      <Link to="/" className="logo sidebar-logo">
        Zentra
      </Link>

      <div className="workspace-label">Workspace</div>
      <div className="target-chip">
        <b>{company ?? 'No target yet'}</b>
        <small>{role ?? 'Set an interview target to begin'}</small>
      </div>

      <nav>
        <a className="nav-link active" href="#overview">
          <LayoutDashboard size={18} /> Overview
        </a>
        <a className="nav-link" href="#settings">
          <Settings size={18} /> Settings
        </a>
      </nav>

      <div className="nav-bottom">
        <div className="user-row">
          <div className="avatar">{user ? initials(user.name) : '?'}</div>
          <div>
            <b>{user?.name ?? 'User'}</b>
            <small>{user?.email}</small>
          </div>
        </div>
        <button className="nav-link sign-out" type="button" onClick={signOut}>
          <LogOut size={18} /> Sign out
        </button>
      </div>
    </aside>
  )
}
