import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import StudentShell from './StudentShell'
import api from '../../services/api'

export default function StudentDashboard() {
  const [data, setData] = useState(null)

  useEffect(() => {
    api.get('/api/student/dashboard').then((res) => setData(res.data))
  }, [])

  if (!data) {
    return (
      <StudentShell title="Dashboard">
        <div className="card">Loading your dashboard...</div>
      </StudentShell>
    )
  }

  const { student, assessments } = data
  const latest = student.latest_assessment
  const latestFb = student.latest_feedback

  return (
    <StudentShell
      title={`Welcome, ${student.full_name}`}
      subtitle={`${student.register_number} • ${student.department} • Year ${student.year_of_study}`}
    >
      {/* Latest Assessment Score & Simple Overview */}
      <div className="grid-3" style={{ marginBottom: 20 }}>
        <div className="stat-card">
          <div>
            <div className="stat-label">Latest Assessment Score</div>
            <div className="stat-value">
              {latest ? `${latest.obtained_marks}/${latest.max_marks}` : '-'}
            </div>
          </div>
          <span className="badge badge-info">{latest ? `${latest.percentage}%` : 'No tests'}</span>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Recent Assessment</div>
            <div style={{ fontSize: 16, fontWeight: 700, marginTop: 6 }}>
              {latest ? latest.assessment_name : 'No assessment uploaded yet'}
            </div>
          </div>
          <span
            className={`badge ${
              latest?.trend === 'improved'
                ? 'badge-success'
                : latest?.trend === 'declined'
                ? 'badge-danger'
                : 'badge-neutral'
            }`}
          >
            {latest ? latest.trend : 'initial'}
          </span>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Overall Average</div>
            <div className="stat-value">{student.average_percentage}%</div>
          </div>
          <span className="badge badge-neutral">{student.assessments_count} tests</span>
        </div>
      </div>

      {/* Latest Two-Line Personalized Feedback */}
      <div className="card section-feedback" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div className="card-title">Latest Personalized Feedback</div>
          <Link to="/student/assessments" className="btn btn-secondary btn-sm">
            View All Assessments
          </Link>
        </div>
        {latestFb ? (
          <div className="feedback-box" style={{ background: '#ffffff' }}>
            <div className="feedback-line">{latestFb.line_1}</div>
            <div className="feedback-line">{latestFb.line_2}</div>
          </div>
        ) : (
          <p style={{ fontSize: 14, color: '#64748b' }}>
            Your two-line personalized feedback will appear here after your first assessment report is uploaded.
          </p>
        )}
      </div>

      {/* Simple Progress Overview */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">Simple Progress Overview</div>
          <Link to="/student/progress" className="btn btn-teal btn-sm">
            Open Full Progress Charts
          </Link>
        </div>
        {assessments.length === 0 ? (
          <p style={{ fontSize: 14, color: '#64748b' }}>
            No daily assessment history recorded yet.
          </p>
        ) : (
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer>
              <LineChart data={assessments}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="assessment_date" fontSize={12} />
                <YAxis domain={[0, 100]} fontSize={12} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="percentage"
                  name="Score (%)"
                  stroke="#0d9488"
                  strokeWidth={3}
                  dot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </StudentShell>
  )
}
