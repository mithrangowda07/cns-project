import { motion, AnimatePresence } from 'framer-motion'

const STATUS_COLORS = {
  encrypted: 'text-purple-400',
  sent: 'text-blue-400',
  delivered: 'text-amber-400',
  decrypted: 'text-emerald-400',
}

export default function ChatWindow({ messages, messageStatuses, peer }) {
  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-3 min-h-0">
      <AnimatePresence initial={false}>
        {messages.map((msg) => {
          const isSent = msg.sender !== peer
          const status = messageStatuses[msg.id] || msg.status || 'decrypted'

          return (
            <motion.div
              key={msg.id || `${msg.timestamp}-${msg.sender}`}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex ${isSent ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[75%] rounded-2xl px-4 py-3 ${
                  isSent
                    ? 'bg-blue-600/30 border border-blue-500/20'
                    : 'bg-slate-800/80 border border-slate-700'
                }`}
              >
                {msg.type === 'file' ? (
                  <FileMessage msg={msg} />
                ) : (
                  <p className="text-sm break-words">{msg.message}</p>
                )}
                <div className="mt-2 flex flex-wrap gap-2 items-center text-[10px] text-slate-500">
                  <span>{formatTime(msg.timestamp)}</span>
                  <span className="font-mono text-blue-400/80">{msg.algorithm_used}</span>
                  <span className={STATUS_COLORS[status] || 'text-slate-500'}>{status}</span>
                </div>
              </div>
            </motion.div>
          )
        })}
      </AnimatePresence>
      {messages.length === 0 && (
        <p className="text-center text-slate-600 text-sm py-12">
          No messages yet. Chat with {peer || 'your peer'} in real time.
        </p>
      )}
    </div>
  )
}

function FileMessage({ msg }) {
  const url = msg.download_url
    ? `${import.meta.env.VITE_API_URL || 'http://localhost:5000'}${msg.download_url}`
    : null

  return (
    <div className="flex items-center gap-2">
      <span className="text-2xl">📎</span>
      <div>
        <p className="text-sm font-medium">{msg.filename}</p>
        <p className="text-xs text-slate-500">{(msg.file_size / 1024).toFixed(1)} KB</p>
        {url && (
          <button
            type="button"
            className="text-xs text-blue-400 hover:underline"
            onClick={async () => {
              const token = localStorage.getItem('token')
              const res = await fetch(url, {
                headers: token ? { Authorization: `Bearer ${token}` } : {},
              })
              const blob = await res.blob()
              const a = document.createElement('a')
              a.href = URL.createObjectURL(blob)
              a.download = msg.filename
              a.click()
            }}
          >
            Download
          </button>
        )}
      </div>
    </div>
  )
}

function formatTime(ts) {
  if (!ts) return ''
  return new Date(ts).toLocaleTimeString()
}
