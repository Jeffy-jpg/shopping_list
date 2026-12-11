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
                SELECT item_id, MAX(id) AS max_id
                FROM item_history
                GROUP BY item_id
            ) latest
                ON h.item_id = latest.item_id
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
                    'history_qty': None,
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
                    'history_qty': None,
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
                    'reason': 'deleted in history but still in inventory',
                    'inventory_qty': inv['quantity'],
                    'history_qty': hist['new_quantity'],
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
                    'history_qty': hist['new_quantity'],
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
                    'history_qty': hist['new_quantity']
                }
            )

    return discrepancies

def now() -> str:
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def insert_history(
    cur: sqlite3.Cursor,
    *,
    item_id: int | None,
    item_name: str,
    category: str,
    action: str,
    quantity_change: int,
    new_quantity: int,
    comment: str,
    logged_at: str,
) -> None:
    cur.execute(
        """
        INSERT INTO item_history(
        item_id, item_name, category, action, quantity_change, new_quantity, comment, logged_at
        )
        VALUES(?,?,?,?,?,?,?,?)
        """,
        (
            item_id,
            item_name,
            category,
            action,
            quantity_change,
            new_quantity,
            comment,
            logged_at
        ),
    )

def resolve_qty_mismatch(item_id: int, direction: str, inventory_qty: int, history_qty)->None:
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        row = cur.execute('SELECT name, category, quantity FROM inventory WHERE id = ?', (item_id,)).fetchone()
        if row is None:
            return

        if direction== 'to_history':
            delta = int(inventory_qty) - int(history_qty)
            insert_history(
                cur,
                item_id=item_id,
                item_name=row['name'],
                category=row['category'],
                action='Reconcile',
                quantity_change=delta,
                new_quantity=int(inventory_qty),
                comment=f'Reconciled history ({history_qty}) to match inventory ({inventory_qty})',
                logged_at=now,
            )
        elif direction == 'to_inventory':
            cur.execute('UPDATE inventory SET quantity = ? WHERE id = ?', (int(history_qty), item_id))

def resolve_missing_hist(item_id: int, direction: str, inventory_qty: int)-> None:
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        row = cur.execute('SELECT name, category, quantity FROM inventory WHERE ID = ?', (item_id,)).fetchone()
        if row is None:
            return

        if direction == 'to_history':
            qty = int(row['quantity'] if row['quantity'] is not None else inventory_qty)
            insert_history(
                cur,
                item_id=item_id,
                item_name=row['name'],
                category=row['category'],
                action='Reconcile',
                quantity_change=qty,
                new_quantity=qty,
                comment='Added missing history baseline for existing inventory item',
                logged_at=now,
            )
        elif direction == 'to_inventory':
            cur.execute('DELETE FROM inventory WHERE id = ?', (item_id,))
    
def resolve_missing_inven(
        item_id: int,
        direction: str,
        name: str,
        category: str,
        history_qty: int | None,
        price: float = 0.0,
        low_stock: int = 0,
)-> None:
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    qty = int(history_qty or 0)
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()

        if direction == 'to_history':
            insert_history(
                cur,
                item_id=item_id,
                item_name=name,
                category=category,
                action='Deleted',
                quantity_change=-qty,
                new_quantity=0,
                comment='Marked missing inventory item as deleted in history',
                logged_at=now,
            )
        elif direction == 'to_inventory':
            cur.execute(
                """
                INSERT INTO inventory (category, name, date_added, quantity, price, low_stock)
                VALUES (?,?,?,?,?,?)
                """,
                (category, name, now, qty, price, low_stock),
            )
            restored_id = cur.lastrowid

            if item_id is not None and item_id != restored_id:
                insert_history(
                    cur,
                    item_id=item_id,
                    item_name=name,
                    category=category,
                    action='Deleted',
                    quantity_change=0,
                    new_quantity=0,
                    comment=f'Superseded on restore; new inventory item_id={restored_id}',
                    logged_at=now,
                )

            insert_history(
                cur,
                item_id=restored_id,
                item_name=name,
                category=category,
                action='Restored',
                quantity_change=qty,
                new_quantity=qty,
                comment=f'Restored item to inventory from history (prior item_id={item_id})',
                logged_at=now,
            )
    
def resolve_del_in_hist_still_in_invent(item_id: int, direction: str, inventory_qty: int)->None:
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    qty = int(inventory_qty or 0)
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        row = cur.execute('SELECT name, category, quantity FROM inventory WHERE id = ?', (item_id,)).fetchone()
        if row is None:
            return

        actual_qty = int(row['quantity'] if row['quantity'] is not None else qty)
        if direction == 'to_history':
            insert_history(
                cur,
                item_id=item_id,
                item_name=row['name'],
                category=row['category'],
                action='Restored',
                quantity_change=actual_qty,
                new_quantity=actual_qty,
                comment='Re-activated item in history to match active inventory row',
                logged_at=now,
            )
        elif direction == 'to_inventory':
            cur.execute('DELETE FROM inventory WHERE id = ?', (item_id,))

def resolve_dupl_inven_keep_current(item_id: int)-> None:
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        row = cur.execute('SELECT id, name, category, quantity FROM inventory WHERE id = ?', (item_id,)).fetchone()
        if row is None:
            return

        cur.execute('Delete FROM inventory WHERE id = ?', (item_id,))
        insert_history(
            cur,
            item_id=item_id,
            item_name=row['name'],
            category=row['category'],
            action='Reconcile',
            quantity_change=-int(row['quantity'] or 0),
            new_quantity=0,
            comment=f'Removed duplicate inventory row_id={item_id}',
            logged_at=now,
        )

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