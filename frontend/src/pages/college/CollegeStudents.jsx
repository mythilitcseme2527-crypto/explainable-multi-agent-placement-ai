import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Edit3, Eye, KeyRound, Plus, Search, X } from 'lucide-react'
import CollegeShell from './CollegeShell'
import api from '../../services/api'
import { validateStudentEmail } from '../../utils/validation'

const EMPTY_FORM = {
  register_number: '',
  full_name: '',
  department: 'Computer Science',
  year_of_study: 4,
  email: '',
  password: '',
  cgpa: 7.5,
  technical_skills: 'Data Structures, Arrays, Strings, SQL',
  programming_languages: 'Java, Python',
  projects: '',
  internships: '',
  certifications: '',
  aptitude_score: 65,
  communication_score: 65,
}

export default function CollegeStudents() {
  const [students, setStudents] = useState([])
  const [search, setSearch] = useState('')
  const [departmentFilter, setDepartmentFilter] = useState('')
  const [loading, setLoading] = useState(true)

  const [showModal, setShowModal] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const loadStudents = (q = search, dept = departmentFilter) => {
    setLoading(true)
    api
      .get('/api/college/students', {
        params: {
          ...(q ? { search: q } : {}),
          ...(dept ? { department: dept } : {}),
        },
      })
      .then((res) => setStudents(res.data))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadStudents('', '')
  }, [])

  const departments = Array.from(new Set(students.map((s) => s.department))).sort()

  const openCreate = () => {
    setEditingId(null)
    setForm(EMPTY_FORM)
    setError('')
    setShowModal(true)
  }

  const openEdit = (st) => {
    setEditingId(st.id)
    setForm({
      register_number: st.register_number,
      full_name: st.full_name,
      department: st.department,
      year_of_study: st.year_of_study,
      email: st.email,
      password: '',
      cgpa: st.cgpa,
      technical_skills: (st.technical_skills || []).join(', '),
      programming_languages: (st.programming_languages || []).join(', '),
      projects: (st.projects || []).join(', '),
      internships: (st.internships || []).join(', '),
      certifications: (st.certifications || []).join(', '),
      aptitude_score: st.aptitude_score,
      communication_score: st.communication_score,
    })
    setError('')
    setShowModal(true)
  }

  const splitCsv = (s) =>
    s
      .split(',')
      .map((x) => x.trim())
      .filter(Boolean)

  const handleSave = async (e) => {
    e.preventDefault()
    setError('')

    if (!editingId) {
      const emailErr = validateStudentEmail(form.email)
      if (emailErr) {
        setError(emailErr)
        return
      }
    }

    try {
      const payload = {
        full_name: form.full_name,
        department: form.department,
        year_of_study: Number(form.year_of_study),
        cgpa: Number(form.cgpa),
        technical_skills: splitCsv(form.technical_skills),
        programming_languages: splitCsv(form.programming_languages),
        projects: splitCsv(form.projects),
        internships: splitCsv(form.internships),
        certifications: splitCsv(form.certifications),
        aptitude_score: Number(form.aptitude_score),
        communication_score: Number(form.communication_score),
      }
      if (editingId) {
        if (form.password.trim()) payload.new_password = form.password.trim()
        await api.put(`/api/college/students/${editingId}`, payload)
        setMessage('Student profile and login credentials updated.')
      } else {
        await api.post('/api/college/students', {
          ...payload,
          register_number: form.register_number,
          email: form.email,
          password: form.password,
        })
        setMessage('Student account created successfully.')
      }
      setShowModal(false)
      loadStudents()
    } catch (err) {
      const detail = err.response?.data?.detail
      if (Array.isArray(detail)) {
        setError(detail[0]?.msg?.replace(/^Value error,\s*/i, '') || 'Could not save student.')
      } else {
        setError(detail || 'Could not save student.')
      }
    }
  }

  return (
    <CollegeShell
      title="Student Management"
      subtitle="Search students, filter by department, manage login credentials, and open individual profiles"
    >
      {message && <div className="alert alert-success">{message}</div>}

      <div className="card">
        <div className="card-header" style={{ flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', gap: 10, flex: 1, flexWrap: 'wrap' }}>
            <input
              className="form-input"
              style={{ maxWidth: 300 }}
              placeholder="Search by Name or Register Number..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && loadStudents(search, departmentFilter)}
            />
            <select
              className="form-select"
              style={{ maxWidth: 220 }}
              value={departmentFilter}
              onChange={(e) => {
                setDepartmentFilter(e.target.value)
                loadStudents(search, e.target.value)
              }}
            >
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
            <button
              className="btn btn-secondary"
              onClick={() => loadStudents(search, departmentFilter)}
            >
              <Search size={16} /> Search
            </button>
          </div>
          <button className="btn btn-primary" onClick={openCreate}>
            <Plus size={16} /> Add Student
          </button>
        </div>

        {loading ? (
          <p style={{ color: '#64748b', fontSize: 14 }}>Loading students...</p>
        ) : students.length === 0 ? (
          <div className="alert alert-info" style={{ marginBottom: 0 }}>
            No students matched your search criteria. Try clearing the search or add a new student.
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Register No</th>
                  <th>Student Name</th>
                  <th>Email</th>
                  <th>Department</th>
                  <th>CGPA</th>
                  <th>Avg Score</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {students.map((st) => (
                  <tr key={st.id}>
                    <td>
                      <strong>{st.register_number}</strong>
                      <div style={{ fontSize: 11.5, color: '#64748b' }}>{st.student_code}</div>
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{st.full_name}</div>
                      <div style={{ fontSize: 12, color: '#64748b' }}>Year {st.year_of_study}</div>
                    </td>
                    <td>{st.email}</td>
                    <td>{st.department}</td>
                    <td>{st.cgpa}</td>
                    <td>
                      <strong>{st.average_percentage}%</strong>
                      <div style={{ fontSize: 11.5, color: '#64748b' }}>
                        {st.assessments_count} tests
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                        <Link
                          to={`/college/students/${st.id}`}
                          className="btn btn-primary btn-sm"
                        >
                          <Eye size={14} /> View Profile
                        </Link>
                        <button className="btn btn-secondary btn-sm" onClick={() => openEdit(st)}>
                          <Edit3 size={14} /> Edit / Credentials
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add / Edit Student Modal */}
      {showModal && (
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
          <div
            className="card"
            style={{ width: '100%', maxWidth: 680, maxHeight: '90vh', overflowY: 'auto' }}
          >
            <div className="card-header">
              <div className="card-title">
                {editingId ? 'Edit Student & Login Credentials' : 'Add New Student Account'}
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setShowModal(false)}>
                <X size={14} />
              </button>
            </div>
            {error && <div className="alert alert-danger">{error}</div>}
            <form onSubmit={handleSave}>
              <div className="form-grid">
                <div className="form-group">
                  <label className="form-label">Register Number</label>
                  <input
                    className="form-input"
                    value={form.register_number}
                    disabled={!!editingId}
                    onChange={(e) => setForm({ ...form, register_number: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Full Name</label>
                  <input
                    className="form-input"
                    value={form.full_name}
                    onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Email Address</label>
                  <input
                    type="email"
                    className="form-input"
                    value={form.email}
                    disabled={!!editingId}
                    placeholder="name@gmail.com or name@college.ac.in"
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    required
                  />
                  <span className="form-hint">
                    Accepted email: @gmail.com or college email ending in .ac.in
                  </span>
                </div>
                <div className="form-group">
                  <label className="form-label">
                    <KeyRound size={13} style={{ verticalAlign: 'middle', marginRight: 4 }} />
                    {editingId ? 'Reset Password (optional)' : 'Login Password'}
                  </label>
                  <input
                    type="password"
                    className="form-input"
                    value={form.password}
                    onChange={(e) => setForm({ ...form, password: e.target.value })}
                    placeholder={editingId ? 'Leave blank to keep existing password' : 'Minimum 6 characters'}
                    required={!editingId}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Department</label>
                  <input
                    className="form-input"
                    value={form.department}
                    onChange={(e) => setForm({ ...form, department: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Year of Study</label>
                  <input
                    type="number"
                    min="1"
                    max="6"
                    className="form-input"
                    value={form.year_of_study}
                    onChange={(e) => setForm({ ...form, year_of_study: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">CGPA (0 - 10)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    max="10"
                    className="form-input"
                    value={form.cgpa}
                    onChange={(e) => setForm({ ...form, cgpa: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Aptitude Score (0 - 100)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    className="form-input"
                    value={form.aptitude_score}
                    onChange={(e) => setForm({ ...form, aptitude_score: e.target.value })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Communication Score (0 - 100)</label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    className="form-input"
                    value={form.communication_score}
                    onChange={(e) => setForm({ ...form, communication_score: e.target.value })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Programming Languages (comma-separated)</label>
                  <input
                    className="form-input"
                    value={form.programming_languages}
                    onChange={(e) => setForm({ ...form, programming_languages: e.target.value })}
                  />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Technical Skills (comma-separated)</label>
                <input
                  className="form-input"
                  value={form.technical_skills}
                  onChange={(e) => setForm({ ...form, technical_skills: e.target.value })}
                />
              </div>
              <div className="form-grid">
                <div className="form-group">
                  <label className="form-label">Projects (comma-separated)</label>
                  <input
                    className="form-input"
                    value={form.projects}
                    onChange={(e) => setForm({ ...form, projects: e.target.value })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Internships (comma-separated)</label>
                  <input
                    className="form-input"
                    value={form.internships}
                    onChange={(e) => setForm({ ...form, internships: e.target.value })}
                  />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Certifications (comma-separated)</label>
                <input
                  className="form-input"
                  value={form.certifications}
                  onChange={(e) => setForm({ ...form, certifications: e.target.value })}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 12 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  {editingId ? 'Save Changes' : 'Create Student'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </CollegeShell>
  )
}
