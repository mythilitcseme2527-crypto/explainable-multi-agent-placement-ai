import React, { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import StudentShell from './StudentShell'
import api from '../../services/api'

export default function StudentProgress() {
  const [data, setData] = useState(null)
  const [selectedResultId, setSelectedResultId] = useState('')

  useEffect(() => {
    api.get('/api/student/progress').then((res) => {
      setData(res.data)
      if (res.data.assessments.length > 0) {
        const last = res.data.assessments[res.data.assessments.length - 1]
        setSelectedResultId(String(last.result_id))
      }
    })
  }, [])

  if (!data) {
    return (
      <StudentShell title="My Progress">
        <div className="card">Loading your historical progress...</div>
      </StudentShell>
    )
  }

  const { student, assessments, topic_averages } = data
  const selectedAssessment = assessments.find((a) => String(a.result_id) === selectedResultId)

  const prevVsCurrentData = assessments.map((a) => ({
    name: a.assessment_date,
    previous: a.previous_percentage ?? a.percentage,
    current: a.percentage,
  }))

  return (
    <StudentShell
      title="My Progress"
      subtitle="Permanent historical assessment tracking, skill growth charts, and date-by-date details"
    >
      {/* 5 Required Progress Charts */}
      <div className="grid-2" style={{ marginBottom: 20 }}>
        {/* 1. Daily Marks Improvement */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">1. Daily Marks Improvement</div>
          </div>
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={assessments}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="assessment_date" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Legend />
                <Bar dataKey="obtained_marks" name="Obtained Marks" fill="#2563eb" />
                <Bar dataKey="max_marks" name="Max Marks" fill="#cbd5e1" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 2. Assessment Percentage Trend */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">2. Assessment Percentage Trend</div>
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
                  name="Score (%)"
                  stroke="#4f46e5"
                  strokeWidth={3}
                  dot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 3. Topic-Wise Performance */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">3. Topic-Wise Performance (%)</div>
          </div>
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={topic_averages}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="topic_name" fontSize={11} />
                <YAxis domain={[0, 100]} fontSize={12} />
                <Tooltip />
                <Bar dataKey="avg_percentage" name="Topic Avg (%)" fill="#06b6d4" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 4. Skill-Wise Progress */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">4. Skill-Wise Current Levels (%)</div>
          </div>
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={student.skill_levels}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="skill_name" fontSize={11} />
                <YAxis domain={[0, 100]} fontSize={12} />
                <Tooltip />
                <Bar dataKey="current_level" name="Current Skill (%)" fill="#059669" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* 5. Previous vs Current Performance + Assessment Selector */}
      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <div className="card-title">5. Previous vs Current Performance (%)</div>
          </div>
          <div style={{ width: '100%', height: 250 }}>
            <ResponsiveContainer>
              <BarChart data={prevVsCurrentData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" fontSize={12} />
                <YAxis domain={[0, 100]} fontSize={12} />
                <Tooltip />
                <Legend />
                <Bar dataKey="previous" name="Previous (%)" fill="#94a3b8" />
                <Bar dataKey="current" name="Current (%)" fill="#2563eb" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title">Inspect Assessment by Date</div>
            <select
              className="form-select"
              style={{ width: 'auto', minWidth: 220 }}
              value={selectedResultId}
              onChange={(e) => setSelectedResultId(e.target.value)}
            >
              {assessments.map((a) => (
                <option key={a.result_id} value={a.result_id}>
                  {a.assessment_date} – {a.assessment_name}
                </option>
              ))}
            </select>
          </div>

          {selectedAssessment ? (
            <div>
              <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 12 }}>
                <span className="badge badge-info">
                  Marks: {selectedAssessment.obtained_marks}/{selectedAssessment.max_marks} (
                  {selectedAssessment.percentage}%)
                </span>
                <span
                  className={`badge ${
                    selectedAssessment.trend === 'improved'
                      ? 'badge-success'
                      : selectedAssessment.trend === 'declined'
                      ? 'badge-danger'
                      : 'badge-neutral'
                  }`}
                >
                  Status: {selectedAssessment.trend}
                  {selectedAssessment.delta_percentage !== null &&
                    ` (${selectedAssessment.delta_percentage > 0 ? '+' : ''}${
                      selectedAssessment.delta_percentage
                    }%)`}
                </span>
              </div>

              {selectedAssessment.feedback && (
                <div className="feedback-box" style={{ marginBottom: 12 }}>
                  <div className="feedback-line">{selectedAssessment.feedback.line_1}</div>
                  <div className="feedback-line">{selectedAssessment.feedback.line_2}</div>
                </div>
              )}

              {selectedAssessment.topic_marks.length > 0 && (
                <div>
                  <strong style={{ fontSize: 13 }}>Topic Breakdown:</strong>
                  <div style={{ marginTop: 6, display: 'flex', flexDirection: 'column', gap: 6 }}>
                    {selectedAssessment.topic_marks.map((t) => (
                      <div
                        key={t.topic_name}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          fontSize: 13,
                          background: '#f8fafc',
                          padding: '6px 10px',
                          borderRadius: 6,
                        }}
                      >
                        <span>{t.topic_name}</span>
                        <strong>
                          {t.obtained_marks}/{t.max_marks} ({t.percentage}%)
                        </strong>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <p style={{ color: '#64748b', fontSize: 13.5 }}>No assessments recorded yet.</p>
          )}
        </div>
      </div>

      {/* Permanent Table */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">Complete Historical Progress Log</div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Assessment</th>
                <th>Marks</th>
                <th>Percentage</th>
                <th>Change</th>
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
    </StudentShell>
  )
}
