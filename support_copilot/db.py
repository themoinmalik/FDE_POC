"""Sample customer database (SQLite). Messy-ish fake data for the prototype."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "support.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY, name TEXT, email TEXT, tier TEXT
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER, product TEXT, amount REAL,
    status TEXT, ordered_on TEXT, delivered_on TEXT, final_sale INTEGER DEFAULT 0,
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER, subject TEXT,
    body TEXT, status TEXT DEFAULT 'open'
);
"""

CUSTOMERS = [
    (1, "Asha Verma", "asha@example.com", "gold"),
    (2, "Rahul Mehta", "rahul@example.com", "standard"),
    (3, "Priya Nair", "priya@example.com", "standard"),
]
ORDERS = [
    (1001, 1, "Wireless Headphones", 89.99, "delivered", "2026-12-01", "2026-12-06", 0),
    (1002, 1, "Laptop Stand", 45.00, "shipped", "2026-12-10", None, 0),
    (1003, 2, "Gaming Monitor", 450.00, "delivered", "2026-11-05", "2026-11-10", 0),
    (1004, 2, "Clearance Backpack", 30.00, "delivered", "2026-12-02", "2026-12-07", 1),
    (1005, 3, "Mechanical Keyboard", 120.00, "delivered", "2026-12-08", "2026-12-12", 0),
]


def connect(path: Path = DB_PATH) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def seed(path: Path = DB_PATH) -> None:
    """(Re)create the database with sample data."""
    if path != Path(":memory:") and path.exists():
        path.unlink()
    conn = connect(path)
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO customers VALUES (?,?,?,?)", CUSTOMERS)
    conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?)", ORDERS)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    seed()
    print(f"Seeded {DB_PATH}")
