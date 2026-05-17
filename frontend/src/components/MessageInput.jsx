import { useRef, useState } from 'react'

export default function MessageInput({ onSend, onFile, disabled }) {
  const [text, setText] = useState('')
  const [dragOver, setDragOver] = useState(false)
  const fileRef = useRef(null)

  const handleSend = () => {
    if (!text.trim() || disabled) return
    onSend(text.trim())
    setText('')
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleFiles = (files) => {
    if (!files?.length || disabled) return
    Array.from(files).forEach((file) => onFile(file))
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    handleFiles(e.dataTransfer.files)
  }

  return (
    <div
      className={`border-t border-slate-800 p-4 ${dragOver ? 'bg-blue-500/10' : ''}`}
      onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
      onDragLeave={() => setDragOver(false)}
      onDrop={onDrop}
    >
      {dragOver && (
        <p className="text-center text-blue-400 text-sm mb-2">Drop file to upload</p>
      )}
      <div className="flex gap-2">
        <input
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Type a secure message..."
          disabled={disabled}
          className="flex-1 px-4 py-3 rounded-xl bg-slate-900/80 border border-slate-700 focus:border-blue-500 focus:outline-none disabled:opacity-50"
        />
        <input
          ref={fileRef}
          type="file"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
        <button
          type="button"
          onClick={() => fileRef.current?.click()}
          disabled={disabled}
          className="px-4 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 transition disabled:opacity-50"
          title="Upload file"
        >
          📎
        </button>
        <button
          type="button"
          onClick={handleSend}
          disabled={disabled || !text.trim()}
          className="px-6 py-3 rounded-xl bg-blue-600 hover:bg-blue-500 font-medium transition disabled:opacity-50"
        >
          Send
        </button>
      </div>
    </div>
  )
}
