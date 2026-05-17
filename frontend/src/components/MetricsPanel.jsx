import { motion } from 'framer-motion'
import { Area, AreaChart, ResponsiveContainer } from 'recharts'

export default function MetricsPanel({ metrics, switchHistory, miniChartData }) {
  const {
    encryption_time: encTime = 0,
    decryption_time: decTime = 0,
    transfer_speed: speed = 0,
  } = metrics || {}

  return (
    <div className="glass rounded-xl p-4 space-y-4 h-full overflow-y-auto">
      <h3 className="text-sm font-semibold text-slate-300">Live Analytics</h3>

      <div className="grid grid-cols-2 gap-2">
        <MetricCard label="Enc Time" value={`${encTime} ms`} color="blue" />
        <MetricCard label="Dec Time" value={`${decTime} ms`} color="green" />
        <MetricCard label="Transfer" value={`${speed} Kbps`} color="emerald" className="col-span-2" />
      </div>

      {miniChartData?.length > 0 && (
        <div className="h-24">
          <p className="text-xs text-slate-500 mb-1">Transfer speed trend</p>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={miniChartData}>
              <Area type="monotone" dataKey="value" stroke="#3b82f6" fill="#3b82f640" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}

      <div>
        <h4 className="text-xs text-slate-500 mb-2">Algorithm switch logs</h4>
        <div className="space-y-2 max-h-48 overflow-y-auto">
          {switchHistory?.length === 0 && (
            <p className="text-xs text-slate-600">No switches yet</p>
          )}
          {switchHistory?.slice(-10).reverse().map((entry, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: 10 }}
              animate={{ opacity: 1, x: 0 }}
              className="text-xs p-2 rounded bg-slate-900/60 border border-slate-800"
            >
              <span className="text-amber-400 font-mono">
                {entry.from} → {entry.to}
              </span>
              <p className="text-slate-500 mt-1 truncate">{entry.reason || entry.message}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </div>
  )
}

function MetricCard({ label, value, color, className = '' }) {
  const colors = {
    blue: 'border-blue-500/30 text-blue-400',
    green: 'border-emerald-500/30 text-emerald-400',
    emerald: 'border-emerald-500/30 text-emerald-400',
  }
  return (
    <div className={`p-3 rounded-lg bg-slate-900/50 border ${colors[color]} ${className} metric-pulse`}>
      <p className="text-[10px] text-slate-500 uppercase">{label}</p>
      <p className="font-mono font-semibold text-sm">{value}</p>
    </div>
  )
}
