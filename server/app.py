import os
import shutil
import threading
from datetime import datetime, timezone
from flask import Flask, jsonify, request
from flask_cors import CORS
import pandas as pd
import logging

# Config
CSV_PATH = os.environ.get('AI_INVENTORY_CSV', os.path.join(os.path.dirname(__file__), '..', 'storefront', 'Grocery_Inventory_and_Sales_Dataset.csv'))
REQUIRED_COLUMNS = [
    'Product_ID', 'Product_Name', 'Catagory', 'Supplier_ID', 'Supplier_Name',
    'Stock_Quantity', 'Reorder_Level', 'Reorder_Quantity', 'Unit_Price',
    'Sales_Volume', 'Inventory_Turnover_Rate', 'Status'
]

app = Flask(__name__)
CORS(app)

# Logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# In-memory runtime state
state = {
    'df': None,
    'days_elapsed': 0,
    'total_orders': 0,
    # Reorder suggestions are generated deterministically but not sent externally.
    # The main server is responsible for handling reorders; this service only exposes suggestions to the frontend.
    'reorder_suggestions': [],
}

LOCK = threading.Lock()

# Utility functions

def backup_csv():
    if os.path.exists(CSV_PATH):
        backup_path = CSV_PATH + f'.bak.{datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")}'
        shutil.copy2(CSV_PATH, backup_path)
        print(f'Backed up CSV to {backup_path}')


def save_csv():
    """Persist current dataframe to CSV atomically."""
    tmp = CSV_PATH + '.tmp'
    state['df'].to_csv(tmp, index=False)
    os.replace(tmp, CSV_PATH)


def validate_and_prepare_df(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure required columns exist; if missing, attempt best-effort migration with defaults and back up original CSV."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        print('Warning: CSV missing required columns:', missing)
        backup_csv()
        # Try to map commonly used alternative column names
        col_map = {}
        alternatives = {
            'Product_ID': ['ProductID', 'ID'],
            'Product_Name': ['ProductName', 'Name'],
            'Catagory': ['Category', 'Cat'],
            'Stock_Quantity': ['StockQuantity', 'Stock', 'Quantity'],
            'Unit_Price': ['UnitPrice', 'Price'],
            'Sales_Volume': ['SalesVolume', 'Sales_Vol'],
            'Inventory_Turnover_Rate': ['InventoryTurnoverRate', 'TurnoverRate']
        }
        for target, alts in alternatives.items():
            if target not in df.columns:
                for a in alts:
                    if a in df.columns:
                        col_map[a] = target
                        break
        if col_map:
            df = df.rename(columns=col_map)
            print('Auto-merged columns using', col_map)
        # Add missing columns with defaults
        for c in REQUIRED_COLUMNS:
            if c not in df.columns:
                if c in ['Sales_Volume', 'Inventory_Turnover_Rate', 'Stock_Quantity', 'Reorder_Level', 'Reorder_Quantity', 'Unit_Price']:
                    df[c] = 0
                else:
                    df[c] = ''
        # Ensure proper dtypes
        df['Stock_Quantity'] = pd.to_numeric(df['Stock_Quantity'], errors='coerce').fillna(0).astype(int)
        df['Unit_Price'] = pd.to_numeric(df['Unit_Price'], errors='coerce').fillna(0.0)
        df['Sales_Volume'] = pd.to_numeric(df['Sales_Volume'], errors='coerce').fillna(0).astype(int)
        df['Inventory_Turnover_Rate'] = pd.to_numeric(df['Inventory_Turnover_Rate'], errors='coerce').fillna(0.0)
    return df


def load_csv():
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f'Dataset CSV not found at {CSV_PATH}')
    df = pd.read_csv(CSV_PATH)
    df = validate_and_prepare_df(df)
    # Normalize ID column name
    if 'Product_ID' not in df.columns and 'ProductID' in df.columns:
        df = df.rename(columns={'ProductID': 'Product_ID'})
    # Enforce types
    df['Stock_Quantity'] = pd.to_numeric(df['Stock_Quantity'], errors='coerce').fillna(0).astype(int)
    df['Unit_Price'] = pd.to_numeric(df['Unit_Price'], errors='coerce').fillna(0.0)
    df['Sales_Volume'] = pd.to_numeric(df['Sales_Volume'], errors='coerce').fillna(0).astype(int)
    df['Inventory_Turnover_Rate'] = pd.to_numeric(df['Inventory_Turnover_Rate'], errors='coerce').fillna(0.0)
    # Fill Status
    if 'Status' not in df.columns:
        df['Status'] = 'OK'
    return df


def stock_status(qty: int):
    if qty <= 0:
        return 'Out of Stock'
    if qty <= 10:
        return 'Low Stock'
    return 'In Stock'


