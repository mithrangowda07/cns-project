import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  Cell,
} from 'recharts'
import { motion } from 'framer-motion'
import { analyticsAPI } from '../services/api'
import { useAuth } from '../context/AuthContext'
import GraphCard from '../components/GraphCard'

const ALGO_COLORS = { AES: '#3b82f6', 'AES+RSA': '#f59e0b', ECC: '#10b981' }
const CONDITION_COLORS = { poor: '#ef4444', moderate: '#f59e0b', good: '#10b981' }

export default function AnalyticsDashboard() {
  const { user, logout } = useAuth()
  const [summary, setSummary] = useState(null)
  const [graphs, setGraphs] = useState(null)
  const [performance, setPerformance] = useState([])
  const [loading, setLoading] = useState(true)

  const load = async () => {
    try {
      const [s, g, p] = await Promise.all([
        analyticsAPI.getSummary(),
        analyticsAPI.getGraphs(),
        analyticsAPI.getPerformance(),
      ])
      setSummary(s.data)
      setGraphs(g.data)
      setPerformance(p.data.recent_messages || [])
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 10000)
    return () => clearInterval(interval)
  }, [])

  const formatTs = (ts) => {
    if (!ts) return ''
    return new Date(ts).toLocaleTimeString()
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0a0e17]">
        <div className="w-10 h-10 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  const bandwidthData = (graphs?.bandwidth_over_time || []).map((d) => ({
    time: formatTs(d.timestamp),
    bandwidth: d.bandwidth,
  }))

  const latencyData = (graphs?.latency_over_time || []).map((d) => ({
    time: formatTs(d.timestamp),
    latency: d.latency,
  }))

  const encComparison = graphs?.encryption_comparison || []

  const conditionData = (graphs?.condition_vs_algorithm || []).map((d) => ({
  ...d,
    time: formatTs(d.timestamp),
  }))

  const transferData = (graphs?.transfer_speed || []).map((d) => ({
    time: formatTs(d.timestamp),
    speed: d.transfer_speed,
    algorithm: d.algorithm,
  }))

  const timelineData = (graphs?.algorithm_timeline || []).slice(-30).map((d, i) => ({
    index: i,
    time: formatTs(d.timestamp),
    algorithm: d.to || d.algorithm,
  }))

  return (
    <div className="min-h-screen bg-[#0a0e17] p-4">
      <header className="glass rounded-xl px-6 py-4 mb-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold bg-gradient-to-r from-blue-400 to-emerald-400 bg-clip-text text-transparent">
            Analytics & Performance Dashboard
          </h1>
          <p className="text-sm text-slate-500">Algorithm switching vs network quality</p>
        </div>
        <div className="flex gap-3">
          <Link to="/chat" className="px-4 py-2 rounded-lg bg-blue-600/30 text-blue-300 text-sm hover:bg-blue-600/50">
            Communication
          </Link>
          <button onClick={logout} className="px-4 py-2 rounded-lg bg-slate-800 text-sm hover:bg-slate-700">
            Logout ({user?.username})
          </button>
        </div>
      </header>

      {/* Summary cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-6">
        <SummaryCard label="Total Messages" value={summary?.total_messages ?? 0} />
        <SummaryCard label="Files Transferred" value={summary?.total_files ?? 0} />
        <SummaryCard label="Most Used Algorithm" value={summary?.most_used_algorithm ?? 'N/A'} />
        <SummaryCard label="Avg Latency" value={`${summary?.average_latency ?? 0} ms`} />
        <SummaryCard label="Avg Enc Time" value={`${summary?.average_encryption_time ?? 0} ms`} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
        <GraphCard title="Graph 1: Network Speed Over Time" subtitle="Bandwidth (Mbps)">
          <ChartWrap>
            <AreaChart data={bandwidthData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 10 }} />
              <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
              <Tooltip contentStyle={{ background: '#111827', border: '1px solid #334155' }} />
              <Area type="monotone" dataKey="bandwidth" stroke="#10b981" fill="#10b98140" />
            </AreaChart>
          </ChartWrap>
        </GraphCard>

        <GraphCard title="Graph 2: Latency Over Time" subtitle="Latency (ms)">
          <ChartWrap>
            <LineChart data={latencyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 10 }} />
              <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
              <Tooltip contentStyle={{ background: '#111827', border: '1px solid #334155' }} />
              <Line type="monotone" dataKey="latency" stroke="#ef4444" dot={false} />
            </LineChart>
          </ChartWrap>
        </GraphCard>

        <GraphCard title="Graph 3: Algorithm Switching Timeline">
          <ChartWrap>
            <BarChart data={timelineData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 9 }} angle={-20} textAnchor="end" height={60} />
              <YAxis hide />
              <Tooltip contentStyle={{ background: '#111827', border: '1px solid #334155' }} />
              <Bar dataKey="index" name="Switch">
                {timelineData.map((entry, i) => (
                  <Cell key={i} fill={ALGO_COLORS[entry.algorithm] || '#64748b'} />
                ))}
              </Bar>
              <Legend formatter={() => 'AES / AES+RSA / ECC by color'} />
            </BarChart>
          </ChartWrap>
          <div className="flex gap-3 mt-2 text-xs">
            {Object.entries(ALGO_COLORS).map(([algo, color]) => (
              <span key={algo} style={{ color }} className="font-mono">{algo}</span>
            ))}
          </div>
        </GraphCard>

        <GraphCard title="Graph 4: Encryption Time Comparison">
          <ChartWrap>
            <BarChart data={encComparison}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="algorithm" tick={{ fill: '#64748b', fontSize: 10 }} />
              <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
              <Tooltip contentStyle={{ background: '#111827', border: '1px solid #334155' }} />
              <Bar dataKey="avg_encryption_time" name="Encrypt (ms)" fill="#3b82f6" />
              <Bar dataKey="avg_decryption_time" name="Decrypt (ms)" fill="#10b981" />
              <Legend />
            </BarChart>
          </ChartWrap>
        </GraphCard>

        <GraphCard title="Graph 5: Network Condition vs Algorithm" className="lg:col-span-2">
          <ChartWrap tall>
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis type="number" dataKey="network_score" name="Score" tick={{ fill: '#64748b', fontSize: 10 }} />
              <YAxis type="category" dataKey="algorithm" tick={{ fill: '#64748b', fontSize: 10 }} />
              <Tooltip
                contentStyle={{ background: '#111827', border: '1px solid #334155' }}
                formatter={(v, name, props) => [
                  props.payload?.reason || v,
                  name,
                ]}
              />
              <Scatter data={conditionData} fill="#3b82f6">
                {conditionData.map((entry, i) => (
                  <Cell key={i} fill={CONDITION_COLORS[entry.condition] || '#64748b'} />
                ))}
              </Scatter>
            </ScatterChart>
          </ChartWrap>
          <p className="text-xs text-slate-500 mt-2">
            poor → AES | moderate → AES+RSA | good → ECC
          </p>
        </GraphCard>

        <GraphCard title="Graph 6: Message Transfer Speed Analysis" className="lg:col-span-2">
          <ChartWrap tall>
            <LineChart data={transferData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="time" tick={{ fill: '#64748b', fontSize: 10 }} />
              <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
              <Tooltip contentStyle={{ background: '#111827', border: '1px solid #334155' }} />
              <Line type="monotone" dataKey="speed" stroke="#3b82f6" dot={false} name="Kbps" />
            </LineChart>
          </ChartWrap>
        </GraphCard>
      </div>

      {/* Selection reasons */}
      <GraphCard title="Recent Selection Reasons" className="mt-4">
        <div className="space-y-2 max-h-64 overflow-y-auto">
          {performance.length === 0 && <p className="text-slate-500 text-sm">No message data yet. Send messages from the chat page.</p>}
          {performance.map((m) => (
            <motion.div key={m.id} className="p-3 rounded-lg bg-slate-900/50 border border-slate-800 text-xs">
              <div className="flex justify-between mb-1">
                <span className="font-mono text-blue-400">{m.algorithm_used}</span>
                <span className="text-slate-500">{formatTs(m.timestamp)}</span>
              </div>
              <span className={`inline-block px-2 py-0.5 rounded text-[10px] mb-1 ${
                m.condition === 'poor' ? 'bg-red-500/20 text-red-400' :
                m.condition === 'moderate' ? 'bg-amber-500/20 text-amber-400' :
                'bg-emerald-500/20 text-emerald-400'
              }`}>
                {m.condition} network
              </span>
              <p className="text-slate-500 leading-relaxed">{m.selection_reason}</p>
            </motion.div>
          ))}
        </div>
      </GraphCard>
    </div>
  )
}

function SummaryCard({ label, value }) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className="glass rounded-xl p-4"
    >
      <p className="text-xs text-slate-500 uppercase tracking-wide">{label}</p>
      <p className="text-2xl font-bold font-mono mt-1 text-blue-400">{value}</p>
    </motion.div>
  )
}

function ChartWrap({ children, tall }) {
  return (
    <ResponsiveContainer width="100%" height={tall ? 280 : 220}>
      {children}
    </ResponsiveContainer>
  )
}
