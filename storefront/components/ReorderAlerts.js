export default function ReorderAlerts({ alerts }) {
  if (!alerts || alerts.length === 0) return null
  return (
    <div className="fixed right-4 top-20 w-80 p-3 bg-yellow-50 dark:bg-gray-900 border rounded shadow-lg z-50">
      <div className="font-semibold">🔔 AI Reorder Alerts</div>
      <div className="mt-2 space-y-2 text-sm">
        {alerts.map((a, i) => (
          <div key={i} className="p-2 border rounded bg-white dark:bg-transparent">
            <div className="flex items-center justify-between">
              <div className="font-medium">{a.product_name}</div>
              <div className="text-xs text-gray-500">{a.urgency}</div>
            </div>
            <div className="text-xs text-gray-600 dark:text-gray-400 mt-1">Stock: {a.current_stock} · Reorder: {a.reorder_quantity} · Confidence: {a.confidence}</div>
            <div className="text-xs text-gray-500 mt-1">{a.reason}</div>
          </div>
        ))}
      </div>
    </div>
  )
}