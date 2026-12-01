import sqlite3
from datetime import datetime

DB_FILE = "inventory.db"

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
                price REAL
                low_stock INTEGER DEFAULT 0)        
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS item_history(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                item_name TEXT,
                category TEXT,
                adj_method TEXT,
                difference INTEGER,
                new_figure INTEGER, 
                comment TEXT,
                date_updated TEXT)
        """)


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
        items = conn.execute("SELECT id, name, quantity FROM invrentory WHERE category = ?",
                              (name,)).fetchall()
        for item_id, item_name, qty, in items:           
            conn.execute("""    
                INSERT INTO item_history (item_id, item_name, category, adj_method,
                difference new_figure, comment, date_updated)
                VALUES(?,?,?,?,?,?,?,?)""",
                 (item_id, item_name, name,
                  "Category Deleted", -qty, 0, f"Category '{name}' deleted", now))
        conn.execute("DELETE FROM invetory WHERE category = ?", (name,))
        conn.execute("DELETE FROM categories WHERE name = ?", (name,))


#INVENTORY QUERIES
def get_items_by_category(category):
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM inventory WHERE category = ?", (category,)
        ).fetchall()
    return[dict(row) for row in rows]

def add_item(category, name, quantity, price, low_stock=0):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute("INSERT OR IGNORE INTO categories (name) CALUES (?)", (category,))
        cur.execute("""
            INSERT INTO inventory (category, name, date_added, quantity, price, low_stock)
            VALUES(?,?,?,?,?,?)""",
            (category, name, now, quantity, price, low_stock ))

        new_id = cur.lastrowid

        cur.execute("""
            INSERT INTO item_history(item_id, item_name, category, adj_method, difference, new_figure,
            comment, date_updated)
            VALUES(?,?,?,?,?,?,?,?)""",
            (new_id, name, category, "Initial Stock", quantity, quantity, "Item added to inventory", now))

def update_item(item_id, new_name, old_qty, new_qty, new_price, low_stock=0):
    now = now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as conn:
        row = conn.execute("SELECT category FROM inventory WHERE id = ?", (item_id)).fetchall()
        category = row[0] if row else ""

        conn.execute("""
            UPDATE inventory
            SET name = ?, quantity = ?, price = ?, low_stock = ?
            WHERE id = ?""",
            (new_name, new_qty, new_price, low_stock, item_id))

        diff = new_qty - old_qty
        if diff != 0:
            conn.execute("""
            INSERT INTO item_history
            (item_id, item_name, category, adj_method, difference, new_figure, comment, date_updated)
            VALEUS(?,?,?,?,?,?,?,?)""", (item_id, new_name, category, "Manual Adjust",
                                          diff, new_qty, "User Update", now))

def delete_item(item_id):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_FILE) as conn:
        row = conn.execute("SELECT name, category, qunatity FROM inventory WHERE id = ?", 
                           (item_id,)).fetchone()
        if row:
            item_name, category, qty = row
            conn.execute("""
                INSERT INTO item_history (item_id, item_name, category, adj_method,
                difference, new_figure, comment, date_updated)
                 VALUES(?,?,?,?,?,?,?,?)""",
                 (item_id, item_name, category, "Deleted", -qty, 0, "Item deleted from inventory", now))
        conn.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
       
def load_all():
    shopping_data = {}
    item_history = {}

    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row

        for row in conn.execute("SELECT * FROM inventory"):
            shopping_data.setdefault(row["category"], []).append({
                "name": row ["name"],
                "date_added": row["date_added"],
                "quantity": row ["quantity"],
                "price": row ["price"],
            })

        for row in conn.execute("SELECT * FROM item_history"):
            item_history.setdefault(row["item_id"], []).append({
                "adj_method": row ["adj_method"],
                "difference": row ["difference"],
                "new_figure": row ["new_figure"],
                "comment": row ["comment"],
                "date_updated": row ["date_updated"],
            })
    return shopping_data, item_history
