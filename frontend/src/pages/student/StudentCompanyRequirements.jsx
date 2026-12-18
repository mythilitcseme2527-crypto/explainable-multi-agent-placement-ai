import React, { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import StudentShell from './StudentShell'
import api from '../../services/api'

export default function StudentCompanyRequirements() {
  const [companies, setCompanies] = useState([])
  const [companyId, setCompanyId] = useState('')
  const [detail, setDetail] = useState(null)

  useEffect(() => {
    api.get('/api/student/companies').then((res) => {
      setCompanies(res.data)
      if (res.data.length > 0) {
        setCompanyId(String(res.data[0].id))
      }
    })
  }, [])

  useEffect(() => {
    if (companyId) {
      api
        .get('/api/student/company-skill-gap', { params: { company_id: companyId } })
        .then((res) => setDetail(res.data))
    }
  }, [companyId])

  const gap = detail?.skill_gap

  return (
    <StudentShell
      title="Company Skill Requirements"
      subtitle="Compare your current skill levels with company expectations and identify what to practise next"
    >
      <div className="card" style={{ marginBottom: 20 }}>
        <div className="form-group" style={{ marginBottom: 0, maxWidth: 420 }}>
          <label className="form-label">Select Target Company</label>
          <select
            className="form-select"
            value={companyId}
            onChange={(e) => setCompanyId(e.target.value)}
          >
            {companies.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} – {c.role_title}
              </option>
            ))}
          </select>
        </div>
        {detail?.company?.expectations && (
          <p style={{ marginTop: 10, fontSize: 13.5, color: '#475569' }}>
            <strong>Expectations:</strong> {detail.company.expectations}
          </p>
        )}
      </div>

      {gap && (
        <>
          <div className="grid-2" style={{ marginBottom: 20 }}>
            <div className="card">
              <div className="card-header">
                <div className="card-title">Required vs Your Current Skill Levels</div>
              </div>
              <div style={{ width: '100%', height: 280 }}>
                <ResponsiveContainer>
                  <BarChart data={gap.gaps}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="skill_name" fontSize={11} />
                    <YAxis domain={[0, 100]} fontSize={12} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="required_level" name="Company Required (%)" fill="#4f46e5" />
                    <Bar dataKey="current_level" name="Your Current (%)" fill="#06b6d4" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <div className="card-title">Skill Gap Breakdown</div>
                <span className="badge badge-info">Cosine Similarity: {gap.cosine_similarity}</span>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Skill</th>
                      <th>Required</th>
                      <th>Yours</th>
                      <th>Gap G(i)</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {gap.gaps.map((g) => (
                      <tr key={g.skill_name}>
                        <td>
                          <strong>{g.skill_name}</strong>
                        </td>
                        <td>{g.required_level}%</td>
                        <td>{g.current_level}%</td>
                        <td>
                          <strong style={{ color: g.gap > 0 ? '#dc2626' : '#059669' }}>
                            {g.gap > 0 ? `+${g.gap}%` : `${g.gap}%`}
                          </strong>
                        </td>
                        <td>
                          {g.gap > 0 ? (
                            <span className="badge badge-danger">Needs Improvement</span>
                          ) : (
                            <span className="badge badge-success">Meets Expectations</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <div className="card-title">Skills You Need to Improve</div>
              </div>
              {gap.skills_to_improve.length === 0 ? (
                <p style={{ fontSize: 14, color: '#059669' }}>
                  You currently meet all entered skill requirements for {detail.company.name}!
                </p>
              ) : (
                <ul style={{ paddingLeft: 20, fontSize: 14, color: '#334155', lineHeight: 1.8 }}>
                  {gap.skills_to_improve.map((s) => (
                    <li key={s.skill_name}>
                      <strong>{s.skill_name}</strong>: Current {s.current_level}% vs required{' '}
                      {s.required_level}% — practise targeted problems to close this {s.gap}% gap.
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <div className="card-title">Skills Meeting or Exceeding Expectations</div>
              </div>
              {gap.skills_meeting_req.length === 0 ? (
                <p style={{ fontSize: 14, color: '#64748b' }}>
                  Keep practicing daily assessments to bring your skills up to target levels.
                </p>
              ) : (
                <ul style={{ paddingLeft: 20, fontSize: 14, color: '#065f46', lineHeight: 1.8 }}>
                  {gap.skills_meeting_req.map((s) => (
                    <li key={s.skill_name}>
                      <strong>{s.skill_name}</strong>: {s.current_level}% (target {s.required_level}%)
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </>
      )}
    </StudentShell>
  )
}
