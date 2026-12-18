import React, { useEffect, useState } from 'react'
import { Play, Upload } from 'lucide-react'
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

export default function CollegeModelEvaluation() {
  const [evalData, setEvalData] = useState(null)
  const [selectedModelKey, setSelectedModelKey] = useState('proposed_multi_agent_rf')
  const [csvFile, setCsvFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const loadEval = () => {
    api.get('/api/research/evaluation').then((res) => setEvalData(res.data))
  }

  useEffect(() => {
    loadEval()
  }, [])

  const runTraining = async (useSynthetic) => {
    setError('')
    setLoading(true)
    try {
      const fd = new FormData()
      fd.append('use_synthetic_demo', String(useSynthetic))
      fd.append('random_seed', '42')
      if (!useSynthetic && csvFile) {
        fd.append('dataset_file', csvFile)
      }
      const res = await api.post('/api/research/train', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setEvalData(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Model training failed.')
    } finally {
      setLoading(false)
    }
  }

  const selectedModel = evalData?.models?.find((m) => m.model_key === selectedModelKey)

  return (
    <CollegeShell
      title="Research Evaluation & Model Comparison"
      subtitle="80/20 Stratified Split Comparison: Traditional ML Baselines vs Proposed Explainable Multi-Agent AI Framework"
    >
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header" style={{ flexWrap: 'wrap' }}>
          <div>
            <div className="card-title">Model Training &amp; Reproducibility Controls</div>
            <div style={{ fontSize: 12.5, color: '#64748b' }}>
              Fixed seed: 42 | Train: 80% | Test: 20% | Preprocessing fitted strictly on training split
            </div>
          </div>
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
            <button
              className="btn btn-primary"
              disabled={loading}
              onClick={() => runTraining(true)}
            >
              <Play size={15} />
              {loading ? 'Training...' : 'Train on Synthetic Demo Dataset'}
            </button>
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setCsvFile(e.target.files[0] || null)}
              style={{ fontSize: 12.5 }}
            />
            <button
              className="btn btn-secondary"
              disabled={loading || !csvFile}
              onClick={() => runTraining(false)}
            >
              <Upload size={15} /> Evaluate Custom Labeled CSV
            </button>
          </div>
        </div>

        {evalData?.status === 'pending' && (
          <div className="alert alert-warning" style={{ marginBottom: 0 }}>
            {evalData.message}
          </div>
        )}

        {evalData?.status === 'trained' && (
          <div
            className={`alert ${evalData.is_synthetic_demo ? 'alert-warning' : 'alert-info'}`}
            style={{ marginBottom: 0 }}
          >
            <strong>Dataset:</strong> {evalData.dataset_name} ({evalData.split_protocol.total_samples}{' '}
            samples: {evalData.split_protocol.train_samples} train / {evalData.split_protocol.test_samples}{' '}
            test) — <strong>{evalData.dataset_disclaimer}</strong>
          </div>
        )}
      </div>

      {evalData?.status === 'trained' && (
        <>
          {/* Comparison Chart */}
          <div className="grid-2" style={{ marginBottom: 20 }}>
            <div className="card">
              <div className="card-header">
                <div className="card-title">Model Accuracy &amp; Macro-F1 Comparison</div>
              </div>
              <div style={{ width: '100%', height: 290 }}>
                <ResponsiveContainer>
                  <BarChart
                    data={evalData.models.map((m) => ({
                      name: m.model_name.replace('Proposed Explainable Multi-Agent AI Framework', 'Proposed Multi-Agent'),
                      Accuracy: Number((m.accuracy * 100).toFixed(2)),
                      MacroF1: Number((m.macro_f1 * 100).toFixed(2)),
                      WeightedF1: Number((m.weighted_f1 * 100).toFixed(2)),
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" fontSize={11} />
                    <YAxis domain={[0, 100]} fontSize={12} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Accuracy" fill="#2563eb" />
                    <Bar dataKey="MacroF1" name="Macro F1 (%)" fill="#4f46e5" />
                    <Bar dataKey="WeightedF1" name="Weighted F1 (%)" fill="#06b6d4" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <div className="card-title">Global Random Forest Feature Importances</div>
              </div>
              <div style={{ width: '100%', height: 290 }}>
                <ResponsiveContainer>
                  <BarChart
                    layout="vertical"
                    data={(evalData.global_feature_importances || []).slice(0, 8)}
                    margin={{ left: 40 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" fontSize={11} />
                    <YAxis type="category" dataKey="feature" width={140} fontSize={11} />
                    <Tooltip />
                    <Bar dataKey="importance" name="Importance" fill="#06b6d4" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Results Table */}
          <div className="card" style={{ marginBottom: 20 }}>
            <div className="card-header">
              <div className="card-title">Evaluation Metrics Table</div>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Features</th>
                    <th>Accuracy</th>
                    <th>Macro Precision</th>
                    <th>Macro Recall</th>
                    <th>Macro F1</th>
                    <th>Weighted F1</th>
                  </tr>
                </thead>
                <tbody>
                  {evalData.models.map((m) => (
                    <tr
                      key={m.model_key}
                      onClick={() => setSelectedModelKey(m.model_key)}
                      style={{
                        cursor: 'pointer',
                        background: m.model_key === selectedModelKey ? '#eff6ff' : undefined,
                      }}
                    >
                      <td>
                        <strong>{m.model_name}</strong>
                        <div style={{ fontSize: 11.5, color: '#64748b' }}>{m.note}</div>
                      </td>
                      <td>{m.feature_count}</td>
                      <td>{(m.accuracy * 100).toFixed(2)}%</td>
                      <td>{(m.macro_precision * 100).toFixed(2)}%</td>
                      <td>{(m.macro_recall * 100).toFixed(2)}%</td>
                      <td>{(m.macro_f1 * 100).toFixed(2)}%</td>
                      <td>{(m.weighted_f1 * 100).toFixed(2)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Confusion Matrix & Classification Report */}
          {selectedModel && (
            <div className="grid-2">
              <div className="card">
                <div className="card-header">
                  <div className="card-title">Confusion Matrix – {selectedModel.model_name}</div>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Actual \ Predicted</th>
                        {selectedModel.confusion_matrix.labels.map((lbl) => (
                          <th key={lbl}>{lbl}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {selectedModel.confusion_matrix.matrix.map((row, idx) => (
                        <tr key={idx}>
                          <td>
                            <strong>{selectedModel.confusion_matrix.labels[idx]}</strong>
                          </td>
                          {row.map((val, cidx) => (
                            <td key={cidx} style={{ fontWeight: idx === cidx ? 700 : 400 }}>
                              {val}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="card">
                <div className="card-header">
                  <div className="card-title">Per-Class Report – {selectedModel.model_name}</div>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Class</th>
                        <th>Precision</th>
                        <th>Recall</th>
                        <th>F1-Score</th>
                        <th>Support</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedModel.confusion_matrix.labels.map((cls) => {
                        const row = selectedModel.classification_report[cls] || {}
                        return (
                          <tr key={cls}>
                            <td>
                              <strong>{cls}</strong>
                            </td>
                            <td>{((row.precision || 0) * 100).toFixed(1)}%</td>
                            <td>{((row.recall || 0) * 100).toFixed(1)}%</td>
                            <td>{((row['f1-score'] || 0) * 100).toFixed(1)}%</td>
                            <td>{row.support || 0}</td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </CollegeShell>
  )
}
