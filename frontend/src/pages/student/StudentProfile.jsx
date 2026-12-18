import React, { useEffect, useState } from 'react'
import { Save } from 'lucide-react'
import StudentShell from './StudentShell'
import api from '../../services/api'

export default function StudentProfile() {
  const [profile, setProfile] = useState(null)
  const [projects, setProjects] = useState('')
  const [internships, setInternships] = useState('')
  const [certifications, setCertifications] = useState('')
  const [languages, setLanguages] = useState('')
  const [techSkills, setTechSkills] = useState('')
  const [msg, setMsg] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    api.get('/api/student/profile').then((res) => {
      const p = res.data
      setProfile(p)
      setProjects((p.projects || []).join(', '))
      setInternships((p.internships || []).join(', '))
      setCertifications((p.certifications || []).join(', '))
      setLanguages((p.programming_languages || []).join(', '))
      setTechSkills((p.technical_skills || []).join(', '))
    })
  }, [])

  const splitCsv = (str) =>
    str
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)

  const handleSave = async (e) => {
    e.preventDefault()
    setMsg('')
    setSaving(true)
    try {
      const res = await api.put('/api/student/profile', {
        projects: splitCsv(projects),
        internships: splitCsv(internships),
        certifications: splitCsv(certifications),
        programming_languages: splitCsv(languages),
        technical_skills: splitCsv(techSkills),
      })
      setProfile(res.data)
      setMsg('Your portfolio details have been updated.')
    } finally {
      setSaving(false)
    }
  }

  if (!profile) {
    return (
      <StudentShell title="My Profile">
        <div className="card">Loading your profile...</div>
      </StudentShell>
    )
  }

  return (
    <StudentShell
      title="My Profile"
      subtitle="View your academic record and update authorized portfolio details"
    >
      {msg && <div className="alert alert-success">{msg}</div>}

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card section-assessment">
          <div className="card-header">
            <div className="card-title">Basic &amp; Academic Details</div>
            <span className="badge badge-info">Managed by Placement Team</span>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10, fontSize: 14 }}>
            <div>
              <strong>Student Name:</strong> {profile.full_name}
            </div>
            <div>
              <strong>Student ID:</strong> {profile.student_code}
            </div>
            <div>
              <strong>Register Number:</strong> {profile.register_number}
            </div>
            <div>
              <strong>Email:</strong> {profile.email}
            </div>
            <div>
              <strong>Department:</strong> {profile.department}
            </div>
            <div>
              <strong>Year of Study:</strong> Year {profile.year_of_study}
            </div>
            <div>
              <strong>CGPA:</strong> {profile.cgpa}
            </div>
            <div>
              <strong>Aptitude Score:</strong> {profile.aptitude_score}%
            </div>
            <div>
              <strong>Communication Score:</strong> {profile.communication_score}%
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title">Update Portfolio &amp; Skills</div>
          </div>
          <form onSubmit={handleSave}>
            <div className="form-group">
              <label className="form-label">Programming Languages (comma-separated)</label>
              <input
                className="form-input"
                value={languages}
                onChange={(e) => setLanguages(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Technical Skills (comma-separated)</label>
              <input
                className="form-input"
                value={techSkills}
                onChange={(e) => setTechSkills(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Projects (comma-separated)</label>
              <input
                className="form-input"
                value={projects}
                onChange={(e) => setProjects(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Internships (comma-separated)</label>
              <input
                className="form-input"
                value={internships}
                onChange={(e) => setInternships(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Certifications (comma-separated)</label>
              <input
                className="form-input"
                value={certifications}
                onChange={(e) => setCertifications(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              <Save size={15} />
              {saving ? 'Saving...' : 'Save Portfolio Updates'}
            </button>
          </form>
        </div>
      </div>
    </StudentShell>
  )
}
