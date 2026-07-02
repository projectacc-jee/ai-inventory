# AI Inventory Storefront (Simulated)

This is a demo storefront for the AI Inventory system. It reads from `Grocery_Inventory_and_Sales_Dataset.csv` (sample provided) and exposes a simple storefront and API endpoints.

Quick Start

1. cd into the `storefront` folder
2. npm install
3. npm run dev

Set the backend URL (optional):
- Create `.env.local` in the project root with:
  - NEXT_PUBLIC_API_URL="http://127.0.0.1:5000"

Open http://localhost:3000

Demo Flow

- Browse products on the Home page.
- Place orders (simulated) — later steps will hook into POST /order to update inventory.

Notes

- This initial commit focuses on the product listing page and GET /products endpoint.
- Replace the sample CSV with the real `Grocery_Inventory_and_Sales_Dataset.csv` in the project root when available.
