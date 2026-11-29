from datetime import datetime, timezone
from enum import Enum
import sqlite3

class StockAction(str, Enum):
    CREATE = 'CREATE'
    RESTOCK = 'RESTOCK'
    SALE = 'SALE'
    ADJUSTMENT = 'ADJUSTMENT'
    RECONCILIATION = 'RECONCILIATION'

# TO DO
#def book_check():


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
#def displ_stock(): TO DO
