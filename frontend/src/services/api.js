import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:5000'

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export const authAPI = {
  login: (username, password) => api.post('/api/auth/login', { username, password }),
  logout: () => api.post('/api/auth/logout'),
  validate: () => api.get('/api/auth/validate'),
}

export const messageAPI = {
  fetchMessages: () => api.get('/api/messages/'),
  sendMessage: (message) => api.post('/api/messages/send', { message }),
  uploadFile: (formData) =>
    api.post('/api/messages/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  listFiles: () => api.get('/api/messages/files'),
}

export const networkAPI = {
  getCurrent: () => api.get('/api/network/current'),
  update: (data) => api.post('/api/network/update', data),
  getLogs: () => api.get('/api/network/logs'),
}

export const analyticsAPI = {
  getSummary: () => api.get('/api/analytics/summary'),
  getGraphs: () => api.get('/api/analytics/graphs'),
  getSwitchingLogs: () => api.get('/api/analytics/switching-logs'),
  getPerformance: () => api.get('/api/analytics/performance'),
}

export default api
