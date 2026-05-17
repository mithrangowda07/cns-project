import { useCallback, useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useAuth } from '../context/AuthContext'
import { messageAPI, networkAPI } from '../services/api'
import { connectSocket, getSocket, isSocketConnected, waitForSocket } from '../services/socket'
import Navbar from '../components/Navbar'
import NetworkControls from '../components/NetworkControls'
import ChatWindow from '../components/ChatWindow'
import MessageInput from '../components/MessageInput'
import MetricsPanel from '../components/MetricsPanel'

const PEERS = { device1: 'device2', device2: 'device1' }

export default function ChatDashboard() {
  const { user, socketReady } = useAuth()
  const peer = PEERS[user?.username]
  const chatEndRef = useRef(null)

  const [messages, setMessages] = useState([])
  const [messageStatuses, setMessageStatuses] = useState({})
  const [network, setNetwork] = useState({ latency: 50, bandwidth: 50, packet_loss: 1 })
  const [algorithm, setAlgorithm] = useState('AES')
  const [networkScore, setNetworkScore] = useState(0)
  const [selectionReason, setSelectionReason] = useState('')
  const [switchHistory, setSwitchHistory] = useState([])
  const [switchToast, setSwitchToast] = useState(null)
  const [lastMetrics, setLastMetrics] = useState({})
  const [miniChart, setMiniChart] = useState([])
  const [socketError, setSocketError] = useState(null)
  const [sidebarMetrics, setSidebarMetrics] = useState({
    encryption_time: 0,
    decryption_time: 0,
    transfer_speed: 0,
  })

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const applyNetwork = useCallback((data) => {
    if (!data) return
    setNetwork({
      latency: data.latency ?? 50,
      bandwidth: data.bandwidth ?? 50,
      packet_loss: data.packet_loss ?? 1,
    })
    if (data.algorithm) setAlgorithm(data.algorithm)
    if (data.network_score != null) setNetworkScore(data.network_score)
    if (data.selection_reason) setSelectionReason(data.selection_reason)
  }, [])

  useEffect(() => {
    messageAPI.fetchMessages().then((res) => setMessages(res.data.messages || [])).catch(() => {})
    networkAPI.getCurrent().then((res) => applyNetwork(res.data)).catch(() => {})
  }, [applyNetwork])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    if (!user) return

    const token = localStorage.getItem('token')
    let socket = getSocket()
    let mounted = true

    const setup = async () => {
      try {
        if (!socket || !socket.connected) {
          connectSocket(token)
          socket = await waitForSocket(token)
        }
        if (!mounted) return
        setSocketError(null)

        const onNetwork = (data) => applyNetwork(data)

        const onMessage = (msg) => {
          setMessages((prev) => {
            if (prev.some((m) => m.id === msg.id)) return prev
            return [...prev, msg]
          })
          if (msg.encryption_time != null) {
            setSidebarMetrics({
              encryption_time: msg.encryption_time,
              decryption_time: msg.decryption_time,
              transfer_speed: msg.transfer_speed,
            })
            setLastMetrics(msg)
            setMiniChart((prev) => [...prev.slice(-19), { value: msg.transfer_speed || 0 }])
          }
        }

        const onStatus = ({ id, status }) => {
          setMessageStatuses((prev) => ({ ...prev, [id]: status }))
        }

        const onSwitch = (data) => {
          setSwitchToast(data)
          setAlgorithm(data.current)
          setSwitchHistory((prev) => [
            ...prev,
            { from: data.previous, to: data.current, reason: data.reason, message: data.message },
          ])
          setTimeout(() => setSwitchToast(null), 5000)
        }

        const onMetrics = (data) => {
          if (data.switch_history) setSwitchHistory(data.switch_history)
          applyNetwork(data)
        }

        const onError = (err) => {
          setSocketError(err?.message || 'Socket error')
        }

        const onConnect = () => {
          socket.emit('request_network_state')
        }

        socket.on('network_update', onNetwork)
        socket.on('new_message', onMessage)
        socket.on('message_status', onStatus)
        socket.on('algorithm_switch', onSwitch)
        socket.on('metrics_update', onMetrics)
        socket.on('error', onError)
        socket.on('connect', onConnect)

        if (socket.connected) {
          socket.emit('request_network_state')
        }

        return () => {
          socket.off('network_update', onNetwork)
          socket.off('new_message', onMessage)
          socket.off('message_status', onStatus)
          socket.off('algorithm_switch', onSwitch)
          socket.off('metrics_update', onMetrics)
          socket.off('error', onError)
          socket.off('connect', onConnect)
        }
      } catch (err) {
        if (mounted) setSocketError(err.message)
      }
    }

    let cleanup
    setup().then((fn) => { cleanup = fn })

    return () => {
      mounted = false
      cleanup?.()
    }
  }, [user, socketReady, applyNetwork])

  const emitNetwork = useCallback(async (payload) => {
    const token = localStorage.getItem('token')
    try {
      let socket = getSocket()
      if (!isSocketConnected()) {
        connectSocket(token)
        socket = await waitForSocket(token)
      }
      socket.emit('update_network', payload)
    } catch {
      networkAPI.update(payload).then((res) => applyNetwork(res.data))
    }
  }, [applyNetwork])

  const handleNetworkUpdate = (partial) => {
    const next = { ...network, ...partial }
    setNetwork(next)
    emitNetwork(partial)
  }

  const handlePreset = (preset) => {
    emitNetwork({ preset })
  }

  const handleSend = async (text) => {
    const token = localStorage.getItem('token')
    try {
      let socket = getSocket()
      if (!isSocketConnected()) {
        connectSocket(token)
        socket = await waitForSocket(token)
      }
      socket.emit('send_message', { message: text })
    } catch (err) {
      setSocketError(err.message)
      messageAPI.sendMessage(text).then((res) => {
        setMessages((prev) => [...prev, res.data.message])
      })
    }
  }

  const handleFile = (file) => {
    const reader = new FileReader()
    reader.onload = async () => {
      const base64 = reader.result.split(',')[1]
      const token = localStorage.getItem('token')
      try {
        let socket = getSocket()
        if (!isSocketConnected()) {
          connectSocket(token)
          socket = await waitForSocket(token)
        }
        socket.emit('send_file', {
          filename: file.name,
          content: base64,
          file_size: file.size,
        })
      } catch (err) {
        setSocketError(err.message)
        const form = new FormData()
        form.append('file', file)
        messageAPI.uploadFile(form).then((res) => {
          setMessages((prev) => [...prev, { ...res.data.file, type: 'file' }])
        })
      }
    }
    reader.readAsDataURL(file)
  }

  const isPoor = networkScore >= 60

  return (
    <div className="h-screen flex flex-col bg-[#0a0e17] overflow-hidden">
      <Navbar algorithm={algorithm} networkScore={networkScore} />

      {socketError && (
        <div className="mx-3 mt-2 px-4 py-2 rounded-lg bg-red-500/20 border border-red-500/40 text-red-300 text-sm">
          Connection: {socketError}
        </div>
      )}

      <AnimatePresence>
        {switchToast && (
          <motion.div
            initial={{ opacity: 0, y: -40 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -40 }}
            className="fixed top-20 left-1/2 -translate-x-1/2 z-50 px-6 py-3 rounded-xl bg-amber-500/20 border border-amber-500/40 text-amber-200 text-sm font-medium shadow-xl"
          >
            {switchToast.message}
          </motion.div>
        )}
      </AnimatePresence>

      <div className="flex-1 flex flex-col lg:flex-row gap-3 p-3 min-h-0 overflow-hidden">
        <aside className="lg:w-64 flex-shrink-0 space-y-3 overflow-y-auto">
          <NetworkControls
            network={network}
            onUpdate={handleNetworkUpdate}
            onPreset={handlePreset}
          />
          <div className="glass rounded-xl p-4 space-y-3">
            <h3 className="text-sm font-semibold text-slate-300">Network Stats</h3>
            <StatRow label="Latency" value={`${network.latency} ms`} warn={network.latency > 200} />
            <StatRow label="Bandwidth" value={`${network.bandwidth} Mbps`} warn={network.bandwidth < 2} />
            <StatRow label="Packet Loss" value={`${network.packet_loss}%`} warn={network.packet_loss > 10} />
            <StatRow label="Network Score" value={networkScore} warn={isPoor} />
            <StatRow label="Algorithm" value={algorithm} highlight />
            <StatRow label="Enc Time" value={`${sidebarMetrics.encryption_time} ms`} />
            <StatRow label="Dec Time" value={`${sidebarMetrics.decryption_time} ms`} />
            <StatRow label="Transfer" value={`${sidebarMetrics.transfer_speed} Kbps`} />
            {selectionReason && (
              <p className="text-[10px] text-slate-500 border-t border-slate-800 pt-2 leading-relaxed">
                {selectionReason}
              </p>
            )}
            <div className="border-t border-slate-800 pt-2">
              <h4 className="text-xs text-slate-500 mb-2">Switch History</h4>
              {switchHistory.slice(-5).reverse().map((s, i) => (
                <p key={i} className="text-[10px] text-amber-400/80 font-mono mb-1">
                  {s.from} → {s.to}
                </p>
              ))}
            </div>
          </div>
        </aside>

        <main className="flex-1 flex flex-col glass rounded-xl min-h-0 min-w-0">
          <div className="px-4 py-2 border-b border-slate-800 flex justify-between items-center">
            <span className="text-sm text-slate-400">
              Secure channel with <span className="text-emerald-400 font-mono">{peer}</span>
              {isSocketConnected() && (
                <span className="ml-2 text-emerald-500 text-xs">● live</span>
              )}
            </span>
            <span className={`text-xs px-2 py-0.5 rounded ${isPoor ? 'bg-red-500/20 text-red-400' : 'bg-emerald-500/20 text-emerald-400'}`}>
              {isPoor ? 'Poor Network' : networkScore >= 30 ? 'Moderate' : 'Good Network'}
            </span>
          </div>
          <ChatWindow messages={messages} messageStatuses={messageStatuses} peer={peer} />
          <div ref={chatEndRef} />
          <MessageInput onSend={handleSend} onFile={handleFile} disabled={!peer} />
        </main>

        <aside className="lg:w-72 flex-shrink-0 min-h-0">
          <MetricsPanel
            metrics={lastMetrics}
            switchHistory={switchHistory}
            miniChartData={miniChart}
          />
        </aside>
      </div>
    </div>
  )
}

function StatRow({ label, value, warn, highlight }) {
  return (
    <div className="flex justify-between text-xs">
      <span className="text-slate-500">{label}</span>
      <span
        className={`font-mono ${
          highlight ? 'text-blue-400' : warn ? 'text-red-400' : 'text-slate-300'
        }`}
      >
        {value}
      </span>
    </div>
  )
}
