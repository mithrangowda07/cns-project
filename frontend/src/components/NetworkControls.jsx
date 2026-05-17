export default function NetworkControls({ network, onUpdate, onPreset }) {
  const { latency = 50, bandwidth = 50, packet_loss = 1 } = network || {}

  const handleSlider = (key, value) => {
    onUpdate({ [key]: parseFloat(value) })
  }

  return (
    <div className="glass rounded-xl p-4 space-y-4">
      <h3 className="text-sm font-semibold text-slate-300">Network Simulation</h3>

      <div className="flex flex-wrap gap-2">
        {['good', 'moderate', 'poor'].map((preset) => (
          <button
            key={preset}
            onClick={() => onPreset(preset)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize transition ${
              preset === 'poor'
                ? 'bg-red-500/20 text-red-400 hover:bg-red-500/30'
                : preset === 'moderate'
                ? 'bg-amber-500/20 text-amber-400 hover:bg-amber-500/30'
                : 'bg-emerald-500/20 text-emerald-400 hover:bg-emerald-500/30'
            }`}
          >
            {preset} Network
          </button>
        ))}
      </div>

      <Slider label="Latency (ms)" value={latency} min={0} max={500} onChange={(v) => handleSlider('latency', v)} />
      <Slider label="Bandwidth (Mbps)" value={bandwidth} min={0} max={100} onChange={(v) => handleSlider('bandwidth', v)} />
      <Slider label="Packet Loss (%)" value={packet_loss} min={0} max={50} step={0.5} onChange={(v) => handleSlider('packet_loss', v)} />
    </div>
  )
}

function Slider({ label, value, min, max, step = 1, onChange }) {
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-400 mb-1">
        <span>{label}</span>
        <span className="font-mono text-blue-400">{value}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full h-2 rounded-lg appearance-none bg-slate-700 accent-blue-500"
      />
    </div>
  )
}
