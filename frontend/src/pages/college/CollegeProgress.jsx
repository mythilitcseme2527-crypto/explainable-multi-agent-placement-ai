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
import CollegeShell from './CollegeShell'
import api from '../../services/api'

export default function CollegeProgress() {
  const [students, setStudents] = useState([])
  const [selectedId, setSelectedId] = useState('')
  const [detail, setDetail] = useState(null)

  useEffect(() => {
    api.get('/api/college/students').then((res) => {
      setStudents(res.data)
      if (res.data.length > 0) {
        setSelectedId(String(res.data[0].id))
      }
    })
  }, [])

  useEffect(() => {
    if (selectedId) {
      api.get(`/api/college/students/${selectedId}`).then((res) => setDetail(res.data))
    }
  }, [selectedId])

  const assessments = detail?.assessments || []
  const topicAverages = detail?.topic_averages || []
  const skills = detail?.student?.skill_levels || []
  const latest = assessments[assessments.length - 1]
  const previous = assessments.length >= 2 ? assessments[assessments.length - 2] : null

  return (
    <CollegeShell
      title="Student Progress Monitoring"
      subtitle="Select a student to inspect daily improvement, topic performance, and historical feedback"
    >
      <div className="card section-progress" style={{ marginBottom: 20 }}>
        <div className="form-group" style={{ marginBottom: 0, maxWidth: 460 }}>
          <label className="form-label">Select Student to Monitor</label>
          <select
            className="form-select"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
          >
            {students.map((s) => (
              <option key={s.id} value={s.id}>
                {s.register_number} – {s.full_name} ({s.department})
              </option>
            ))}
          </select>
        </div>
      </div>

      {detail && (
        <>
          <div className="grid-3" style={{ marginBottom: 20 }}>
            <div className="stat-card">
              <div>
                <div className="stat-label">Previous Assessment Marks</div>
                <div className="stat-value">
                  {previous ? `${previous.obtained_marks}/${previous.max_marks}` : '-'}
                </div>
              </div>
              <span className="badge badge-neutral">
                {previous ? `${previous.percentage}%` : 'No prior test'}
              </span>
            </div>
            <div className="stat-card">
              <div>
                <div className="stat-label">Current Assessment Marks</div>
                <div className="stat-value">
                  {latest ? `${latest.obtained_marks}/${latest.max_marks}` : '-'}
                </div>
              </div>
              <span
                className={`badge ${
                  latest?.trend === 'improved'
                    ? 'badge-success'
                    : latest?.trend === 'declined'
                    ? 'badge-danger'
                    : 'badge-info'
                }`}
              >
                {latest ? `${latest.percentage}% (${latest.trend})` : 'No tests'}
              </span>
            </div>
            <div className="stat-card">
              <div>
                <div className="stat-label">Total Assessments Completed</div>
                <div className="stat-value">{assessments.length}</div>
              </div>
              <span className="badge badge-info">Avg {detail.student.average_percentage}%</span>
            </div>
          </div>

          <div className="grid-2" style={{ marginBottom: 20 }}>
            <div className="card">
              <div className="card-header">
                <div className="card-title">Daily Percentage Trend</div>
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
                      stroke="#0d9488"
                      strokeWidth={3}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <div className="card-title">Topic-Wise &amp; Skill Progress</div>
              </div>
              <div style={{ width: '100%', height: 240 }}>
                <ResponsiveContainer>
                  <BarChart data={topicAverages.length ? topicAverages : skills}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey={topicAverages.length ? 'topic_name' : 'skill_name'} fontSize={11} />
                    <YAxis domain={[0, 100]} fontSize={12} />
                    <Tooltip />
                    <Legend />
                    <Bar
                      dataKey={topicAverages.length ? 'avg_percentage' : 'current_level'}
                      name="Average (%)"
                      fill="#4f46e5"
                      radius={[6, 6, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <div className="card-title">Historical Assessments &amp; Two-Line Feedback</div>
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
        </>
      )}
    </CollegeShell>
  )
}
