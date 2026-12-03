from datetime import datetime, timezone
from enum import Enum
import sqlite3
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "inventory.db"

conn = sqlite3.connect(DB_PATH)

class StockAction(str, Enum):
    CREATE = 'CREATE'
    RESTOCK = 'RESTOCK'
    SALE = 'SALE'
    ADJUSTMENT = 'ADJUSTMENT'
    RECONCILIATION = 'RECONCILIATION'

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

        #print([tuple(r) for r in cur.execute("PRAGMA database_list").fetchall()])
        #print([dict(r) for r in cur.execute("PRAGMA table_info(item_history)").fetchall()])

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
    inven_by_name: dict[str, dict] = {}
    for row in inventory_rows:
        if row['name'] is None:
            continue
        key = str(row['name']).strip()
        if key in inven_by_name:
            ex_category = inven_by_name[key].get('category' or '').strip().lower()
            cur_category = (row.get('category') or '').strip().lower()
            if ex_category == cur_category:
                discrepancies.append(
                    {
                        'item_key': key,
                        'name': row['name'],
                        'category':row['category'],
                        'reason': 'duplicate inventory name',
                        'inventory_qty': row['quantity'],
                        'history_new_figure': None,
                    }
                )
                continue
        inven_by_name[key] = dict(row)

    #create keyed dictionary for history entries
    hist_by_key: dict[str, dict] = {}
    for row in latest_history_rows:
        if row['item_name'] is None:
            continue
        key = str(row['item_name']).strip()
        hist_by_key[key] = dict(row)

    #ensure all items from inventory table have an existing entry in history table
    for item_key, inv in inven_by_name.items():
        hist = hist_by_key.get(item_key)
        if hist is None:
            discrepancies.append(
                {
                    'item_key': item_key,
                    'name': inv['name'],
                    'category': inv['category'],
                    'reason': 'missing from history table',
                    'inventory_qty': inv['quantity'],
                    'history_new_figure': None,
                }
            )
            continue
        
        #ensure stock in inventory table matches final stock figure in last history entry for each item
        if inv['quantity'] != hist['new_figure']:
            discrepancies.append(
                {
                    'item_key': item_key,
                    'name': inv['name'],
                    'category': inv['category'],
                    'reason': 'quantity mismatch',
                    'inventory_qty': inv['quantity'],
                    'history_new_figure': hist['new_figure'],
                }
            )

    #ensure all items in history table exist in inventory table
    for item_key, hist in hist_by_key.items():
        if item_key not in inven_by_name:
            discrepancies.append(
                {
                    'item_key': item_key,
                    'name': hist['item_name'],
                    'category': hist['category'],
                    'reason': 'missing from inventory table',
                    'inventory_qty': None,
                    'history_new_figure': hist['new_figure']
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
            SELECT id, item_id, item_name, category, adj_method, difference, new_figure, comment, date_updated
            FROM item_history
            ORDER BY id DESC
            """
        ).fetchall()

    categories = [str(r["name"]).strip() for r in cat_rows if r["name"]]
    unique_categories = ["All", *dict.fromkeys(categories)]
    rows = [dict(r) for r in history_rows]
    return rows, unique_categories


#desc=book_check()
#print(desc)