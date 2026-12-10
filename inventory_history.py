from datetime import datetime, timezone
import sqlite3
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "inventory.db"

conn = sqlite3.connect(DB_PATH)

# crosscheck inventory quantities against latest history quantity per item for discrepancies
def book_check() -> list[dict]:

    discrepancies = []

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        inventory_rows = cur.execute(
            """
            SELECT id, name, category, quantity
            FROM inventory
            """
        ).fetchall()

        #fetch exclusively latest history entry for each unique item
        latest_history_rows = cur.execute(
            """
            SELECT h.*
            from item_history h
            INNER JOIN(
                SELECT item_name, MAX(id) AS max_id
                FROM item_history
                GROUP BY item_name
            ) latest
                ON h.item_name = latest.item_name
                AND h.id = latest.max_id
            """
        ).fetchall()

    #create keyed dictionary from inventory list and double check no duplicate items are present in the process
    seen_name_cat: set[tuple[str, str]] = set()
    inven_by_id: dict[int, dict] = {}

    for row in inventory_rows:
        if row['name'] is None:
            continue

        row_dict = dict(row)
        name_key = str(row['name']).strip()
        cat_key = (row_dict.get('category') or '').strip().lower()
        pair_key = (name_key.lower(), cat_key)

        if pair_key in seen_name_cat:
            discrepancies.append(
                {
                    'item_key': row_dict['id'],
                    'name': row_dict['name'],
                    'category':row_dict['category'],
                    'reason': 'duplicate inventory name',
                    'inventory_qty': row_dict['quantity'],
                    'history_quantity': None,
                }
            )
            continue
        seen_name_cat.add(pair_key)
        inven_by_id[row['id']] = row_dict

    #create keyed dictionary for history entries
    hist_by_id: dict[int, dict] = {}
    for row in latest_history_rows:
        if row['item_id'] is None:
            continue
        hist_by_id[int(row['item_id'])] = dict(row)

    #ensure all items from inventory table have an existing entry in history table
    for item_id, inv in inven_by_id.items():
        hist = hist_by_id.get(item_id)
        if hist is None:
            discrepancies.append(
                {
                    'item_key': item_id,
                    'name': inv['name'],
                    'category': inv['category'],
                    'reason': 'missing from history table',
                    'inventory_qty': inv['quantity'],
                    'history_quantity': None,
                }
            )
            continue

        #ensure all items where the recent history entry lists it as deleted have been removed from the inventory table
        action = (hist.get('action') or '').strip().lower()
        if action == 'deleted':
            discrepancies.append(
                {
                    'item_key': item_id,
                    'name': inv['name'],
                    'category': inv['category'],
                    'reason': 'listed as deleted in history but still in inventory',
                    'inventory_qty': inv['quantity'],
                    'history_quantity': hist['new_quantity'],
                }
            )
            continue
        
        #ensure stock in inventory table matches final stock figure in last history entry for each item
        if inv['quantity'] != hist['new_quantity']:
            discrepancies.append(
                {
                    'item_key': item_id,
                    'name': inv['name'],
                    'category': inv['category'],
                    'reason': 'quantity mismatch',
                    'inventory_qty': inv['quantity'],
                    'history_quantity': hist['new_quantity'],
                }
            )

    #ensure all active items in history table exist in inventory table
    for item_id, hist in hist_by_id.items():
        if item_id not in inven_by_id:
            if (hist.get('action') or '').strip().lower() == 'deleted': 
                continue
            discrepancies.append(
                {
                    'item_key': item_id,
                    'name': hist['item_name'],
                    'category': hist['category'],
                    'reason': 'missing from inventory table',
                    'inventory_qty': None,
                    'history_quantity': hist['new_quantity']
                }
            )

    return discrepancies

def load_hist_and_cat() -> tuple[list[dict], list[str]]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        cat_rows = cur.execute("SELECT name FROM categories ORDER BY name").fetchall()
        history_rows = cur.execute(
            """
            SELECT id, item_id, item_name, category, action, quantity_change, new_quantity, comment, logged_at
            FROM item_history
            ORDER BY id DESC
            """
        ).fetchall()

    categories = [str(r["name"]).strip() for r in cat_rows if r["name"]]
    unique_categories = ["All", *dict.fromkeys(categories)]
    rows = [dict(r) for r in history_rows]
    return rows, unique_categories
