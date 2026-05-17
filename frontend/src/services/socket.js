import { io } from 'socket.io-client'

// Use same origin in dev (Vite proxies /socket.io) or explicit URL in production
const SOCKET_URL = import.meta.env.VITE_SOCKET_URL || (import.meta.env.DEV ? '' : 'http://localhost:5000')

let socket = null
let connectPromise = null

export function connectSocket(token) {
  if (!token) return null

  if (socket) {
    socket.auth = { token }
    if (!socket.connected) {
      socket.connect()
    }
    return socket
  }

  socket = io(SOCKET_URL, {
    auth: { token },
    query: { token },
    transports: ['polling', 'websocket'],
    reconnection: true,
    reconnectionAttempts: 10,
    reconnectionDelay: 1000,
    withCredentials: true,
  })

  return socket
}

export function waitForSocket(token, timeoutMs = 8000) {
  const s = connectSocket(token)
  if (!s) return Promise.reject(new Error('No token'))

  if (s.connected) return Promise.resolve(s)

  if (connectPromise) return connectPromise

  connectPromise = new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      cleanup()
      reject(new Error('Socket connection timeout'))
    }, timeoutMs)

    const onConnect = () => {
      cleanup()
      connectPromise = null
      resolve(s)
    }

    const onError = (err) => {
      cleanup()
      connectPromise = null
      reject(err || new Error('Socket connection failed'))
    }

    const cleanup = () => {
      clearTimeout(timer)
      s.off('connect', onConnect)
      s.off('connect_error', onError)
    }

    s.on('connect', onConnect)
    s.on('connect_error', onError)
  })

  return connectPromise
}

export function disconnectSocket() {
  if (socket) {
    socket.disconnect()
    socket = null
  }
  connectPromise = null
}

export function getSocket() {
  return socket
}

export function isSocketConnected() {
  return Boolean(socket?.connected)
}
