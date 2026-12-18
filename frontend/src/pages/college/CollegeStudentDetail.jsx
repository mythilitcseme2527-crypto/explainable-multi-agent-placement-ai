import React, { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import CollegeShell from './CollegeShell'
import api from '../../services/api'

export default function CollegeStudentDetail() {
  const { studentId } = useParams()
  const [detail, setDetail] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    api
      .get(`/api/college/students/${studentId}`)
      .then((res) => setDetail(res.data))
      .finally(() => setLoading(false))
  }, [studentId])

  if (loading || !detail) {
    return (
      <CollegeShell title="Student Details">
        <div className="card">Loading student details...</div>
      </CollegeShell>
    )
  }

  const { student, assessments, explainability, company_skill_gap } = detail

  return (
    <CollegeShell
      title={`${student.full_name} (${student.register_number})`}
      subtitle={`${student.department} • Year ${student.year_of_study} • ${student.email}`}
    >
      <div style={{ marginBottom: 16 }}>
        <Link to="/college/students" className="btn btn-secondary btn-sm">
          <ArrowLeft size={14} /> Back to Student Management
        </Link>
      </div>

      {/* Academic & Profile Summary */}
      <div className="grid-4" style={{ marginBottom: 20 }}>
        <div className="stat-card">
          <div>
            <div className="stat-label">CGPA</div>
            <div className="stat-value">{student.cgpa}</div>
          </div>
          <span className="badge badge-info">{student.student_code}</span>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Average Assessment</div>
            <div className="stat-value">{student.average_percentage}%</div>
          </div>
          <span className="badge badge-neutral">{student.assessments_count} tests</span>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Aptitude</div>
            <div className="stat-value">{student.aptitude_score}%</div>
          </div>
          <span className="badge badge-info">Profile</span>
        </div>
        <div className="stat-card">
          <div>
            <div className="stat-label">Communication</div>
            <div className="stat-value">{student.communication_score}%</div>
          </div>
          <span className="badge badge-info">Profile</span>
        </div>
      </div>

      {/* Charts */}
      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <div className="card-title">Daily Assessment Trend</div>
          </div>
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
                  name="Score %"
                  stroke="#2563eb"
                  strokeWidth={3}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title">Skill Levels</div>
          </div>
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={student.skill_levels}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="skill_name" fontSize={11} />
                <YAxis domain={[0, 100]} fontSize={12} />
                <Tooltip />
                <Bar dataKey="current_level" name="Current (%)" fill="#0d9488" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Profile Details & Internal Explainability */}
      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card section-company">
          <div className="card-header">
            <div className="card-title">Academic &amp; Portfolio Details</div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: 13.5 }}>
            <div>
              <strong>Programming Languages:</strong>{' '}
              {(student.programming_languages || []).join(', ') || 'None listed'}
            </div>
            <div>
              <strong>Technical Skills:</strong>{' '}
              {(student.technical_skills || []).join(', ') || 'None listed'}
            </div>
            <div>
              <strong>Projects:</strong> {(student.projects || []).join(', ') || 'None listed'}
            </div>
            <div>
              <strong>Internships:</strong>{' '}
              {(student.internships || []).join(', ') || 'None listed'}
            </div>
            <div>
              <strong>Certifications:</strong>{' '}
              {(student.certifications || []).join(', ') || 'None listed'}
            </div>
          </div>
        </div>

        <div className="card section-analytics">
          <div className="card-header">
            <div className="card-title">Internal Model &amp; SHAP Factors (Placement Team)</div>
          </div>
          {explainability ? (
            <div>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 10 }}>
                <span className="badge badge-info">
                  Internal Readiness: {explainability.predicted_label}
                </span>
                <span className="badge badge-neutral">
                  Cosine Similarity: {company_skill_gap?.cosine_similarity}
                </span>
              </div>
              {(explainability.shap_values || []).slice(0, 5).map((sv) => (
                <div
                  key={sv.feature}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    fontSize: 13,
                    padding: '4px 0',
                    borderBottom: '1px solid #e2e8f0',
                  }}
                >
                  <span>
                    {sv.label} ({sv.feature_value})
                  </span>
                  <strong style={{ color: sv.shap_value >= 0 ? '#059669' : '#dc2626' }}>
                    {sv.shap_value >= 0 ? '+' : ''}
                    {sv.shap_value}
                  </strong>
                </div>
              ))}
            </div>
          ) : (
            <p style={{ fontSize: 13.5, color: '#64748b' }}>
              No model prediction recorded yet for this student.
            </p>
          )}
        </div>
      </div>

      {/* Assessment History */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">Permanent Assessment &amp; Feedback History</div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Assessment</th>
                <th>Marks</th>
                <th>Percentage</th>
                <th>Trend</th>
                <th>Two-Line Personalized Feedback</th>
              </tr>
            </thead>
            <tbody>
              {assessments.map((a) => (
                <tr key={a.result_id}>
                  <td>{a.assessment_date}</td>
                  <td>{a.assessment_name}</td>
                  <td>
                    {a.obtained_marks}/{a.max_marks}
                  </td>
                  <td>
                    <strong>{a.percentage}%</strong>
                  </td>
                  <td>
                    <span
                      className={`badge ${
                        a.trend === 'improved'
                          ? 'badge-success'
                          : a.trend === 'declined'
                          ? 'badge-danger'
                          : 'badge-info'
                      }`}
                    >
                      {a.trend}
                    </span>
                  </td>
                  <td style={{ minWidth: 320 }}>
                    {a.feedback && (
                      <div className="feedback-box">
                        <div className="feedback-line">{a.feedback.line_1}</div>
                        <div className="feedback-line">{a.feedback.line_2}</div>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </CollegeShell>
  )
}
