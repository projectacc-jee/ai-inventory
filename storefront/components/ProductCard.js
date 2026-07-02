export default function ProductCard({ product, onOrder, apiBase }) {
  const { name, category, stock, price, product_id } = product
  const stockLabel = stock <= 0 ? 'Out of Stock' : stock <= 10 ? 'Low Stock' : 'In Stock'
  const stockColor = stock <= 0 ? 'bg-red-600' : stock <= 10 ? 'bg-orange-500' : 'bg-green-600'

  const order = async () => {
    if (stock <= 0) return
    try {
      const res = await fetch(`${apiBase}/order`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_id, quantity: 1 })
      })
      const data = await res.json()
      if (!res.ok) throw new Error(JSON.stringify(data))
      if (onOrder) onOrder(data)
    } catch (e) {
      console.error('order failed', e)
      alert('Order failed: ' + String(e))
    }
  }

  return (
    <div className="border rounded p-4 flex flex-col justify-between bg-white dark:bg-transparent">
      <div>
        <h3 className="text-lg font-medium">{name}</h3>
        <p className="text-sm text-gray-600 dark:text-gray-400">{category}</p>
      </div>

      <div className="mt-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className={`w-3 h-3 rounded ${stockColor}`} aria-hidden></div>
          <span className="text-sm">{stockLabel}</span>
        </div>
        <div className="text-right">
          <div className="text-sm text-gray-700 dark:text-gray-300">${price.toFixed(2)}</div>
          <div className="text-xs text-gray-500">Qty: {stock}</div>
        </div>
      </div>

      <div className="mt-4">
        <button
          onClick={order}
          className={`w-full py-2 rounded text-white ${stock <= 0 ? 'bg-gray-400 cursor-not-allowed' : 'bg-brand-600 bg-[#1f2937] dark:bg-[#374151]'}`}
          disabled={stock <= 0}
        >
          Add to Cart
        </button>
      </div>
    </div>
  )
}
