# Day 26 — Custom MCP Server: PostgreSQL Sales Database

Custom MCP (Model Context Protocol) server built with **FastMCP** + **psycopg2**, exposing a PostgreSQL sales database to Claude Desktop and MCP Inspector.

## Architecture

```
User prompt
    │
    ▼
Claude Desktop (Host + LLM)
    │ stdio
    ▼
postgres-mcp (server.py)
    │ psycopg2
    ▼
PostgreSQL — sales_db
```

## Tools (3)

| Tool | Description |
|------|-------------|
| `search_records` | SELECT rows with optional WHERE filters and row limit |
| `insert_record` | INSERT a new row, returns inserted record via `RETURNING *` |
| `aggregate_data` | SUM / COUNT / AVG a column, optionally grouped by another column |

## Resource (1)

| URI | Description |
|-----|-------------|
| `schema://database` | Full JSON schema via `information_schema` — used for dynamic context |

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Create the PostgreSQL database

```sql
-- run in psql as a superuser
CREATE DATABASE sales_db;
```

### 3. Initialize sample data

```bash
POSTGRES_HOST=localhost \
POSTGRES_DB=sales_db \
POSTGRES_USER=postgres \
POSTGRES_PASSWORD=yourpassword \
python init_db.py
```

### 4. Run the server (stdio mode)

```bash
POSTGRES_HOST=localhost \
POSTGRES_DB=sales_db \
POSTGRES_USER=postgres \
POSTGRES_PASSWORD=yourpassword \
python server.py
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `POSTGRES_HOST` | `localhost` | PostgreSQL host |
| `POSTGRES_PORT` | `5432` | PostgreSQL port |
| `POSTGRES_DB` | `sales_db` | Database name |
| `POSTGRES_USER` | `postgres` | Username |
| `POSTGRES_PASSWORD` | `postgres` | Password |

## Claude Desktop Integration

Edit `claude_desktop_config.json` with your credentials, then copy the block into:

- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "postgres-mcp": {
      "command": "python",
      "args": ["C:/Users/giakh/Project/NguyenTrieuGiaKhanh-Day26-Track3/server.py"],
      "env": {
        "POSTGRES_HOST": "localhost",
        "POSTGRES_PORT": "5432",
        "POSTGRES_DB": "sales_db",
        "POSTGRES_USER": "postgres",
        "POSTGRES_PASSWORD": "yourpassword"
      }
    }
  }
}
```

Restart Claude Desktop after saving.

## MCP Inspector Test

```bash
npx @modelcontextprotocol/inspector python server.py
```

Open `http://localhost:5173` to:
- View tool schemas
- Call tools interactively
- Inspect the `schema://database` resource
- Verify error responses

## Example Claude Desktop Prompts

> "Phân tích doanh số Q1 2024 theo category, category nào có tổng doanh thu cao nhất?"

→ Claude calls `aggregate_data("sales", "sum:price", group_by="category")`

> "Tìm tất cả sản phẩm Electronics ở region North"

→ Claude calls `search_records("sales", filters={"category": "Electronics", "region": "North"})`

> "Thêm sản phẩm mới: USB-C Hub, Accessories, 25 units, $39.99, 2024-07-01, West"

→ Claude calls `insert_record("sales", {...})`

## Database Schema (PostgreSQL)

```sql
CREATE TABLE sales (
    id        SERIAL PRIMARY KEY,
    product   TEXT           NOT NULL,
    category  TEXT           NOT NULL,   -- Electronics, Furniture, Stationery, Accessories
    quantity  INTEGER        NOT NULL,
    price     NUMERIC(10, 2) NOT NULL,
    sale_date DATE           NOT NULL,
    region    TEXT           NOT NULL    -- North, South, East, West
);
```

## Multi-Server Demo (with GitHub MCP)

```json
{
  "mcpServers": {
    "postgres-mcp": {
      "command": "python",
      "args": ["C:/Users/giakh/Project/NguyenTrieuGiaKhanh-Day26-Track3/server.py"],
      "env": { "POSTGRES_HOST": "localhost", "POSTGRES_DB": "sales_db",
               "POSTGRES_USER": "postgres", "POSTGRES_PASSWORD": "yourpassword" }
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": { "GITHUB_PERSONAL_ACCESS_TOKEN": "<your-token>" }
    }
  }
}
```

Claude routes `search_records` / `aggregate_data` to `postgres-mcp` and `create_issue` to `github` seamlessly.
