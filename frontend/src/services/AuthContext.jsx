import React, { createContext, useContext, useState } from 'react'
import api from './api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem('skillora_user')
    return raw ? JSON.parse(raw) : null
  })
  const [token, setToken] = useState(() => localStorage.getItem('skillora_token'))

  const loginCollege = async (email, password) => {
    const res = await api.post('/api/auth/login/college', { email, password })
    localStorage.setItem('skillora_token', res.data.access_token)
    localStorage.setItem('skillora_user', JSON.stringify(res.data.user))
    setToken(res.data.access_token)
    setUser(res.data.user)
    return res.data.user
  }

  const loginStudent = async (email, password) => {
    const res = await api.post('/api/auth/login/student', { email, password })
    localStorage.setItem('skillora_token', res.data.access_token)
    localStorage.setItem('skillora_user', JSON.stringify(res.data.user))
    setToken(res.data.access_token)
    setUser(res.data.user)
    return res.data.user
  }

  const logout = async () => {
    try {
      await api.post('/api/auth/logout')
    } catch {
      // Ignore network errors during logout
    }
    localStorage.removeItem('skillora_token')
    localStorage.removeItem('skillora_user')
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, token, loginCollege, loginStudent, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
