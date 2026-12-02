from datetime import datetime, timezone
from enum import Enum
import sqlite3

DB_FILE = "inventory.db"

class StockAction(str, Enum):
    CREATE = 'CREATE'
    RESTOCK = 'RESTOCK'
    SALE = 'SALE'
    ADJUSTMENT = 'ADJUSTMENT'
    RECONCILIATION = 'RECONCILIATION'

# crosscheck inventory quantities against latest history quantity per item for discrepancies
def book_check(DB_FILE: str) -> list[dict]:

    discrepancies = []

    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        inventory_rows = cur.execute(
            """
            SSELECT id, name, quantity
            FROM inventory
            """
        ).fetchall()

        latest_history_rows = cur.execute(
            """
            SELECT h.*
            INNER JOIN(
                SELECT item_id, MAX(id) AS max_id
                FROM item_history
                GROUP BY item_id
            ) lastest
                ON h.item_id = lates.item_id
                AND h.id = latest.max_id
            """
        ).fetchall()

    inven_by_name: dict[str, dict] = {}
    for row in inventory_rows:
        if row['name'] is None:
            continue
        key = str(row['name']).strip()
        if key in inven_by_name:
            discrepancies.append(
                {
                    'item_key': key,
                    'name': row['name'],
                    'reason': 'duplicate inventory name',
                    'inventory_qty': row['quantity'],
                    'history_new_figure': None,
                }
            )
            continue
        inven_by_name[key] = dict(row)

    hist_by_key: dict[str, dict] = {}
    for row in latest_history_rows:
        if row['item_id'] is None:
            continue
        key = str(row['item_id']).strip()
        hist_by_key[key] = dict(row)

    for item_key, inv in inven_by_name.items():
        hist = hist_by_key.get(item_key)
        if hist is None:
            discrepancies.append(
                {
                    'item_key': item_key,
                    'name': inv['name'],
                    'reason': 'missing from history table',
                    'inventory_qty': inv['quantity'],
                    'history_new_figure': None,
                }
            )
            continue

        if inv['quantity'] != hist['new_figure']:
            discrepancies.append(
                {
                    'item_key': item_key,
                    'name': inv['name'],
                    'reason': 'quantity mismatch',
                    'inventory_qty': inv['quantity'],
                    'history_new_figure': hist['new_figure'],
                }
            )

    for item_key, hist in hist_by_key.items():
        if item_key not in inven_by_name:
            discrepancies.append(
                {
                    'item_key': item_key,
                    'name': inv['name'],
                    'reason': 'missing from inventory table',
                    'inventory_qty': None,
                    'history_new_figure': hist['new_figure']
                }
            )

    return discrepancies

#insert history entry each time stock is created or quantity changed
def record_history(
        conn: sqlite3.Connection,
        item_id: int,
        delta: int,
        result_quantity: int,
        action_type: StockAction | str,
        description: str = '',
        timestamp: str | None = None
) -> int:
    """Append a single stock change transaction to the history table
    
    Expects 'conn' to be an active connection managed by calling stock adjustment function to ensure stock update
    and history entry happen simultaneously"""

    if delta == 0 and StockAction(action_type) != StockAction.CREATE:
        raise ValueError("if action_type is not CREATE delta cannot be 0")

    if result_quantity < 0:
        raise ValueError("result_quantity cannot be negative")

    norm_action = StockAction(action_type).value
    entry_timestamp = timestamp or datetime.now(timezone.utc).isoformat()

    cursor = conn.execute(
        """
        INSERT INTO history(
            item_id,
            action_type,
            delta,
            result_quantity,
            description,
            timestamp
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (item_id,
         norm_action,
         delta,
         result_quantity,
         description.strip(),
         entry_timestamp)
    )
    return cursor.lastrowid

# TO DO
#def displ_stock(): (fetch and display history)