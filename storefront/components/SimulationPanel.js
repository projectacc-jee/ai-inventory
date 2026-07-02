import { useState } from 'react'

export default function SimulationPanel({ apiBase, onSimulate, onReset, status }) {
  const [running, setRunning] = useState(false)

  async function simulateDays(days) {
    setRunning(true)
    try {
      for (let i = 0; i < days; i++) {
        const res = await fetch(`${apiBase}/simulate/day`, { method: 'POST' })
        const data = await res.json()
        // let parent handle updates
        await onSimulate(data)
        // small delay so UI updates are perceptible (no heavy animations)
        await new Promise((r) => setTimeout(r, 300))
      }
    } catch (e) {
      console.error('simulate failed', e)
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="p-4 bg-white dark:bg-transparent border rounded">
      <h3 className="text-lg font-semibold">Simulation</h3>
      <div className="mt-2 text-sm text-gray-600 dark:text-gray-400">Day: <strong>{status?.days_elapsed ?? 0}</strong> · Orders: <strong>{status?.total_orders ?? 0}</strong> · At risk: <strong>{(status?.products_at_risk || []).length}</strong></div>

      <div className="mt-3 flex gap-2">
        <button onClick={() => simulateDays(1)} disabled={running} className="px-3 py-2 bg-[#1f2937] text-white rounded">▶ Simulate 1 Day</button>
        <button onClick={() => simulateDays(7)} disabled={running} className="px-3 py-2 bg-[#374151] text-white rounded">▶▶ Simulate 7 Days</button>
        <button onClick={async () => { setRunning(true); await onReset(); setRunning(false) }} disabled={running} className="px-3 py-2 border rounded">🔄 Reset</button>
      </div>
    </div>
  )
}