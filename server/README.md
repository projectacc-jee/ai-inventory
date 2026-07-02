# AI Inventory Server (Flask)

This Flask app is a single-server demo that powers the AI Inventory simulation and admin endpoints.

Quick start

1. Create a Python 3.10+ virtual env
2. pip install -r requirements.txt
3. Set the dataset path (optional) via env var `AI_INVENTORY_CSV`
4. python app.py

Endpoints

- GET /products
- POST /order  (JSON: {"product_id":"P101","quantity":2})
- POST /simulate/day
- GET /simulation/status- POST /admin/upload  (multipart/form-data file field `file`)
Notes

- The server loads CSV on startup and keeps an in-memory DataFrame.
- Changes are persisted to CSV immediately after any mutation.
- If CSV is missing required columns, the server will attempt best-effort mapping and back up a copy before adding required columns with defaults.
