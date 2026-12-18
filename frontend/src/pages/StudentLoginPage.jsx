import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, GraduationCap, ShieldCheck } from 'lucide-react'
import SkilloraLogo from '../components/SkilloraLogo'
import { useAuth } from '../services/AuthContext'
import { validateStudentEmail } from '../utils/validation'

export default function StudentLoginPage() {
  const { loginStudent } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    const domainErr = validateStudentEmail(email)
    if (domainErr) {
      setError(domainErr)
      return
    }
    setLoading(true)
    try {
      await loginStudent(email, password)
      navigate('/student')
    } catch (err) {
      const detail = err.response?.data?.detail
      if (Array.isArray(detail)) {
        setError(detail[0]?.msg?.replace(/^Value error,\s*/i, '') || 'Invalid student login credentials.')
      } else {
        setError(detail || 'Invalid student login credentials.')
      }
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
      <div className="card" style={{ width: '100%', maxWidth: 450, padding: 32 }}>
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
            <h1 style={{ fontSize: 20, fontWeight: 800 }}>Student Login</h1>
            <p style={{ fontSize: 13, color: '#64748b' }}>
              Sign in with credentials issued by your College Placement Team
            </p>
          </div>
        </div>

        {error && <div className="alert alert-danger">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Student Email</label>
            <input
              type="email"
              className="form-input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@gmail.com or name@college.ac.in"
              required
            />
            <span className="form-hint">
              Accepted email: @gmail.com or college email ending in .ac.in
            </span>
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
            className="btn btn-indigo"
            style={{ width: '100%', marginTop: 8 }}
            disabled={loading}
          >
            <GraduationCap size={16} />
            {loading ? 'Signing in...' : 'Sign In to Student Portal'}
          </button>
        </form>

        <div
          className="card section-feedback"
          style={{ marginTop: 20, padding: 14, fontSize: 12.5 }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <strong>Demo Login Details</strong>
            <span className="badge badge-purple">Demo Only</span>
          </div>
          <div>Sample Email: <code>arjun.demo@gmail.com</code> (Password: <code>Student@2026</code>)</div>
          <div>Sample Email: <code>priya.demo@gmail.com</code> (Password: <code>Student@2026</code>)</div>
          <div>Sample Email: <code>karthik.demo@gmail.com</code> (Password: <code>Student@2026</code>)</div>
        </div>

        <div style={{ marginTop: 16, textAlign: 'center', fontSize: 13, color: '#64748b' }}>
          <ShieldCheck size={13} style={{ verticalAlign: 'middle', marginRight: 4 }} />
          Placement Officer?{' '}
          <Link to="/login/college" style={{ color: '#2563eb', fontWeight: 600 }}>
            College Login
          </Link>
        </div>
      </div>
    </div>
  )
}
