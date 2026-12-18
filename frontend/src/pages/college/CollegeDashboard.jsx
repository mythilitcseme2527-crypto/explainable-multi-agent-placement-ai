import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Building2, ClipboardList, FileSpreadsheet, Users } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import CollegeShell from './CollegeShell'
import api from '../../services/api'

export default function CollegeDashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get('/api/college/dashboard')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false))
  }, [])

  if (loading || !data) {
    return (
      <CollegeShell title="Dashboard">
        <div className="card">Loading placement overview...</div>
      </CollegeShell>
    )
  }

  const { metrics, department_performance, recent_activity } = data

  return (
    <CollegeShell
      title="Placement Dashboard"
      subtitle="Simple overview of students, assessments, uploaded reports, and recent activity"
    >
      {/* 4 Simple Overview Cards */}
      <div className="grid-4" style={{ marginBottom: 22 }}>
        <div className="stat-card">
          <div>
            <div className="stat-label">Total Students</div>
            <div className="stat-value">{metrics.total_students}</div>
          </div>
          <div className="stat-icon">
            <Users size={20} />
          </div>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Total Assessments</div>
            <div className="stat-value">{metrics.total_assessments}</div>
          </div>
          <div className="stat-icon" style={{ background: '#eef2ff', color: '#4f46e5' }}>
            <ClipboardList size={20} />
          </div>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Reports Uploaded</div>
            <div className="stat-value">{metrics.total_uploaded_reports}</div>
          </div>
          <div className="stat-icon" style={{ background: '#f0fdfa', color: '#0d9488' }}>
            <FileSpreadsheet size={20} />
          </div>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Companies Added</div>
            <div className="stat-value">{metrics.total_companies}</div>
          </div>
          <div className="stat-icon" style={{ background: '#f5f3ff', color: '#7c3aed' }}>
            <Building2 size={20} />
          </div>
        </div>
      </div>

      {/* Overall Performance Summary + Recent Activities */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div className="card-title">Overall Student Performance Summary</div>
            <Link to="/college/progress" className="btn btn-secondary btn-sm">
              View Progress
            </Link>
          </div>
          {department_performance.length === 0 ? (
            <p style={{ fontSize: 14, color: '#64748b' }}>
              No department performance data available yet.
            </p>
          ) : (
            <div style={{ width: '100%', height: 270 }}>
              <ResponsiveContainer>
                <BarChart data={department_performance}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="department" fontSize={12} />
                  <YAxis domain={[0, 100]} fontSize={12} />
                  <Tooltip />
                  <Bar
                    dataKey="avg_percentage"
                    name="Average Score (%)"
                    fill="#2563eb"
                    radius={[8, 8, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title">Recent Activities</div>
            <Link to="/college/upload" className="btn btn-primary btn-sm">
              Upload Report
            </Link>
          </div>
          {recent_activity.length === 0 ? (
            <p style={{ fontSize: 14, color: '#64748b' }}>
              No recent assessment activities recorded yet.
            </p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {recent_activity.slice(0, 5).map((item) => (
                <div
                  key={item.result_id}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '10px 12px',
                    background: '#f8fafc',
                    borderRadius: 10,
                    border: '1px solid #e2e8f0',
                  }}
                >
                  <div>
                    <Link
                      to={`/college/students/${item.student_id}`}
                      style={{ fontWeight: 600, color: '#2563eb', fontSize: 14 }}
                    >
                      {item.student_name}
                    </Link>
                    <div style={{ fontSize: 12, color: '#64748b' }}>
                      {item.assessment_name} • {item.assessment_date}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontWeight: 700, fontSize: 14 }}>{item.percentage}%</div>
                    <span
                      className={`badge ${
                        item.trend === 'improved'
                          ? 'badge-success'
                          : item.trend === 'declined'
                          ? 'badge-danger'
                          : 'badge-info'
                      }`}
                    >
                      {item.trend}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </CollegeShell>
  )
}
