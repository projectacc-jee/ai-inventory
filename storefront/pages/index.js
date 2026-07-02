import { useEffect, useState, useCallback } from 'react'
import ProductCard from '../components/ProductCard'
import SimulationPanel from '../components/SimulationPanel'
import ReorderAlerts from '../components/ReorderAlerts'
import SimulationTimeline from '../components/SimulationTimeline'

export default function Home() {
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [status, setStatus] = useState({})
  const [alerts, setAlerts] = useState([])
  const [timeline, setTimeline] = useState([])

  const base = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:5000'

  const fetchProducts = useCallback(async () => {
    setLoading(true)
    try {
      const res = await fetch(`${base}/products`)
      const data = await res.json()
      setProducts(data)
    } catch (e) {
      console.error('fetch products failed', e)
    } finally {
      setLoading(false)
    }
  }, [base])

  const fetchStatus = useCallback(async () => {
    try {
      const res = await fetch(`${base}/simulation/status`)
      const data = await res.json()
      setStatus({ days_elapsed: data.days_elapsed, total_orders: data.total_orders, products_at_risk: data.products_at_risk })
      setAlerts(data.active_reorder_alerts || [])
    } catch (e) {
      console.error('fetch status failed', e)
    }
  }, [base])

  useEffect(() => {
    fetchProducts()
    fetchStatus()
  }, [fetchProducts, fetchStatus])

  async function handleSimulate(data) {
    // data is response from POST /simulate/day
    // update products & status & push timeline event
    await fetchProducts()
    await fetchStatus()
    const day = data.day
    const reductions = data.reductions || []
    const reorder_events = data.reorder_events || []
    if (reductions.length > 0) {
      const total = reductions.reduce((s, r) => s + r.reduced, 0)
      setTimeline((t) => [{ day, title: `${total} units sold`, detail: `${reductions.length} products affected` }, ...t])
    } else {
      setTimeline((t) => [{ day, title: `No sales`, detail: `No stock reduction today` }, ...t])
    }
    if (reorder_events.length > 0) {
      reorder_events.forEach((ev) => {
        setTimeline((t) => [{ day: ev.simulation_day, title: `Reorder recommended: ${ev.product_id}`, detail: `${ev.product_name} · qty ${ev.reorder_quantity}` }, ...t])
      })
    }
  }

  async function handleReset() {
    try {
      const res = await fetch(`${base}/simulate/reset`, { method: 'POST' })
      const data = await res.json()
      if (!res.ok) throw new Error(JSON.stringify(data))
      await fetchProducts()
      await fetchStatus()
      setTimeline([{ day: 0, title: 'Simulation reset', detail: 'Inventory restored to snapshot' }])
    } catch (e) {
      console.error('reset failed', e)
      alert('Reset failed: ' + String(e))
    }
  }

  async function handleOrder(result) {
    // result from POST /order
    await fetchProducts()
    await fetchStatus()
    const evs = result.reorder_events || []
    setTimeline((t) => [{ day: status.days_elapsed, title: `Order: ${result.product_id} x${result.quantity}`, detail: `${evs.length} reorder events` }, ...t])
  }

  return (
    <div>
      <h2 className="text-2xl font-semibold mb-4">Storefront</h2>

      <div className="mb-4 grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="md:col-span-2">
          {loading ? (
            <div>Loading products…</div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
              {products.map((p) => (
                <ProductCard key={p.product_id} product={p} onOrder={handleOrder} apiBase={base} />
              ))}
            </div>
          )}
        </div>

        <div className="space-y-4">
          <SimulationPanel apiBase={base} onSimulate={handleSimulate} onReset={handleReset} status={status} />

          <SimulationTimeline entries={timeline} />
        </div>
      </div>

      <ReorderAlerts alerts={alerts} />
    </div>
  )
}