def predict_demand(row):
    # Simple deterministic formula: base demand = Sales_Volume * (1 + turnover_rate)
    # scaled to per-day expected demand
    base = row.get('Sales_Volume', 0)
    turnover = row.get('Inventory_Turnover_Rate', 0)
    predicted = base * (1 + turnover) / max(1, 7)  # assume Sales_Volume measured weekly; normalize
    confidence = min(1.0, turnover / 2.0 + min(1.0, base / 100.0))
    return float(predicted), float(round(confidence, 3))


def evaluate_reorders(simulation_day):
    """Generate reorder suggestions (deterministic) but DO NOT send them to any external service.

    The main server is expected to consume and act on these suggestions. We store suggestions in-memory for frontend polling.
    """
    events = []
    df = state['df']
    for idx, row in df.iterrows():
        try:
            stock_q = int(row.get('Stock_Quantity', 0))
            reorder_level = int(row.get('Reorder_Level', 0))
        except Exception:
            stock_q = int(pd.to_numeric(row.get('Stock_Quantity', 0), errors='coerce') or 0)
            reorder_level = int(pd.to_numeric(row.get('Reorder_Level', 0), errors='coerce') or 0)

        if stock_q <= reorder_level:
            qty_field = row.get('Reorder_Quantity', 0)
            quantity = int(qty_field) if qty_field and int(qty_field) > 0 else max(50, stock_q * 2)
            predicted, confidence = predict_demand(row)

            # urgency logic (explainable and deterministic)
            if confidence >= 0.8 or stock_q <= max(1, reorder_level // 2):
                urgency = 'HIGH'
            elif confidence >= 0.5:
                urgency = 'MEDIUM'
            else:
                urgency = 'LOW'

            ev = {
                'event': 'REORDER_SUGGESTION',
                'product_id': str(row.get('Product_ID')),
                'product_name': row.get('Product_Name', ''),
                'current_stock': stock_q,
                'predicted_demand': float(round(predicted, 3)),
                'reorder_quantity': int(quantity),
                'urgency': urgency,
                'confidence': float(round(confidence, 3)),
                'supplier': row.get('Supplier_Name', ''),
                'reason': 'Low Stock',
                'simulation_day': simulation_day
            }

            events.append(ev)
            logger.info('Reorder suggestion generated: %s', ev)

    # Add to in-memory suggestion store (no external sends)
    state['reorder_suggestions'].extend(events)
    return events


# Routes

@app.route('/', methods=['GET'])
def root():
    with LOCK:
        count = len(state['df']) if state.get('df') is not None else 0
        return jsonify({'status': 'ok', 'products': count})


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})


@app.route('/products', methods=['GET'])
def get_products():
    with LOCK:
        df = state['df']
        products = []
        for _, row in df.iterrows():
            pid = str(row.get('Product_ID'))
            name = row.get('Product_Name')
            cat = row.get('Catagory')
            price = float(row.get('Unit_Price', 0.0))
            stock = int(row.get('Stock_Quantity', 0))
            status = stock_status(stock)
            products.append({
                'product_id': pid,
                'name': name,
                'category': cat,
                'price': price,
                'current_stock': stock,
                'stock_status': status
            })
        return jsonify(products)


@app.route('/order', methods=['POST'])
def post_order():
    body = request.get_json(force=True)
    pid = body.get('product_id')
    qty = int(body.get('quantity', 0))
    if not pid or qty <= 0:
        return jsonify({'error': 'invalid payload'}), 400

    with LOCK:
        df = state['df']
        mask = df['Product_ID'].astype(str) == str(pid)
        if not mask.any():
            return jsonify({'error': 'product not found'}), 404
        idx = df.index[mask][0]
        stock = int(df.at[idx, 'Stock_Quantity'])
        if stock < qty:
            return jsonify({'error': 'insufficient stock', 'available': stock}), 400
        # Deduct stock
        df.at[idx, 'Stock_Quantity'] = stock - qty
        # Increment sales volume
        df.at[idx, 'Sales_Volume'] = int(df.at[idx, 'Sales_Volume']) + qty
        # Update turnover rate (simple ratio)
        # Inventory_Turnover_Rate = Sales_Volume / max(1, average inventory). For demo compute rolling ratio
        avg_inventory = max(1, (stock + df.at[idx, 'Stock_Quantity']) / 2)
        df.at[idx, 'Inventory_Turnover_Rate'] = round(df.at[idx, 'Sales_Volume'] / avg_inventory, 3)
        # Update Status
        df.at[idx, 'Status'] = stock_status(int(df.at[idx, 'Stock_Quantity']))
        # Persist
        save_csv()
        state['total_orders'] += 1
        # Trigger prediction & reorder evaluation for this product
        events = evaluate_reorders(state['days_elapsed'])

    return jsonify({'ok': True, 'product_id': pid, 'quantity': qty, 'reorder_events': events})


