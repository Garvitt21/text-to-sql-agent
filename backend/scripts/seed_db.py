"""Builds a small e-commerce SQLite db for the demo. Deterministic (fixed seed)."""
import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "shop.db"

SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    country TEXT NOT NULL,
    signup_date DATE NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date DATE NOT NULL,
    status TEXT NOT NULL  -- completed, shipped, cancelled, refunded
);
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL
);
"""

COUNTRIES = ["USA", "India", "Germany", "UK", "Canada", "Brazil", "Australia", "France"]
FIRST = ["Aarav", "Maya", "Liam", "Sofia", "Noah", "Priya", "Ethan", "Chloe", "Rohan", "Emma",
         "Lucas", "Ananya", "Oliver", "Isha", "Mateo", "Zoe", "Karan", "Mia", "Leo", "Nina"]
LAST = ["Sharma", "Smith", "Mueller", "Patel", "Brown", "Silva", "Jones", "Dubois", "Singh",
        "Garcia", "Khan", "Taylor", "Rossi", "Wilson", "Nair"]
PRODUCTS = [
    ("Wireless Mouse", "Electronics", 24.99), ("Mechanical Keyboard", "Electronics", 89.0),
    ("USB-C Hub", "Electronics", 39.5), ("Noise Cancelling Headphones", "Electronics", 199.0),
    ("Webcam HD", "Electronics", 59.0), ("Yoga Mat", "Sports", 29.0),
    ("Dumbbell Set", "Sports", 75.0), ("Running Shoes", "Sports", 110.0),
    ("Water Bottle", "Sports", 15.5), ("Desk Lamp", "Home", 34.0),
    ("Coffee Maker", "Home", 69.0), ("Throw Blanket", "Home", 27.0),
    ("Air Purifier", "Home", 149.0), ("Python Cookbook", "Books", 45.0),
    ("SQL in 10 Minutes", "Books", 22.0), ("Sci-Fi Anthology", "Books", 18.0),
    ("Notebook 3-pack", "Stationery", 9.5), ("Gel Pens", "Stationery", 6.0),
]
STATUSES = ["completed"] * 8 + ["shipped"] * 3 + ["cancelled"] * 2 + ["refunded"]


def build(path: Path = DB_PATH) -> None:
    rng = random.Random(42)
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)

    start = date(2024, 1, 1)
    customers = []
    for i in range(1, 121):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        signup = start + timedelta(days=rng.randint(0, 400))
        customers.append((i, name, f"user{i}@example.com", rng.choice(COUNTRIES), signup.isoformat()))
    con.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", customers)
    con.executemany(
        "INSERT INTO products VALUES (?,?,?,?)",
        [(i + 1, n, c, p) for i, (n, c, p) in enumerate(PRODUCTS)],
    )

    item_id = 1
    for order_id in range(1, 801):
        cust = rng.choice(customers)
        signup = date.fromisoformat(cust[4])
        order_date = signup + timedelta(days=rng.randint(0, 500))
        con.execute(
            "INSERT INTO orders VALUES (?,?,?,?)",
            (order_id, cust[0], order_date.isoformat(), rng.choice(STATUSES)),
        )
        for _ in range(rng.randint(1, 4)):
            pid = rng.randint(1, len(PRODUCTS))
            con.execute(
                "INSERT INTO order_items VALUES (?,?,?,?,?)",
                (item_id, order_id, pid, rng.randint(1, 3), PRODUCTS[pid - 1][2]),
            )
            item_id += 1
    con.commit()
    con.close()
    print(f"Seeded {path}")


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else DB_PATH)
