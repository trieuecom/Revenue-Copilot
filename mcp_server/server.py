import os
import re

import duckdb
from mcp.server.mcpserver import MCPServer

DB_PATH = os.environ.get("REVENUE_DB", "revenue.duckdb")
MAX_ROWS = 200
mcp = MCPServer("revenue")


def _conn():
    con = duckdb.connect(DB_PATH, read_only=True)
    con.execute("SET search_path = 'raw'")
    return con


@mcp.tool()
def list_tables() -> list[str]:
    """List all of the tables
    in revenue database"""
    with _conn() as con:
        return [r[0] for r in con.execute("SHOW TABLES").fetchall()]


@mcp.tool()
def describe_table(table: str) -> list[dict]:
    """Return column name and data type"""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table):
        raise ValueError("The table's name is not valid!")
    with _conn() as con:
        list_rows = con.execute(f"DESCRIBE {table}").fetchall()
        return [{"column": r[0], "type": r[1]} for r in list_rows]


@mcp.tool()
def run_readonly_sql(sql: str) -> dict:
    """Run one read-only SQL query (SELECT or WITH ... SELECT) on the revenue DuckDB.
    Returns columns, up to 200 rows, and is_truncated. If truncated, aggregate or add LIMIT."""
    query = sql.strip().rstrip(";")  # query without ; is still acceptable
    if ";" in query or not re.match(r"(?is)^(select|with)\b", query):
        raise ValueError("Accepted query starts with SELECT or WITH")
    if re.search(r"(?is)\b(update|insert|delete|drop|create|alter|copy|attach)\b", query):
        raise ValueError("Editing data is NOT allowed")
    with _conn() as con:
        cur = con.execute(query)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS + 1)
        return {
            "columns": cols,
            "rows": [
                [r if isinstance(r, (int, float, str, type(None))) else str(r) for r in row]
                for row in rows[:MAX_ROWS]
            ],
            "is_truncated": len(rows) > MAX_ROWS,
        }


if __name__ == "__main__":
    mcp.run()
