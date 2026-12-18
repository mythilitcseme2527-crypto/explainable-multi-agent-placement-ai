import React, { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, FileUp, UploadCloud } from 'lucide-react'
import CollegeShell from './CollegeShell'
import api from '../../services/api'

export default function CollegeUploadReport() {
  const [companies, setCompanies] = useState([])
  const [file, setFile] = useState(null)

  // Structured Assessment + Placement Requirements Form
  const [assessmentName, setAssessmentName] = useState('')
  const [assessmentDate, setAssessmentDate] = useState(new Date().toISOString().slice(0, 10))
  const [topicsCovered, setTopicsCovered] = useState('Arrays, Strings, Java, Problem Solving')
  const [maxMarks, setMaxMarks] = useState(40)
  const [externalPlatform, setExternalPlatform] = useState('HackerRank')
  const [description, setDescription] = useState('')

  const [companyId, setCompanyId] = useState('')
  const [customCompanyName, setCustomCompanyName] = useState('')
  const [reqTechSkills, setReqTechSkills] = useState('Arrays:80, Strings:75, Problem Solving:80')
  const [reqLangs, setReqLangs] = useState('Java:80')
  const [reqAptitude, setReqAptitude] = useState(75)
  const [reqComm, setReqComm] = useState(70)
  const [expectations, setExpectations] = useState('')
  const [otherReqs, setOtherReqs] = useState('')

  const [preview, setPreview] = useState(null)
  const [rows, setRows] = useState([])
  const [confirmResult, setConfirmResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    api.get('/api/college/companies').then((res) => setCompanies(res.data))
  }, [])

  const parseSkillLevels = (str, category) =>
    str
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
      .map((pair) => {
        const [name, lvl] = pair.split(':').map((x) => x.trim())
        return {
          skill_name: name,
          category,
          required_level: Number(lvl) || 75,
          weight: 1.0,
        }
      })

  const handlePreview = async (e) => {
    e.preventDefault()
    setError('')
    setConfirmResult(null)
    if (!file) {
      setError('Please select a CSV or Excel (.xlsx/.xls) test report file.')
      return
    }
    setLoading(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('assessment_name', assessmentName)
      fd.append('assessment_date', assessmentDate)
      fd.append('max_marks', String(maxMarks))
      fd.append('topics_covered', topicsCovered)

      const res = await api.post('/api/reports/preview', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setPreview(res.data)
      setRows(res.data.rows)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to validate uploaded report.')
    } finally {
      setLoading(false)
    }
  }

  const updateRowField = (idx, field, val) => {
    setRows((prev) =>
      prev.map((r) => (r.row_index === idx ? { ...r, [field]: val } : r))
    )
  }

  const handleConfirm = async () => {
    setError('')
    setLoading(true)
    try {
      const payload = {
        preview_token: preview.preview_token,
        assessment_name: assessmentName,
        assessment_date: assessmentDate,
        topics_covered: topicsCovered
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
        max_marks: Number(maxMarks),
        description,
        external_platform: externalPlatform,
        company_id: companyId ? Number(companyId) : null,
        custom_company_name: customCompanyName || null,
        required_technical_skills: parseSkillLevels(reqTechSkills, 'technical'),
        required_programming_languages: parseSkillLevels(reqLangs, 'programming'),
        required_aptitude_level: Number(reqAptitude),
        required_communication_level: Number(reqComm),
        company_expectations: expectations || null,
        other_requirements: otherReqs || null,
        rows: rows.map((r) => ({
          row_index: r.row_index,
          register_number: r.register_number,
          student_name: r.student_name,
          obtained_marks:
            r.obtained_marks === '' || r.obtained_marks === null
              ? null
              : Number(r.obtained_marks),
          max_marks: Number(r.max_marks || maxMarks),
          topic_marks: r.topic_marks || {},
          include: Boolean(r.include),
        })),
      }
      const res = await api.post('/api/reports/confirm', payload)
      setConfirmResult(res.data)
      setPreview(null)
      setRows([])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to confirm report import.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <CollegeShell
      title="Test Report Upload & Placement Requirements"
      subtitle="Upload CSV/Excel external test reports, validate records, and run the 5-Agent Analysis Pipeline"
    >
      {error && <div className="alert alert-danger">{error}</div>}

      {confirmResult && (
        <div className="card" style={{ marginBottom: 20, borderColor: '#a7f3d0' }}>
          <div className="alert alert-success" style={{ marginBottom: 14 }}>
            <CheckCircle2 size={16} style={{ verticalAlign: 'middle', marginRight: 6 }} />
            <strong>Import Confirmed:</strong> {confirmResult.processed_count} student records
            analyzed for <strong>{confirmResult.assessment_name}</strong> ({confirmResult.assessment_date}).
            {confirmResult.skipped_count > 0 && ` (${confirmResult.skipped_count} skipped)`}
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Reg. No</th>
                  <th>Student</th>
                  <th>Marks</th>
                  <th>Cosine Sim</th>
                  <th>Generated Two-Line Personalized Feedback</th>
                </tr>
              </thead>
              <tbody>
                {confirmResult.processed_results.map((r) => (
                  <tr key={r.student_id}>
                    <td>{r.register_number}</td>
                    <td>{r.full_name}</td>
                    <td>
                      {r.obtained_marks}/{r.max_marks} ({r.percentage}%)
                    </td>
                    <td>{r.cosine_similarity}</td>
                    <td>
                      <div className="feedback-box">
                        <div className="feedback-line">{r.feedback_line_1}</div>
                        <div className="feedback-line">{r.feedback_line_2}</div>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <form onSubmit={handlePreview} className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div className="card-title">Step 1: Assessment &amp; Placement Requirements Details</div>
        </div>

        <div className="form-grid">
          <div className="form-group">
            <label className="form-label">Assessment Name</label>
            <input
              className="form-input"
              value={assessmentName}
              onChange={(e) => setAssessmentName(e.target.value)}
              placeholder="e.g. Day 2 Assessment - Java & DSA"
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Assessment Date</label>
            <input
              type="date"
              className="form-input"
              value={assessmentDate}
              onChange={(e) => setAssessmentDate(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Topics Covered (comma-separated)</label>
            <input
              className="form-input"
              value={topicsCovered}
              onChange={(e) => setTopicsCovered(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Maximum Marks</label>
            <input
              type="number"
              className="form-input"
              value={maxMarks}
              onChange={(e) => setMaxMarks(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">External Test Platform (Optional)</label>
            <input
              className="form-input"
              value={externalPlatform}
              onChange={(e) => setExternalPlatform(e.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Target Company (Optional)</label>
            <select
              className="form-select"
              value={companyId}
              onChange={(e) => setCompanyId(e.target.value)}
            >
              <option value="">-- Custom / General Requirements --</option>
              {companies.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.role_title})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="form-group">
          <label className="form-label">Assessment Description</label>
          <textarea
            className="form-textarea"
            rows="2"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe assessment scope..."
          />
        </div>

        <hr style={{ border: 'none', borderTop: '1px solid #e2e8f0', margin: '16px 0' }} />
        <h4 style={{ fontSize: 14, marginBottom: 12 }}>
          Placement Requirement Criteria (Used by Skill-Gap &amp; Recommendation Agents)
        </h4>

        <div className="form-grid">
          <div className="form-group">
            <label className="form-label">Custom Company Name (if not selected above)</label>
            <input
              className="form-input"
              value={customCompanyName}
              onChange={(e) => setCustomCompanyName(e.target.value)}
              placeholder="Optional override company name"
            />
          </div>
          <div className="form-group">
            <label className="form-label">Required Programming Languages (Skill:Level%)</label>
            <input
              className="form-input"
              value={reqLangs}
              onChange={(e) => setReqLangs(e.target.value)}
              placeholder="Java:80, Python:75"
            />
          </div>
          <div className="form-group">
            <label className="form-label">Required Technical Skills (Skill:Level%)</label>
            <input
              className="form-input"
              value={reqTechSkills}
              onChange={(e) => setReqTechSkills(e.target.value)}
              placeholder="Arrays:80, Strings:75, SQL:70"
            />
          </div>
          <div className="form-grid">
            <div className="form-group">
              <label className="form-label">Required Aptitude (%)</label>
              <input
                type="number"
                min="0"
                max="100"
                className="form-input"
                value={reqAptitude}
                onChange={(e) => setReqAptitude(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Required Communication (%)</label>
              <input
                type="number"
                min="0"
                max="100"
                className="form-input"
                value={reqComm}
                onChange={(e) => setReqComm(e.target.value)}
              />
            </div>
          </div>
          <div className="form-group">
            <label className="form-label">Company-Specific Expectations</label>
            <input
              className="form-input"
              value={expectations}
              onChange={(e) => setExpectations(e.target.value)}
              placeholder="e.g. Clean modular code and edge-case handling"
            />
          </div>
          <div className="form-group">
            <label className="form-label">Other Requirements</label>
            <input
              className="form-input"
              value={otherReqs}
              onChange={(e) => setOtherReqs(e.target.value)}
              placeholder="e.g. Time complexity awareness"
            />
          </div>
        </div>

        <hr style={{ border: 'none', borderTop: '1px solid #e2e8f0', margin: '16px 0' }} />

        <div className="form-group">
          <label className="form-label">Upload Test Report (CSV or Excel .xlsx / .xls)</label>
          <input
            type="file"
            accept=".csv,.xlsx,.xls"
            className="form-input"
            onChange={(e) => setFile(e.target.files[0] || null)}
            required
          />
          <div style={{ fontSize: 12, color: '#64748b' }}>
            Sample files are available in <code>dataset/samples/</code> (both topic-wise CSV/Excel and overall-only CSV).
          </div>
        </div>

        <button type="submit" className="btn btn-primary" disabled={loading}>
          <UploadCloud size={16} />
          {loading ? 'Validating File...' : 'Validate & Preview Report'}
        </button>
      </form>

      {preview && (
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Step 2: Preview &amp; Correct Records ({preview.filename})</div>
              <div style={{ fontSize: 12.5, color: '#64748b' }}>
                Total: {preview.total_rows} | Valid: {preview.valid_rows} | Invalid:{' '}
                {preview.invalid_rows} | Duplicates: {preview.duplicate_rows} | Topic Breakdown:{' '}
                {preview.has_topic_breakdown ? 'Detected' : 'Overall Score Only'}
              </div>
            </div>
            <button
              className="btn btn-indigo"
              onClick={handleConfirm}
              disabled={loading || rows.filter((r) => r.include).length === 0}
            >
              <FileUp size={16} />
              {loading ? 'Running 5-Agent Analysis...' : 'Confirm Import & Generate Feedback'}
            </button>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Include</th>
                  <th>Row</th>
                  <th>Register No / ID</th>
                  <th>Student</th>
                  <th>Obtained Marks</th>
                  <th>Max</th>
                  <th>Status / Validation</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.row_index}>
                    <td>
                      <input
                        type="checkbox"
                        checked={!!r.include}
                        onChange={(e) => updateRowField(r.row_index, 'include', e.target.checked)}
                      />
                    </td>
                    <td>{r.row_index}</td>
                    <td>
                      <input
                        className="form-input"
                        style={{ width: 120, padding: '4px 8px' }}
                        value={r.register_number}
                        onChange={(e) =>
                          updateRowField(r.row_index, 'register_number', e.target.value)
                        }
                      />
                    </td>
                    <td>{r.student_name || 'Unmatched'}</td>
                    <td>
                      <input
                        type="number"
                        step="0.5"
                        className="form-input"
                        style={{ width: 95, padding: '4px 8px' }}
                        value={r.obtained_marks ?? ''}
                        onChange={(e) =>
                          updateRowField(r.row_index, 'obtained_marks', e.target.value)
                        }
                      />
                    </td>
                    <td>{r.max_marks}</td>
                    <td>
                      {r.status === 'valid' ? (
                        <span className="badge badge-success">Valid</span>
                      ) : (
                        <div>
                          <span className="badge badge-warning">
                            <AlertTriangle size={12} /> {r.status}
                          </span>
                          {r.errors.map((err, i) => (
                            <div key={i} style={{ fontSize: 11.5, color: '#dc2626', marginTop: 3 }}>
                              {err}
                            </div>
                          ))}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </CollegeShell>
  )
}
