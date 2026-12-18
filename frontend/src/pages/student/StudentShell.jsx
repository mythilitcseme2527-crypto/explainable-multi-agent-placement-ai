import React from 'react'
import { Building2, ClipboardList, LayoutDashboard, TrendingUp, User } from 'lucide-react'
import Layout from '../../components/Layout'

const STUDENT_NAV = [
  { to: '/student', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/student/assessments', label: 'My Assessments', icon: ClipboardList },
  { to: '/student/progress', label: 'My Progress', icon: TrendingUp },
  { to: '/student/companies', label: 'Company Skill Requirements', icon: Building2 },
  { to: '/student/profile', label: 'My Profile', icon: User },
]

export default function StudentShell({ title, subtitle, children }) {
  return (
    <Layout title={title} subtitle={subtitle} navItems={STUDENT_NAV}>
      {children}
    </Layout>
  )
}
