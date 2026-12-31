
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "zerobite.db"


def get_db_connection():

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    return conn


def init_db():

    conn = get_db_connection()

    # Existing Inventory Table

    conn.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity REAL NOT NULL CHECK(quantity >= 0),
            unit TEXT NOT NULL,
            added_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL
        )
    """)

    # New Sustainability Table

    conn.execute("""
        CREATE TABLE IF NOT EXISTS sustainability (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            food_name TEXT NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            action TEXT NOT NULL
                CHECK(action IN ('Saved', 'Wasted')),
            recorded_date TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

    print("ZeroBite AI Database Ready!")


if __name__ == "__main__":
    init_db()
