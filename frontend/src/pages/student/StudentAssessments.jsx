import React, { useEffect, useState } from 'react'
import { Eye, X } from 'lucide-react'
import StudentShell from './StudentShell'
import api from '../../services/api'

export default function StudentAssessments() {
  const [data, setData] = useState(null)
  const [selected, setSelected] = useState(null)

  useEffect(() => {
    api.get('/api/student/assessments').then((res) => setData(res.data))
  }, [])

  if (!data) {
    return (
      <StudentShell title="My Assessments">
        <div className="card">Loading your assessment records...</div>
      </StudentShell>
    )
  }

  return (
    <StudentShell
      title="My Assessments"
      subtitle="All previous assessment records, marks, topics, and two-line personalized feedback"
    >
      <div className="card">
        <div className="card-header">
          <div className="card-title">Assessment History ({data.assessments.length})</div>
        </div>
        {data.assessments.length === 0 ? (
          <div className="alert alert-info" style={{ marginBottom: 0 }}>
            No assessments have been uploaded for your account yet.
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Assessment Name</th>
                  <th>Marks</th>
                  <th>Percentage</th>
                  <th>Topics</th>
                  <th>Two-Line Personalized Feedback</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {data.assessments.map((a) => (
                  <tr key={a.result_id}>
                    <td>{a.assessment_date}</td>
                    <td>
                      <strong>{a.assessment_name}</strong>
                    </td>
                    <td>
                      {a.obtained_marks}/{a.max_marks}
                    </td>
                    <td>
                      <strong>{a.percentage}%</strong>
                    </td>
                    <td>
                      {a.topic_marks.length > 0
                        ? a.topic_marks.map((t) => t.topic_name).join(', ')
                        : 'Overall Score'}
                    </td>
                    <td style={{ minWidth: 320 }}>
                      {a.feedback && (
                        <div className="feedback-box">
                          <div className="feedback-line">{a.feedback.line_1}</div>
                          <div className="feedback-line">{a.feedback.line_2}</div>
                        </div>
                      )}
                    </td>
                    <td>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => setSelected(a)}
                      >
                        <Eye size={14} /> View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selected && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(15, 23, 42, 0.5)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 60,
            padding: 16,
          }}
        >
          <div className="card" style={{ width: '100%', maxWidth: 560 }}>
            <div className="card-header">
              <div>
                <div className="card-title">{selected.assessment_name}</div>
                <div style={{ fontSize: 12.5, color: '#64748b' }}>
                  Date: {selected.assessment_date}
                  {selected.external_platform ? ` • Platform: ${selected.external_platform}` : ''}
                </div>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setSelected(null)}>
                <X size={14} />
              </button>
            </div>

            <div style={{ display: 'flex', gap: 10, marginBottom: 14, flexWrap: 'wrap' }}>
              <span className="badge badge-info">
                Marks: {selected.obtained_marks}/{selected.max_marks} ({selected.percentage}%)
              </span>
              <span
                className={`badge ${
                  selected.trend === 'improved'
                    ? 'badge-success'
                    : selected.trend === 'declined'
                    ? 'badge-danger'
                    : 'badge-neutral'
                }`}
              >
                Trend: {selected.trend}
              </span>
            </div>

            {selected.topic_marks.length > 0 && (
              <div style={{ marginBottom: 14 }}>
                <strong style={{ fontSize: 13.5 }}>Topic-Wise Breakdown</strong>
                <div style={{ marginTop: 8, display: 'flex', flexDirection: 'column', gap: 6 }}>
                  {selected.topic_marks.map((t) => (
                    <div
                      key={t.topic_name}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        padding: '8px 12px',
                        background: '#f8fafc',
                        borderRadius: 8,
                        fontSize: 13.5,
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

            {selected.feedback && (
              <div className="feedback-box">
                <div className="feedback-line">{selected.feedback.line_1}</div>
                <div className="feedback-line">{selected.feedback.line_2}</div>
              </div>
            )}
          </div>
        </div>
      )}
    </StudentShell>
  )
}
