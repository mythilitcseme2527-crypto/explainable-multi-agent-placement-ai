import React, { useEffect, useState } from 'react'
import { Edit3, Eye, Plus, X } from 'lucide-react'
import CollegeShell from './CollegeShell'
import api from '../../services/api'

export default function CollegeAssessments() {
  const [assessments, setAssessments] = useState([])
  const [companies, setCompanies] = useState([])
  const [selected, setSelected] = useState(null)
  const [showCreate, setShowCreate] = useState(false)
  const [correcting, setCorrecting] = useState(null)
  const [corrMarks, setCorrMarks] = useState('')
  const [corrNote, setCorrNote] = useState('')
  const [msg, setMsg] = useState('')

  const [form, setForm] = useState({
    name: '',
    assessment_date: new Date().toISOString().slice(0, 10),
    total_marks: 40,
    external_platform: 'HackerRank',
    description: '',
    company_id: '',
    topics: 'Arrays, Strings, Java',
  })

  const loadData = () => {
    api.get('/api/college/assessments').then((res) => setAssessments(res.data))
    api.get('/api/college/companies').then((res) => setCompanies(res.data))
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleCreate = async (e) => {
    e.preventDefault()
    const topicsArr = form.topics
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean)
      .map((t) => ({ topic_name: t }))
    await api.post('/api/college/assessments', {
      name: form.name,
      assessment_date: form.assessment_date,
      total_marks: Number(form.total_marks),
      external_platform: form.external_platform,
      description: form.description,
      company_id: form.company_id ? Number(form.company_id) : null,
      topics: topicsArr,
    })
    setShowCreate(false)
    setMsg('Daily assessment created.')
    loadData()
  }

  const openAssessment = (id) => {
    api.get(`/api/college/assessments/${id}`).then((res) => setSelected(res.data))
  }

  const submitCorrection = async (e) => {
    e.preventDefault()
    await api.put(`/api/college/assessments/results/${correcting.result_id}`, {
      obtained_marks: Number(corrMarks),
      correction_note: corrNote,
    })
    setCorrecting(null)
    setMsg('Assessment score corrected and two-line feedback regenerated with audit trail.')
    openAssessment(selected.assessment.id)
    loadData()
  }

  return (
    <CollegeShell
      title="Daily Assessments"
      subtitle="Manage external assessment metadata, view student results, and audit-correct scores"
    >
      {msg && <div className="alert alert-success">{msg}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div className="card-title">Assessment Registry</div>
          <button className="btn btn-primary" onClick={() => setShowCreate(true)}>
            <Plus size={16} /> New Assessment
          </button>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Assessment Name</th>
                <th>Date</th>
                <th>Topics Covered</th>
                <th>Platform</th>
                <th>Max Marks</th>
                <th>Submissions / Avg</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {assessments.map((a) => (
                <tr key={a.id}>
                  <td>
                    <strong>{a.name}</strong>
                    {a.company_name && (
                      <div style={{ fontSize: 12, color: '#64748b' }}>Target: {a.company_name}</div>
                    )}
                  </td>
                  <td>{a.assessment_date}</td>
                  <td>{a.topics.map((t) => t.topic_name).join(', ') || 'General'}</td>
                  <td>{a.external_platform || 'External'}</td>
                  <td>{a.total_marks}</td>
                  <td>
                    {a.submissions_count} students ({a.average_percentage}%)
                  </td>
                  <td>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => openAssessment(a.id)}
                    >
                      <Eye size={14} /> Results
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {selected && (
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">{selected.assessment.name} – Student Results</div>
              <div style={{ fontSize: 12.5, color: '#64748b' }}>
                Date: {selected.assessment.assessment_date} | Max Marks:{' '}
                {selected.assessment.total_marks}
              </div>
            </div>
            <button className="btn btn-secondary btn-sm" onClick={() => setSelected(null)}>
              <X size={14} /> Close
            </button>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Reg. No</th>
                  <th>Student</th>
                  <th>Marks</th>
                  <th>Topic Breakdown</th>
                  <th>Two-Line Feedback</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {selected.results.map((r) => (
                  <tr key={r.result_id}>
                    <td>{r.register_number}</td>
                    <td>{r.student_name}</td>
                    <td>
                      <strong>
                        {r.obtained_marks}/{r.max_marks}
                      </strong>{' '}
                      ({r.percentage}%)
                      {r.is_corrected && (
                        <div style={{ fontSize: 11, color: '#d97706' }}>
                          Corrected: {r.correction_note}
                        </div>
                      )}
                    </td>
                    <td>
                      {r.topic_marks.length > 0 ? (
                        r.topic_marks.map((t) => (
                          <div key={t.topic_name} style={{ fontSize: 12 }}>
                            {t.topic_name}: {t.obtained_marks}/{t.max_marks}
                          </div>
                        ))
                      ) : (
                        <span style={{ fontSize: 12, color: '#64748b' }}>Overall score only</span>
                      )}
                    </td>
                    <td style={{ minWidth: 320 }}>
                      {r.feedback && (
                        <div className="feedback-box">
                          <div className="feedback-line">{r.feedback.line_1}</div>
                          <div className="feedback-line">{r.feedback.line_2}</div>
                        </div>
                      )}
                    </td>
                    <td>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => {
                          setCorrecting(r)
                          setCorrMarks(String(r.obtained_marks))
                          setCorrNote('')
                        }}
                      >
                        <Edit3 size={14} /> Correct
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {showCreate && (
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
          <div className="card" style={{ width: '100%', maxWidth: 540 }}>
            <div className="card-header">
              <div className="card-title">Create Daily Assessment</div>
              <button className="btn btn-secondary btn-sm" onClick={() => setShowCreate(false)}>
                <X size={14} />
              </button>
            </div>
            <form onSubmit={handleCreate}>
              <div className="form-group">
                <label className="form-label">Assessment Name</label>
                <input
                  className="form-input"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  placeholder="e.g. Day 2 Assessment - Java & DSA"
                  required
                />
              </div>
              <div className="form-grid">
                <div className="form-group">
                  <label className="form-label">Date</label>
                  <input
                    type="date"
                    className="form-input"
                    value={form.assessment_date}
                    onChange={(e) => setForm({ ...form, assessment_date: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Total Marks</label>
                  <input
                    type="number"
                    className="form-input"
                    value={form.total_marks}
                    onChange={(e) => setForm({ ...form, total_marks: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">External Test Platform (Optional)</label>
                  <input
                    className="form-input"
                    value={form.external_platform}
                    onChange={(e) => setForm({ ...form, external_platform: e.target.value })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Target Company (Optional)</label>
                  <select
                    className="form-select"
                    value={form.company_id}
                    onChange={(e) => setForm({ ...form, company_id: e.target.value })}
                  >
                    <option value="">-- Select Company --</option>
                    {companies.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Topics Covered (comma-separated)</label>
                <input
                  className="form-input"
                  value={form.topics}
                  onChange={(e) => setForm({ ...form, topics: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Description</label>
                <textarea
                  className="form-textarea"
                  rows="2"
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowCreate(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Assessment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {correcting && (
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
          <div className="card" style={{ width: '100%', maxWidth: 440 }}>
            <div className="card-header">
              <div className="card-title">Correct Score – {correcting.student_name}</div>
              <button className="btn btn-secondary btn-sm" onClick={() => setCorrecting(null)}>
                <X size={14} />
              </button>
            </div>
            <form onSubmit={submitCorrection}>
              <div className="form-group">
                <label className="form-label">
                  Corrected Obtained Marks (Max: {correcting.max_marks})
                </label>
                <input
                  type="number"
                  step="0.5"
                  min="0"
                  max={correcting.max_marks}
                  className="form-input"
                  value={corrMarks}
                  onChange={(e) => setCorrMarks(e.target.value)}
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label">Correction Reason (Audit Trail)</label>
                <input
                  className="form-input"
                  value={corrNote}
                  onChange={(e) => setCorrNote(e.target.value)}
                  placeholder="e.g. Manual re-evaluation of Q3"
                  required
                />
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setCorrecting(null)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Update &amp; Regenerate Feedback
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </CollegeShell>
  )
}
