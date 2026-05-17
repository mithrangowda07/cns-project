import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Navbar({ algorithm, networkScore }) {
  const { user, logout } = useAuth()
  const location = useLocation()
  const isPoor = networkScore >= 60

  return (
    <nav className="glass border-b border-slate-800 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
      <div className="flex items-center gap-4">
        <h1 className="text-lg font-semibold bg-gradient-to-r from-blue-400 to-emerald-400 bg-clip-text text-transparent">
          Adaptive Crypto System
        </h1>
        <div className="hidden sm:flex gap-2">
          <Link
            to="/chat"
            className={`px-3 py-1 rounded-lg text-sm ${
              location.pathname === '/chat' ? 'bg-blue-600/30 text-blue-300' : 'text-slate-400 hover:text-white'
            }`}
          >
            Communication
          </Link>
          <Link
            to="/analytics"
            className={`px-3 py-1 rounded-lg text-sm ${
              location.pathname === '/analytics' ? 'bg-blue-600/30 text-blue-300' : 'text-slate-400 hover:text-white'
            }`}
          >
            Analytics
          </Link>
        </div>
      </div>

      <div className="flex items-center gap-3 flex-wrap">
        <span className="text-sm text-slate-400">
          Logged in: <span className="text-emerald-400 font-mono">{user?.username}</span>
        </span>
        <span
          className={`px-3 py-1 rounded-full text-xs font-mono font-medium ${
            isPoor ? 'bg-red-500/20 text-red-400 border border-red-500/30' : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
          }`}
        >
          {algorithm || 'AES'}
        </span>
        <button
          onClick={logout}
          className="px-4 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm transition"
        >
          Logout
        </button>
      </div>
    </nav>
  )
}
