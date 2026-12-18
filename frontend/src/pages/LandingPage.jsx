import React from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BarChart3,
  Bot,
  Building2,
  CheckCircle2,
  FileSpreadsheet,
  GraduationCap,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react'
import SkilloraLogo from '../components/SkilloraLogo'

export default function LandingPage() {
  return (
    <div style={{ minHeight: '100vh', background: '#f8fafc', color: '#0f172a' }}>
      {/* Navbar */}
      <header
        style={{
          background: '#ffffff',
          borderBottom: '1px solid #e2e8f0',
          padding: '16px 32px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 16,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <SkilloraLogo size={42} />
          <div>
            <div style={{ fontSize: 20, fontWeight: 800, letterSpacing: '-0.02em' }}>Skillora</div>
            <div style={{ fontSize: 12, color: '#64748b' }}>
              Discover Skills. Bridge Gaps. Achieve Placements.
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 12 }}>
          <Link to="/login/college" className="btn btn-secondary">
            <Building2 size={16} />
            College Placement Login
          </Link>
          <Link to="/login/student" className="btn btn-primary">
            <GraduationCap size={16} />
            Student Login
          </Link>
        </div>
      </header>

      {/* Hero */}
      <section
        style={{
          maxWidth: 1200,
          margin: '0 auto',
          padding: '64px 24px 48px',
          textAlign: 'center',
        }}
      >
        <span className="badge badge-info" style={{ marginBottom: 16 }}>
          Explainable Multi-Agent AI Placement Monitoring Platform
        </span>
        <h1
          style={{
            fontSize: 'clamp(28px, 4vw, 44px)',
            fontWeight: 800,
            lineHeight: 1.15,
            letterSpacing: '-0.03em',
            maxWidth: 920,
            margin: '0 auto 18px',
          }}
        >
          Continuous Placement Readiness &amp; Skill Gap Analysis with Explainable Multi-Agent AI
        </h1>
        <p
          style={{
            fontSize: 17,
            color: '#475569',
            maxWidth: 780,
            margin: '0 auto 32px',
          }}
        >
          Skillora ingests external assessment reports (CSV &amp; Excel), preserves every student&apos;s
          daily progress without overwriting history, computes company-specific skill gaps, and
          generates two-line personalized feedback powered by a 5-agent explainable AI pipeline.
        </p>

        <div style={{ display: 'flex', justifyContent: 'center', gap: 14, flexWrap: 'wrap' }}>
          <Link to="/login/college" className="btn btn-primary" style={{ padding: '12px 24px' }}>
            College Placement Team Portal
            <ArrowRight size={16} />
          </Link>
          <Link to="/login/student" className="btn btn-indigo" style={{ padding: '12px 24px' }}>
            Student Progress Portal
            <ArrowRight size={16} />
          </Link>
        </div>
      </section>

      {/* Core Capabilities */}
      <section style={{ maxWidth: 1200, margin: '0 auto', padding: '16px 24px 64px' }}>
        <div className="grid-3">
          <div className="card">
            <div className="stat-icon" style={{ marginBottom: 14 }}>
              <FileSpreadsheet size={20} />
            </div>
            <h3 style={{ fontSize: 17, fontWeight: 700, marginBottom: 8 }}>
              External Test Report Ingestion
            </h3>
            <p style={{ fontSize: 14, color: '#475569' }}>
              Upload CSV &amp; Excel reports from external coding/aptitude platforms with row-level
              validation, duplicate protection, preview correction, and company requirement mapping.
            </p>
          </div>

          <div className="card">
            <div className="stat-icon" style={{ marginBottom: 14, background: '#eef2ff', color: '#4f46e5' }}>
              <Bot size={20} />
            </div>
            <h3 style={{ fontSize: 17, fontWeight: 700, marginBottom: 8 }}>
              5-Agent Explainable Framework
            </h3>
            <p style={{ fontSize: 14, color: '#475569' }}>
              Profile, Skill-Gap (Cosine Similarity), Readiness (Random Forest + SHAP/LIME),
              Recommendation (Two-Line Feedback), and Orchestrator agents work in a traceable sequence.
            </p>
          </div>

          <div className="card">
            <div className="stat-icon" style={{ marginBottom: 14, background: '#ecfeff', color: '#0891b2' }}>
              <TrendingUp size={20} />
            </div>
            <h3 style={{ fontSize: 17, fontWeight: 700, marginBottom: 8 }}>
              Permanent Daily Progress History
            </h3>
            <p style={{ fontSize: 14, color: '#475569' }}>
              Every daily assessment mark, topic score, and two-line feedback record is stored
              permanently so students and placement officers can track real day-by-day growth.
            </p>
          </div>

          <div className="card">
            <div className="stat-icon" style={{ marginBottom: 14 }}>
              <CheckCircle2 size={20} />
            </div>
            <h3 style={{ fontSize: 17, fontWeight: 700, marginBottom: 8 }}>
              Two-Line Personalized Feedback
            </h3>
            <p style={{ fontSize: 14, color: '#475569' }}>
              Actionable, data-grounded two-line feedback referencing actual scores, topics,
              company expectations, and historical trends—without generic phrases or readiness labels.
            </p>
          </div>

          <div className="card">
            <div className="stat-icon" style={{ marginBottom: 14, background: '#eef2ff', color: '#4f46e5' }}>
              <BarChart3 size={20} />
            </div>
            <h3 style={{ fontSize: 17, fontWeight: 700, marginBottom: 8 }}>
              Research Model Evaluation
            </h3>
            <p style={{ fontSize: 14, color: '#475569' }}>
              Compare Decision Tree, Naive Bayes, Logistic Regression, Random Forest, and the
              Proposed Multi-Agent Framework on an identical 80/20 stratified split.
            </p>
          </div>

          <div className="card">
            <div className="stat-icon" style={{ marginBottom: 14, background: '#ecfdf5', color: '#059669' }}>
              <ShieldCheck size={20} />
            </div>
            <h3 style={{ fontSize: 17, fontWeight: 700, marginBottom: 8 }}>
              Strict Role &amp; Student Privacy
            </h3>
            <p style={{ fontSize: 14, color: '#475569' }}>
              College placement officers manage credentials and reports; each student can only view
              their own marks, feedback, progress charts, and skill gap reports.
            </p>
          </div>
        </div>
      </section>
    </div>
  )
}
