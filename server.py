import os
import json
import datetime
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

import psycopg2
import psycopg2.extras
from psycopg2 import sql as pgsql
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("postgres-mcp")


def get_conn() -> psycopg2.extensions.connection:
    return psycopg2.connect(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        dbname=os.environ.get("POSTGRES_DB", "sales_db"),
        user=os.environ.get("POSTGRES_USER", "postgres"),
        password=os.environ.get("POSTGRES_PASSWORD", "postgres"),
        connect_timeout=5,
        cursor_factory=psycopg2.extras.RealDictCursor,
    )


def serialize(row: dict) -> dict:
    result = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            result[k] = float(v)
        elif isinstance(v, (datetime.date, datetime.datetime)):
            result[k] = v.isoformat()
        else:
            result[k] = v
    return result


def get_valid_tables(cur) -> set[str]:
    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
    """)
    return {row["table_name"] for row in cur.fetchall()}


def get_valid_columns(cur, table: str) -> set[str]:
    cur.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s
    """, (table,))
    return {row["column_name"] for row in cur.fetchall()}


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id       SERIAL PRIMARY KEY,
            product  TEXT           NOT NULL,
            category TEXT           NOT NULL,
            quantity INTEGER        NOT NULL,
            price    NUMERIC(10, 2) NOT NULL,
            sale_date DATE          NOT NULL,
            region   TEXT           NOT NULL
        )
    """)
    cur.execute("SELECT COUNT(*) AS cnt FROM sales")
    if cur.fetchone()["cnt"] == 0:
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


@mcp.resource("schema://database")
def get_schema() -> str:
    """Expose the full PostgreSQL database schema as a JSON resource for dynamic context."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """)
    tables = [row["table_name"] for row in cur.fetchall()]
    schema = {}
    for table in tables:
        cur.execute("""
            SELECT column_name, data_type, is_nullable,
                   column_default, character_maximum_length
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position
        """, (table,))
        schema[table] = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return json.dumps(schema, indent=2)


@mcp.tool()
def search_records(table: str, filters: dict | None = None, limit: int = 10) -> list[dict]:
    """Search records in a PostgreSQL table with optional column filters.

    Args:
        table: Name of the table to query (e.g. 'sales').
        filters: Optional dict of {column: value} equality conditions
                 (e.g. {"region": "North", "category": "Electronics"}).
        limit: Maximum number of rows to return (default 10, max 100).

    Returns:
        List of matching rows as dicts.
    """
    limit = min(int(limit), 100)
    try:
        conn = get_conn()
        cur = conn.cursor()

        valid_tables = get_valid_tables(cur)
        if table not in valid_tables:
            return [{"error": f"Table '{table}' not found. Available: {sorted(valid_tables)}"}]

        query = pgsql.SQL("SELECT * FROM {}").format(pgsql.Identifier(table))
        params: list = []

        if filters:
            valid_cols = get_valid_columns(cur, table)
            bad = [c for c in filters if c not in valid_cols]
            if bad:
                return [{"error": f"Unknown column(s): {bad}. Valid: {sorted(valid_cols)}"}]
            clauses = pgsql.SQL(" AND ").join(
                pgsql.SQL("{} = %s").format(pgsql.Identifier(col))
                for col in filters
            )
            query = query + pgsql.SQL(" WHERE ") + clauses
            params = list(filters.values())

        query = query + pgsql.SQL(" LIMIT %s")
        params.append(limit)

        cur.execute(query, params)
        rows = [serialize(dict(row)) for row in cur.fetchall()]
        cur.close()
        conn.close()
        return rows
    except psycopg2.Error as e:
        return [{"error": str(e)}]


