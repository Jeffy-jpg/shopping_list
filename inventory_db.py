import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "inventory.db"

def init_db():
    with sqlite3.connect(DB_FILE) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS categories(
                name TEXT PRIMARY KEY)
            """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                name TEXT NOT NULL,
                date_added TEXT NOT NULL, 
                quantity INTEGER,
                price REAL,
                low_stock INTEGER DEFAULT 0)        
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS item_history(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                item_name TEXT,
                category TEXT,
                action TEXT,
                quantity_change INTEGER,
                new_quantity INTEGER, 
                comment TEXT,
                logged_at TEXT)
        """)

        count  = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO categories (name) VALUES (?)", 
                [("Groceries",), ("Hardware",)]
            )

# CATEGORY QUERIES
def get_categories():
    with sqlite3.connect(DB_FILE) as conn:
        rows = conn.execute("SELECT name FROM categories").fetchall()
        return [row[0] for row in rows]


def add_category(name): 
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("INSERT OR IGNORE INTO categories (name) VALUES (?)", (name,))
        
def delete_category(name):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as conn:
        items = conn.execute("SELECT id, name, quantity FROM inventory WHERE category = ?",
                              (name,)).fetchall()
        for item_id, item_name, qty, in items:           
            conn.execute("""    
                INSERT INTO item_history (item_id, item_name, category, action,
                quantity_change, new_quantity, comment, logged_at)
                VALUES(?,?,?,?,?,?,?,?)""",
                 (item_id, item_name, name,
                  "Category Deleted", -qty, 0, f"Category '{name}' deleted", now))
        conn.execute("DELETE FROM inventory WHERE category = ?", (name,))
        conn.execute("DELETE FROM categories WHERE name = ?", (name,))


#INVENTORY QUERIES
def get_items_by_category(category):
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM inventory WHERE category = ?", (category,)
        ).fetchall()
    return[dict(row) for row in rows]

def get_item_by_id(item_id):
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM inventory WHERE id = ?", (item_id,)
        ).fetchone()
    return dict(row) if row else None

def get_last_modified(item_id):
    with sqlite3.connect(DB_FILE) as conn:
        row = conn.execute(
            "SELECT MAX(logged_at) FROM item_history WHERE item_id = ?", 
            (item_id,)
        ).fetchone()
    return row [0] if row and row[0] else None

def get_all_items():
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        rows =  conn.execute("SELECT * FROM inventory ORDER by category, name").fetchall()
    return [dict(row) for row in rows]

def find_item_by_name(name, exclude_id=None):
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        if exclude_id is not None:
            rows = conn.execute(
                "SELECT * FORM  inventory WHERE LOWER(TRIM(name)) = LOWER(TRIM(?)) and id !=?",
                (name, exclude_id)
            ).fetchall()

        else: 
            rows = conn.execute(
                "SELECT * FROM inventory WHERE LOWER (TRIM(name)) = LOWER(TRIM(?))",
                (name,)
            ).fetchall()
    return [dict(row) for row in rows]

def add_item(category, name, quantity, price, low_stock=0, date_created = None):
    now = date_created or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute("INSERT OR IGNORE INTO categories (name) VALUES (?)", (category,))
        cur.execute("""
            INSERT INTO inventory (category, name, date_added, quantity, price, low_stock)
            VALUES(?,?,?,?,?,?)""",
            (category, name, now, quantity, price, low_stock ))

        new_id = cur.lastrowid

        cur.execute("""
            INSERT INTO item_history(item_id, item_name, category, action, quantity_change, new_quantity,
            comment, logged_at)
            VALUES(?,?,?,?,?,?,?,?)""",
            (new_id, name, category, "Initial Stock", quantity, quantity, "Item added to inventory", now))
    return new_id

def update_item(item_id, new_name, old_qty, new_qty, new_price, low_stock=0):
    now = now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as conn:
        row = conn.execute("SELECT category FROM inventory WHERE id = ?", (item_id,)).fetchone()
        category = row[0] if row else ""

        conn.execute("""
            UPDATE inventory
            SET name = ?, quantity = ?, price = ?, low_stock = ?
            WHERE id = ?""",
            (new_name, new_qty, new_price, low_stock, item_id))

        diff = new_qty - old_qty
        method = "Manual Adjust" if diff != 0 else "Details Updated"
        conn.execute("""
            INSERT INTO item_history
            (item_id, item_name, category, action, quantity_change, new_quantity, comment, logged_at)
            VALUES(?,?,?,?,?,?,?,?)""", (item_id, new_name, category, method,
                                          diff, new_qty, "User Update", now))

def delete_item(item_id):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as conn:
        row = conn.execute("SELECT name, category, quantity FROM inventory WHERE id = ?", 
                           (item_id,)).fetchone()
        if row:
            item_name, category, qty = row
            conn.execute("""
                INSERT INTO item_history (item_id, item_name, category, action,
                quantity_change, new_quantity, comment, logged_at)
                 VALUES(?,?,?,?,?,?,?,?)""",
                 (item_id, item_name, category, "Deleted", -qty, 0, "Item deleted from inventory", now))
        conn.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
       
