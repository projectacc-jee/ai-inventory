import fs from 'fs'
import path from 'path'
import { parse } from 'csv-parse/sync'

export default function handler(req, res) {
  const csvPath = path.join(process.cwd(), 'Grocery_Inventory_and_Sales_Dataset.csv')
  if (!fs.existsSync(csvPath)) {
    res.status(500).json({ error: 'Dataset not found.' })
    return
  }

  const raw = fs.readFileSync(csvPath)
  const records = parse(raw, { columns: true, skip_empty_lines: true })

  // normalize each row into product object
  const products = records.map((r, idx) => {
    const stock = Number(r.StockQuantity ?? r.Stock ?? r.Quantity ?? 0)
    const price = r.UnitPrice ? Number(r.UnitPrice) : undefined
    const name = r.ProductName ?? r.Name ?? r.product ?? `Item ${idx + 1}`
    const category = r.Category ?? r.Cat ?? 'Uncategorized'
    const description = r.Description ?? ''

    // fallback mocked price
    const mockPrice = () => {
      if (price) return price
      let s = 0
      for (let i = 0; i < name.length; i++) s += name.charCodeAt(i)
      return Math.round(((s % 200) / 10 + 1) * 100) / 100
    }

    return {
      id: r.ProductID ?? r.ID ?? `${idx + 1}`,
      name: name,
      category: category,
      stock: stock,
      price: mockPrice(),
      description: description
    }
  })

  res.setHeader('Cache-Control', 'no-store')
  res.status(200).json(products)
}
