"""Standalone script to initialize and populate the PostgreSQL sales database.

Usage:
    POSTGRES_HOST=localhost POSTGRES_DB=sales_db POSTGRES_USER=postgres \
    POSTGRES_PASSWORD=postgres python init_db.py

Or set the env vars in your shell before running.
"""
import os
import psycopg2
import psycopg2.extras


def get_conn():
    return psycopg2.connect(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        dbname=os.environ.get("POSTGRES_DB", "sales_db"),
        user=os.environ.get("POSTGRES_USER", "postgres"),
        password=os.environ.get("POSTGRES_PASSWORD", "postgres"),
        connect_timeout=5,
        cursor_factory=psycopg2.extras.RealDictCursor,
    )


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS sales")
    cur.execute("""
        CREATE TABLE sales (
            id        SERIAL PRIMARY KEY,
            product   TEXT           NOT NULL,
            category  TEXT           NOT NULL,
            quantity  INTEGER        NOT NULL,
            price     NUMERIC(10, 2) NOT NULL,
            sale_date DATE           NOT NULL,
            region    TEXT           NOT NULL
        )
    """)

    sample_data = [
        ("Laptop Pro",      "Electronics", 5,   1299.99, "2024-01-10", "North"),
        ("Wireless Mouse",  "Electronics", 20,    29.99, "2024-01-15", "South"),
        ("Office Chair",    "Furniture",   8,    349.99, "2024-01-22", "East"),
        ("Standing Desk",   "Furniture",   4,    599.99, "2024-02-05", "West"),
        ('Monitor 27"',     "Electronics", 12,   449.99, "2024-02-14", "North"),
        ("Keyboard Mech",   "Electronics", 15,    89.99, "2024-02-20", "South"),
        ("Headphones BT",   "Electronics", 30,    79.99, "2024-03-03", "East"),
        ("Webcam HD",       "Electronics", 18,    59.99, "2024-03-11", "West"),
        ("Notebook Set",    "Stationery",  50,    12.99, "2024-03-18", "North"),
        ("Pen Pack",        "Stationery",  100,    4.99, "2024-04-02", "South"),
        ("USB Hub",         "Electronics", 25,    34.99, "2024-04-09", "East"),
        ("Desk Lamp",       "Furniture",   14,    44.99, "2024-04-17", "West"),
        ("Tablet Stand",    "Accessories", 22,    24.99, "2024-05-06", "North"),
        ("Cable Organizer", "Accessories", 40,     9.99, "2024-05-14", "South"),
        ("SSD 1TB",         "Electronics", 10,    99.99, "2024-06-01", "East"),
    ]

    cur.executemany(
        """INSERT INTO sales (product, category, quantity, price, sale_date, region)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        sample_data,
    )
    conn.commit()
    cur.close()
    conn.close()
    print(f"PostgreSQL sales table created with {len(sample_data)} rows.")
    print(f"  host={os.environ.get('POSTGRES_HOST','localhost')}  db={os.environ.get('POSTGRES_DB','sales_db')}")


if __name__ == "__main__":
    init_db()
