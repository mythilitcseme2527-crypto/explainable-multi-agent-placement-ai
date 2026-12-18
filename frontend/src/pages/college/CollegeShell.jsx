import React from 'react'
import {
  BarChart3,
  Building2,
  ClipboardList,
  FileUp,
  LayoutDashboard,
  Settings,
  Target,
  TrendingUp,
  Users,
} from 'lucide-react'
import Layout from '../../components/Layout'

const COLLEGE_NAV = [
  { to: '/college', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/college/students', label: 'Student Management', icon: Users },
  { to: '/college/assessments', label: 'Assessments', icon: ClipboardList },
  { to: '/college/upload', label: 'Upload Test Reports', icon: FileUp },
  { to: '/college/companies', label: 'Company Management', icon: Building2 },
  { to: '/college/skill-gap', label: 'Skill Gap Analysis', icon: Target },
  { to: '/college/progress', label: 'Student Progress', icon: TrendingUp },
  { to: '/college/evaluation', label: 'Model Evaluation', icon: BarChart3 },
  { to: '/college/settings', label: 'Settings', icon: Settings },
]

export default function CollegeShell({ title, subtitle, children }) {
  return (
    <Layout title={title} subtitle={subtitle} navItems={COLLEGE_NAV}>
      {children}
    </Layout>
  )
}
