import React, { useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { LogOut, Menu } from 'lucide-react'
import SkilloraLogo from './SkilloraLogo'
import { useAuth } from '../services/AuthContext'

export default function Layout({ title, subtitle, navItems, children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-brand">
          <SkilloraLogo size={36} />
          <div className="sidebar-brand-text">
            <h2>Skillora</h2>
            <span>
              {user?.role === 'placement_team' ? 'Placement Team Portal' : 'Student Portal'}
            </span>
          </div>
        </div>

        <nav className="sidebar-nav">
          {navItems.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="user-pill">
            <strong>{user?.full_name}</strong>
            <span>{user?.register_number || user?.designation || user?.email}</span>
          </div>
          <button
            className="btn btn-secondary btn-sm"
            style={{ width: '100%' }}
            onClick={handleLogout}
          >
            <LogOut size={15} />
            Logout
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button
              className="btn btn-secondary btn-sm mobile-menu-btn"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Toggle Menu"
            >
              <Menu size={18} />
            </button>
            <div>
              <div className="topbar-title">{title}</div>
              {subtitle && <div className="topbar-subtitle">{subtitle}</div>}
            </div>
          </div>
          <div style={{ fontSize: 12, color: '#64748b' }}>
            Discover Skills. Bridge Gaps. Achieve Placements.
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>
    </div>
  )
}
