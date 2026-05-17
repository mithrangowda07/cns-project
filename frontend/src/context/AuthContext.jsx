import { createContext, useContext, useEffect, useState } from 'react'
import { authAPI } from '../services/api'
import { connectSocket, disconnectSocket, waitForSocket } from '../services/socket'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [socketReady, setSocketReady] = useState(false)

  const initSocket = async (token) => {
    try {
      connectSocket(token)
      await waitForSocket(token)
      setSocketReady(true)
    } catch (err) {
      console.error('Socket connection failed:', err)
      setSocketReady(false)
    }
  }

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (!token) {
      setLoading(false)
      return
    }
    authAPI
      .validate()
      .then(async (res) => {
        setUser(res.data.user)
        await initSocket(token)
      })
      .catch(() => {
        localStorage.removeItem('token')
      })
      .finally(() => setLoading(false))
  }, [])

  const login = async (username, password) => {
    const res = await authAPI.login(username, password)
    const { access_token, user: userData } = res.data
    localStorage.setItem('token', access_token)
    setUser(userData)
    await initSocket(access_token)
    return userData
  }

  const logout = async () => {
    try {
      await authAPI.logout()
    } catch {
      /* ignore */
    }
    localStorage.removeItem('token')
    disconnectSocket()
    setUser(null)
    setSocketReady(false)
  }

  return (
    <AuthContext.Provider
      value={{ user, loading, login, logout, isAuthenticated: !!user, socketReady }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
