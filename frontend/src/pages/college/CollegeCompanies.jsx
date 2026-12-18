import React, { useEffect, useState } from 'react'
import { Edit3, Plus, Trash2, X } from 'lucide-react'
import CollegeShell from './CollegeShell'
import api from '../../services/api'

export default function CollegeCompanies() {
  const [companies, setCompanies] = useState([])
  const [showModal, setShowModal] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  const [form, setForm] = useState({
    name: '',
    role_title: 'Software Engineer',
    industry: 'IT & Software',
    description: '',
    expectations: '',
    other_requirements: '',
    requirements: [
      { skill_name: 'Java', category: 'programming', required_level: 80, weight: 1.0 },
      { skill_name: 'Data Structures', category: 'technical', required_level: 85, weight: 1.0 },
      { skill_name: 'Aptitude', category: 'aptitude', required_level: 80, weight: 1.0 },
    ],
  })

  const loadCompanies = () => {
    api.get('/api/college/companies').then((res) => setCompanies(res.data))
  }

  useEffect(() => {
    loadCompanies()
  }, [])

  const openNew = () => {
    setEditingId(null)
    setErr('')
    setForm({
      name: '',
      role_title: 'Software Engineer',
      industry: 'IT & Software',
      description: '',
      expectations: '',
      other_requirements: '',
      requirements: [
        { skill_name: 'Java', category: 'programming', required_level: 80, weight: 1.0 },
        { skill_name: 'Data Structures', category: 'technical', required_level: 85, weight: 1.0 },
        { skill_name: 'SQL', category: 'technical', required_level: 75, weight: 1.0 },
        { skill_name: 'Aptitude', category: 'aptitude', required_level: 80, weight: 1.0 },
        { skill_name: 'Communication', category: 'communication', required_level: 70, weight: 1.0 },
      ],
    })
    setShowModal(true)
  }

  const openEdit = (c) => {
    setEditingId(c.id)
    setErr('')
    setForm({
      name: c.name,
      role_title: c.role_title,
      industry: c.industry,
      description: c.description || '',
      expectations: c.expectations || '',
      other_requirements: c.other_requirements || '',
      requirements: c.requirements.length
        ? c.requirements
        : [{ skill_name: 'Java', category: 'programming', required_level: 80, weight: 1.0 }],
    })
    setShowModal(true)
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setErr('')
    try {
      const payload = {
        ...form,
        requirements: form.requirements
          .filter((r) => r.skill_name.trim())
          .map((r) => ({
            skill_name: r.skill_name.trim(),
            category: r.category,
            required_level: Number(r.required_level),
            weight: Number(r.weight || 1.0),
          })),
      }
      if (editingId) {
        await api.put(`/api/college/companies/${editingId}`, payload)
        setMsg('Company requirements updated.')
      } else {
        await api.post('/api/college/companies', payload)
        setMsg('Company added successfully.')
      }
      setShowModal(false)
      loadCompanies()
    } catch (error) {
      setErr(error.response?.data?.detail || 'Failed to save company.')
    }
  }

  const handleDelete = async (id) => {
    await api.delete(`/api/college/companies/${id}`)
    setMsg('Company removed.')
    loadCompanies()
  }

  return (
    <CollegeShell
      title="Company Placement Requirements"
      subtitle="Define target companies, required skills, and proficiency thresholds for Skill Gap Analysis"
    >
      {msg && <div className="alert alert-success">{msg}</div>}

      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 16 }}>
        <button className="btn btn-primary" onClick={openNew}>
          <Plus size={16} /> Add Company
        </button>
      </div>

      <div className="grid-2">
        {companies.map((c) => (
          <div className="card" key={c.id}>
            <div className="card-header">
              <div>
                <div className="card-title">{c.name}</div>
                <div style={{ fontSize: 12.5, color: '#64748b' }}>
                  {c.role_title} • {c.industry}
                </div>
              </div>
              <div style={{ display: 'flex', gap: 6 }}>
                <button className="btn btn-secondary btn-sm" onClick={() => openEdit(c)}>
                  <Edit3 size={14} /> Edit
                </button>
                <button className="btn btn-danger btn-sm" onClick={() => handleDelete(c.id)}>
                  <Trash2 size={14} />
                </button>
              </div>
            </div>

            {c.expectations && (
              <p style={{ fontSize: 13.5, color: '#475569', marginBottom: 12 }}>{c.expectations}</p>
            )}

            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {c.requirements.map((r) => (
                <div key={r.skill_name}>
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: 13,
                      marginBottom: 3,
                    }}
                  >
                    <span>
                      <strong>{r.skill_name}</strong>{' '}
                      <span style={{ color: '#64748b', fontSize: 11.5 }}>({r.category})</span>
                    </span>
                    <strong>{r.required_level}%</strong>
                  </div>
                  <div className="progress-track">
                    <div
                      className="progress-fill"
                      style={{ width: `${r.required_level}%`, background: '#4f46e5' }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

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
                {editingId ? 'Edit Company Requirements' : 'Add Partner Company'}
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setShowModal(false)}>
                <X size={14} />
              </button>
            </div>
            {err && <div className="alert alert-danger">{err}</div>}
            <form onSubmit={handleSave}>
              <div className="form-grid">
                <div className="form-group">
                  <label className="form-label">Company Name</label>
                  <input
                    className="form-input"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Role Title</label>
                  <input
                    className="form-input"
                    value={form.role_title}
                    onChange={(e) => setForm({ ...form, role_title: e.target.value })}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Industry</label>
                  <input
                    className="form-input"
                    value={form.industry}
                    onChange={(e) => setForm({ ...form, industry: e.target.value })}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Expectations</label>
                  <input
                    className="form-input"
                    value={form.expectations}
                    onChange={(e) => setForm({ ...form, expectations: e.target.value })}
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Required Skills &amp; Target Proficiency (%)</label>
                {form.requirements.map((req, idx) => (
                  <div
                    key={idx}
                    style={{
                      display: 'grid',
                      gridTemplateColumns: '2fr 1.2fr 1fr auto',
                      gap: 8,
                      marginBottom: 8,
                    }}
                  >
                    <input
                      className="form-input"
                      placeholder="Skill name"
                      value={req.skill_name}
                      onChange={(e) => {
                        const next = [...form.requirements]
                        next[idx] = { ...next[idx], skill_name: e.target.value }
                        setForm({ ...form, requirements: next })
                      }}
                    />
                    <select
                      className="form-select"
                      value={req.category}
                      onChange={(e) => {
                        const next = [...form.requirements]
                        next[idx] = { ...next[idx], category: e.target.value }
                        setForm({ ...form, requirements: next })
                      }}
                    >
                      <option value="technical">technical</option>
                      <option value="programming">programming</option>
                      <option value="aptitude">aptitude</option>
                      <option value="communication">communication</option>
                    </select>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      className="form-input"
                      value={req.required_level}
                      onChange={(e) => {
                        const next = [...form.requirements]
                        next[idx] = { ...next[idx], required_level: e.target.value }
                        setForm({ ...form, requirements: next })
                      }}
                    />
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() =>
                        setForm({
                          ...form,
                          requirements: form.requirements.filter((_, i) => i !== idx),
                        })
                      }
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))}
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() =>
                    setForm({
                      ...form,
                      requirements: [
                        ...form.requirements,
                        { skill_name: '', category: 'technical', required_level: 75, weight: 1.0 },
                      ],
                    })
                  }
                >
                  <Plus size={14} /> Add Skill Row
                </button>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary">
                  Save Company
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </CollegeShell>
  )
}