@app.route('/simulate/day', methods=['POST'])
def simulate_day():
    """Simulate deterministic demand for one business day."""
    with LOCK:
        df = state['df']
        state['days_elapsed'] += 1
        day = state['days_elapsed']
        # Deterministic pressure: for each product, demand = floor(predicted_demand), where predicted_demand is based on Sales_Volume and turnover
        total_reductions = []
        for idx, row in df.iterrows():
            predicted, conf = predict_demand(row)
            demand = int(predicted)  # deterministic
            if demand <= 0:
                continue
            old_stock = int(row['Stock_Quantity'])
            reduction = min(old_stock, demand)
            df.at[idx, 'Stock_Quantity'] = old_stock - reduction
            # We treat these simulated sales as increasing Sales_Volume as well (for momentum)
            df.at[idx, 'Sales_Volume'] = int(df.at[idx, 'Sales_Volume']) + reduction
            df.at[idx, 'Inventory_Turnover_Rate'] = round(df.at[idx, 'Sales_Volume'] / max(1, (old_stock + df.at[idx, 'Stock_Quantity']) / 2), 3)
            df.at[idx, 'Status'] = stock_status(int(df.at[idx, 'Stock_Quantity']))
            if reduction > 0:
                total_reductions.append({'product_id': str(row['Product_ID']), 'reduced': reduction})
        # Persist
        save_csv()
        # Re-evaluate reorders across catalog
        events = evaluate_reorders(day)

    return jsonify({'day': day, 'reductions': total_reductions, 'reorder_events': events})


@app.route('/simulation/status', methods=['GET'])
def simulation_status():
    with LOCK:
        df = state['df']
        products_at_risk = df[df['Stock_Quantity'] <= df['Reorder_Level']]
        return jsonify({
            'days_elapsed': state['days_elapsed'],
            'total_orders': state['total_orders'],
            'products_at_risk': products_at_risk[['Product_ID', 'Product_Name', 'Stock_Quantity', 'Reorder_Level']].to_dict(orient='records'),
            'active_reorder_alerts': state['reorder_events']
        })


@app.route('/admin/upload', methods=['POST'])
def admin_upload():
    """Upload a new CSV dataset. Validation: must contain all REQUIRED_COLUMNS. Replaces dataset atomically and reloads in-memory DataFrame."""


@app.route('/webhooks/reorders', methods=['GET'])
def webhooks_reorders():
    """Return in-memory reorder suggestions for frontend polling (no external sends).

    Query parameters:
      - since_day (int) : return suggestions with simulation_day >= since_day
    """
    with LOCK:
        events = list(state.get('reorder_suggestions', []))
        since = request.args.get('since_day', default=None, type=int)
        if since is not None:
            events = [e for e in events if e.get('simulation_day', 0) >= since]
        return jsonify({'count': len(events), 'events': events})


    if 'file' not in request.files:
        return jsonify({'error': 'no file provided'}), 400
    file = request.files['file']
    if not file or file.filename == '':
        return jsonify({'error': 'empty filename'}), 400
    try:
        # Read uploaded CSV into DataFrame
        df_new = pd.read_csv(file)
    except Exception as e:
        return jsonify({'error': 'failed to parse CSV', 'details': str(e)}), 400

    # Validate required columns - do NOT auto-add here; reject if missing
    missing = [c for c in REQUIRED_COLUMNS if c not in df_new.columns]
    if missing:
        return jsonify({'error': 'missing_columns', 'missing': missing}), 400

    # Persist uploaded dataset atomically
    try:
        backup_csv()
        tmp = CSV_PATH + '.tmp'
        df_new.to_csv(tmp, index=False)
        os.replace(tmp, CSV_PATH)
        # Reload into memory (ensures consistent typing & any minor normalization)
        state['df'] = load_csv()
        # Update original snapshot so Reset returns to the newly uploaded dataset
        state['original_df'] = state['df'].copy()
        preview = state['df'].head(5).to_dict(orient='records')
        print(f'Admin upload: replaced dataset with {file.filename}')
        return jsonify({'ok': True, 'preview': preview})
    except Exception as e:
        return jsonify({'error': 'failed to save uploaded CSV', 'details': str(e)}), 500


@app.route('/simulate/reset', methods=['POST'])
def simulate_reset():
    """Reset simulation state to original snapshot captured at server startup or after last admin upload."""
    with LOCK:
        if state.get('original_df') is None:
            return jsonify({'error': 'no original snapshot available'}), 500
        state['df'] = state['original_df'].copy()
        state['days_elapsed'] = 0
        state['total_orders'] = 0
        state['reorder_events'] = []
        # persist the reset to disk
        save_csv()
        return jsonify({'ok': True, 'message': 'simulation reset', 'products': len(state['df'])})


if __name__ == '__main__':
    try:
        print('Loading dataset from', CSV_PATH)
        state['df'] = load_csv()
        # Keep an original snapshot to support 'reset simulation'
        state['original_df'] = state['df'].copy()
        print('Loaded', len(state['df']), 'products')
    except Exception as e:
        print('Fatal error loading CSV:', e)
        raise

    # Run dev server (disable reloader to avoid parent exit codes in some environments)
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
