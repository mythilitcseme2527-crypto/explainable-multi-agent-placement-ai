import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './services/AuthContext'

import LandingPage from './pages/LandingPage'
import CollegeLoginPage from './pages/CollegeLoginPage'
import StudentLoginPage from './pages/StudentLoginPage'

import CollegeDashboard from './pages/college/CollegeDashboard'
import CollegeStudents from './pages/college/CollegeStudents'
import CollegeStudentDetail from './pages/college/CollegeStudentDetail'
import CollegeAssessments from './pages/college/CollegeAssessments'
import CollegeUploadReport from './pages/college/CollegeUploadReport'
import CollegeCompanies from './pages/college/CollegeCompanies'
import CollegeSkillGap from './pages/college/CollegeSkillGap'
import CollegeProgress from './pages/college/CollegeProgress'
import CollegeModelEvaluation from './pages/college/CollegeModelEvaluation'
import CollegeSettings from './pages/college/CollegeSettings'

import StudentDashboard from './pages/student/StudentDashboard'
import StudentAssessments from './pages/student/StudentAssessments'
import StudentProgress from './pages/student/StudentProgress'
import StudentCompanyRequirements from './pages/student/StudentCompanyRequirements'
import StudentProfile from './pages/student/StudentProfile'

function ProtectedRoute({ role, children }) {
  const { user, token } = useAuth()
  if (!token || !user) {
    return <Navigate to={role === 'placement_team' ? '/login/college' : '/login/student'} replace />
  }
  if (user.role !== role) {
    return <Navigate to={user.role === 'placement_team' ? '/college' : '/student'} replace />
  }
  return children
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login/college" element={<CollegeLoginPage />} />
          <Route path="/login/student" element={<StudentLoginPage />} />

          {/* College Placement Team Portal */}
          <Route
            path="/college"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/students"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeStudents />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/students/:studentId"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeStudentDetail />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/assessments"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeAssessments />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/upload"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeUploadReport />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/companies"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeCompanies />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/skill-gap"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeSkillGap />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/progress"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeProgress />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/evaluation"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeModelEvaluation />
              </ProtectedRoute>
            }
          />
          <Route
            path="/college/settings"
            element={
              <ProtectedRoute role="placement_team">
                <CollegeSettings />
              </ProtectedRoute>
            }
          />

          {/* Student Portal */}
          <Route
            path="/student"
            element={
              <ProtectedRoute role="student">
                <StudentDashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/assessments"
            element={
              <ProtectedRoute role="student">
                <StudentAssessments />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/progress"
            element={
              <ProtectedRoute role="student">
                <StudentProgress />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/companies"
            element={
              <ProtectedRoute role="student">
                <StudentCompanyRequirements />
              </ProtectedRoute>
            }
          />
          <Route
            path="/student/profile"
            element={
              <ProtectedRoute role="student">
                <StudentProfile />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
