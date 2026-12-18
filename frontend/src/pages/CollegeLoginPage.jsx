import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, Building2, Lock } from 'lucide-react'
import SkilloraLogo from '../components/SkilloraLogo'
import { useAuth } from '../services/AuthContext'

export default function CollegeLoginPage() {
  const { loginCollege } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await loginCollege(email, password)
      navigate('/college')
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Please verify your credentials.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: '#f3f7fd',
        padding: 20,
      }}
    >
      <div className="card" style={{ width: '100%', maxWidth: 440, padding: 32 }}>
        <Link
          to="/"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 6,
            fontSize: 13,
            color: '#64748b',
            marginBottom: 20,
          }}
        >
          <ArrowLeft size={14} /> Back to Skillora Home
        </Link>

        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20 }}>
          <SkilloraLogo size={42} />
          <div>
            <h1 style={{ fontSize: 20, fontWeight: 800 }}>College Placement Login</h1>
            <p style={{ fontSize: 13, color: '#64748b' }}>
              Authorized Training &amp; Placement Team Portal
            </p>
          </div>
        </div>

        {error && <div className="alert alert-danger">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Placement Team Email</label>
            <input
              type="email"
              className="form-input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="placement@skillora.edu"
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label">Password</label>
            <input
              type="password"
              className="form-input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              required
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            style={{ width: '100%', marginTop: 8 }}
            disabled={loading}
          >
            <Building2 size={16} />
            {loading ? 'Signing in...' : 'Sign In to Placement Portal'}
          </button>
        </form>

        <div
          className="card section-assessment"
          style={{ marginTop: 20, padding: 14, fontSize: 12.5 }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <strong>Demo Login Details</strong>
            <span className="badge badge-info">Demo Only</span>
          </div>
          <div>Email: <code>placement@skillora.edu</code></div>
          <div>Password: <code>Placement@2026</code></div>
        </div>

        <div style={{ marginTop: 16, textAlign: 'center', fontSize: 13, color: '#64748b' }}>
          <Lock size={13} style={{ verticalAlign: 'middle', marginRight: 4 }} />
          Student?{' '}
          <Link to="/login/student" style={{ color: '#2563eb', fontWeight: 600 }}>
            Go to Student Login
          </Link>
        </div>
      </div>
    </div>
  )
}
