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
import CollegeShell from './CollegeShell'
import api from '../../services/api'

export default function CollegeSkillGap() {
  const [students, setStudents] = useState([])
  const [companies, setCompanies] = useState([])
  const [department, setDepartment] = useState('')
  const [studentId, setStudentId] = useState('')
  const [companyId, setCompanyId] = useState('')
  const [analysis, setAnalysis] = useState(null)

  useEffect(() => {
    Promise.all([api.get('/api/college/students'), api.get('/api/college/companies')]).then(
      ([sRes, cRes]) => {
        setStudents(sRes.data)
        setCompanies(cRes.data)
        if (sRes.data.length && cRes.data.length) {
          setStudentId(String(sRes.data[0].id))
          setCompanyId(String(cRes.data[0].id))
        }
      }
    )
  }, [])

  const departments = Array.from(new Set(students.map((s) => s.department))).sort()
  const filteredStudents = department
    ? students.filter((s) => s.department === department)
    : students

  useEffect(() => {
    if (filteredStudents.length > 0 && !filteredStudents.some((s) => String(s.id) === studentId)) {
      setStudentId(String(filteredStudents[0].id))
    }
  }, [department, students])

  useEffect(() => {
    if (studentId && companyId) {
      api
        .get('/api/college/skill-gap', { params: { student_id: studentId, company_id: companyId } })
        .then((res) => setAnalysis(res.data))
    }
  }, [studentId, companyId])

  const gap = analysis?.skill_gap

  return (
    <CollegeShell
      title="Skill Gap Analysis"
      subtitle="Select company, department, and student to compare current skills against company expectations"
    >
      <div className="card section-company" style={{ marginBottom: 20 }}>
        <div className="grid-3">
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Select Company</label>
            <select
              className="form-select"
              value={companyId}
              onChange={(e) => setCompanyId(e.target.value)}
            >
              {companies.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.role_title})
                </option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Filter Department</label>
            <select
              className="form-select"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
            >
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Select Student</label>
            <select
              className="form-select"
              value={studentId}
              onChange={(e) => setStudentId(e.target.value)}
            >
              {filteredStudents.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.register_number} – {s.full_name}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {gap && (
        <>
          <div className="grid-3" style={{ marginBottom: 20 }}>
            <div className="stat-card">
              <div>
                <div className="stat-label">Cosine Similarity</div>
                <div className="stat-value">{gap.cosine_similarity}</div>
              </div>
              <span className="badge badge-info">Skill Vector Alignment</span>
            </div>
            <div className="stat-card">
              <div>
                <div className="stat-label">Skills Meeting Target</div>
                <div className="stat-value" style={{ color: '#059669' }}>
                  {gap.skills_meeting_req.length}/{gap.gaps.length}
                </div>
              </div>
              <span className="badge badge-success">On Track</span>
            </div>
            <div className="stat-card">
              <div>
                <div className="stat-label">Average Positive Gap</div>
                <div className="stat-value" style={{ color: '#d97706' }}>
                  {gap.avg_positive_gap}%
                </div>
              </div>
              <span className="badge badge-warning">Needs Practice</span>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <div className="card-title">Company Expected vs Student Current Skills</div>
              </div>
              <div style={{ width: '100%', height: 290 }}>
                <ResponsiveContainer>
                  <BarChart data={gap.gaps}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="skill_name" fontSize={11} />
                    <YAxis domain={[0, 100]} fontSize={12} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="required_level" name="Company Expected (%)" fill="#4f46e5" />
                    <Bar dataKey="current_level" name="Student Current (%)" fill="#0d9488" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <div className="card-title">Skill Gap Breakdown</div>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {gap.gaps.map((g) => (
                  <div key={g.skill_name}>
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        fontSize: 13.5,
                        marginBottom: 4,
                      }}
                    >
                      <strong>{g.skill_name}</strong>
                      <span>
                        Current: {g.current_level}% / Expected: {g.required_level}%{' '}
                        <strong style={{ color: g.gap > 0 ? '#dc2626' : '#059669' }}>
                          ({g.gap > 0 ? `Gap +${g.gap}%` : 'Met'})
                        </strong>
                      </span>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill"
                        style={{
                          width: `${Math.min(100, g.current_level)}%`,
                          background: g.gap > 0 ? '#d97706' : '#059669',
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </CollegeShell>
  )
}
