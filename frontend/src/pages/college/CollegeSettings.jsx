import React, { useEffect, useState } from 'react'
import { Upload } from 'lucide-react'
import CollegeShell from './CollegeShell'
import api from '../../services/api'

export default function CollegeSettings() {
  const [info, setInfo] = useState(null)
  const [logs, setLogs] = useState([])
  const [datasetFile, setDatasetFile] = useState(null)
  const [importMsg, setImportMsg] = useState('')
  const [importErr, setImportErr] = useState('')
  const [importing, setImporting] = useState(false)

  const loadSettings = () => {
    Promise.all([api.get('/api/college/settings'), api.get('/api/college/agent-logs')]).then(
      ([sRes, lRes]) => {
        setInfo(sRes.data)
        setLogs(lRes.data)
      }
    )
  }

  useEffect(() => {
    loadSettings()
  }, [])

  const handleImportDemo = async (e) => {
    e.preventDefault()
    setImportMsg('')
    setImportErr('')
    if (!datasetFile) return
    setImporting(true)
    try {
      const fd = new FormData()
      fd.append('file', datasetFile)
      const res = await api.post('/api/college/import-demo-students', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setImportMsg(
        `Imported ${res.data.imported_count} demo student records with Tamil names and @gmail.com demo emails.`
      )
      setDatasetFile(null)
      loadSettings()
    } catch (err) {
      setImportErr(err.response?.data?.detail || 'Dataset import failed.')
    } finally {
      setImporting(false)
    }
  }

  return (
    <CollegeShell
      title="Settings & Dataset Import"
      subtitle="Placement team profile, demo dataset importer, database metrics, and agent execution logs"
    >
      {info && (
        <div className="grid-2" style={{ marginBottom: 20 }}>
          <div className="card">
            <div className="card-header">
              <div className="card-title">Placement Officer Profile</div>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: 14 }}>
              <div>
                <strong>Name:</strong> {info.profile.full_name}
              </div>
              <div>
                <strong>Email:</strong> {info.profile.email}
              </div>
              <div>
                <strong>Designation:</strong> {info.profile.designation}
              </div>
              <div>
                <strong>Department:</strong> {info.profile.department}
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <div className="card-title">Database Records</div>
            </div>
            <div className="grid-3">
              {Object.entries(info.database_stats).map(([k, v]) => (
                <div key={k} style={{ padding: 10, background: '#f8fafc', borderRadius: 8 }}>
                  <div style={{ fontSize: 12, color: '#64748b', textTransform: 'capitalize' }}>
                    {k.replace('_', ' ')}
                  </div>
                  <div style={{ fontSize: 20, fontWeight: 700 }}>{v}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Header-Driven Demo Dataset Importer */}
      <div className="card section-assessment" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div>
            <div className="card-title">Import Labeled Demo Student Dataset (CSV / Excel)</div>
            <div style={{ fontSize: 12.5, color: '#475569' }}>
              Upload the student placement dataset with its original column headers to create Tamil-named demo accounts while preserving all original attributes.
            </div>
          </div>
        </div>
        {importMsg && <div className="alert alert-success">{importMsg}</div>}
        {importErr && <div className="alert alert-danger">{importErr}</div>}
        <form
          onSubmit={handleImportDemo}
          style={{ display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}
        >
          <input
            type="file"
            accept=".csv,.xlsx,.xls"
            className="form-input"
            style={{ maxWidth: 360 }}
            onChange={(e) => setDatasetFile(e.target.files[0] || null)}
          />
          <button type="submit" className="btn btn-primary" disabled={importing || !datasetFile}>
            <Upload size={15} />
            {importing ? 'Importing...' : 'Import Demo Students'}
          </button>
        </form>
      </div>

      <div className="card">
        <div className="card-header">
          <div className="card-title">Multi-Agent Execution Logs (Traceable Sequence)</div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Trace ID</th>
                <th>Step</th>
                <th>Agent</th>
                <th>Student ID</th>
                <th>Status</th>
                <th>Duration</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <td>
                    <code>{l.trace_id}</code>
                  </td>
                  <td>{l.step_order}</td>
                  <td>
                    <strong>{l.agent_name}</strong>
                  </td>
                  <td>{l.student_id || '-'}</td>
                  <td>
                    <span
                      className={`badge ${l.status === 'completed' ? 'badge-success' : 'badge-danger'}`}
                    >
                      {l.status}
                    </span>
                  </td>
                  <td>{l.duration_ms ? `${l.duration_ms} ms` : '-'}</td>
                  <td>{new Date(l.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </CollegeShell>
  )
}