@mcp.tool()
def insert_record(table: str, data: dict) -> dict:
    """Insert a new record into a PostgreSQL table.

    Args:
        table: Name of the target table (e.g. 'sales').
        data: Dict of {column: value} pairs for the new row.
              Example: {"product": "USB-C Cable", "category": "Electronics",
                        "quantity": 30, "price": 14.99,
                        "sale_date": "2024-07-01", "region": "North"}

    Returns:
        The inserted row including its auto-generated id.
    """
    try:
        conn = get_conn()
        cur = conn.cursor()

        valid_tables = get_valid_tables(cur)
        if table not in valid_tables:
            return {"error": f"Table '{table}' not found. Available: {sorted(valid_tables)}"}

        valid_cols = get_valid_columns(cur, table)
        bad = [c for c in data if c not in valid_cols]
        if bad:
            return {"error": f"Unknown column(s): {bad}. Valid: {sorted(valid_cols)}"}

        cols = pgsql.SQL(", ").join(pgsql.Identifier(c) for c in data)
        placeholders = pgsql.SQL(", ").join(pgsql.Placeholder() for _ in data)
        query = pgsql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
            pgsql.Identifier(table), cols, placeholders
        )

        cur.execute(query, list(data.values()))
        inserted = serialize(dict(cur.fetchone()))
        conn.commit()
        cur.close()
        conn.close()
        return inserted
    except psycopg2.Error as e:
        return {"error": str(e)}


@mcp.tool()
def aggregate_data(table: str, metric: str, group_by: str | None = None) -> list[dict]:
    """Aggregate data from a PostgreSQL table using SUM, COUNT, or AVG.

    Args:
        table: Name of the table to aggregate (e.g. 'sales').
        metric: Aggregation in "function:column" format.
                Supported functions: sum, count, avg.
                Example: "sum:price", "count:id", "avg:quantity"
        group_by: Optional column to group results by (e.g. "region", "category").

    Returns:
        List of aggregation results as dicts, ordered by the metric value descending.
    """
    try:
        conn = get_conn()
        cur = conn.cursor()

        valid_tables = get_valid_tables(cur)
        if table not in valid_tables:
            return [{"error": f"Table '{table}' not found. Available: {sorted(valid_tables)}"}]

        valid_cols = get_valid_columns(cur, table)

        if ":" not in metric:
            return [{"error": "metric must be 'function:column', e.g. 'sum:price'"}]

        func, col = metric.lower().split(":", 1)
        if func not in ("sum", "count", "avg"):
            return [{"error": f"Unsupported function '{func}'. Use sum, count, or avg."}]
        if col not in valid_cols:
            return [{"error": f"Column '{col}' not found. Valid: {sorted(valid_cols)}"}]

        alias = f"{func}_{col}"
        agg = pgsql.SQL("{func}({col})").format(
            func=pgsql.SQL(func.upper()),
            col=pgsql.Identifier(col),
        )

        if group_by:
            if group_by not in valid_cols:
                return [{"error": f"group_by column '{group_by}' not found. Valid: {sorted(valid_cols)}"}]
            query = pgsql.SQL(
                "SELECT {grp}, {agg} AS {alias} FROM {tbl} GROUP BY {grp} ORDER BY {alias} DESC"
            ).format(
                grp=pgsql.Identifier(group_by),
                agg=agg,
                alias=pgsql.Identifier(alias),
                tbl=pgsql.Identifier(table),
            )
        else:
            query = pgsql.SQL("SELECT {agg} AS {alias} FROM {tbl}").format(
                agg=agg,
                alias=pgsql.Identifier(alias),
                tbl=pgsql.Identifier(table),
            )

        cur.execute(query)
        rows = [serialize(dict(row)) for row in cur.fetchall()]
        cur.close()
        conn.close()
        return rows
    except psycopg2.Error as e:
        return [{"error": str(e)}]


if __name__ == "__main__":
    try:
        init_db()
    except psycopg2.OperationalError as e:
        import sys
        print(f"[postgres-mcp] WARNING: Could not connect to PostgreSQL at startup: {e}", file=sys.stderr)
        print("[postgres-mcp] Server will start anyway — set POSTGRES_* env vars and ensure PostgreSQL is running.", file=sys.stderr)
    mcp.run()
