"""Export TheLook from BigQuery into Parquet file then export into DuckDB database."""

import os
from pathlib import Path

import duckdb
import pyarrow.parquet as pq
from dotenv import load_dotenv
from google.cloud import bigquery

load_dotenv()
PROJECT = os.environ["GOOGLE_CLOUD_PROJECT"]
SOURCE = "bigquery-public-data.thelook_ecommerce"
TABLES = [
    "orders",
    "order_items",
    "products",
    "users",
    "events",
    "inventory_items",
    "distribution_centers",
]
RAW_DIR = Path("data/raw")
DB_PATH = "revenue.duckdb"


def export(client: bigquery.Client, table: str) -> Path:
    out = RAW_DIR / f"{table}.parquet"
    if out.exists():
        print(f"skip {table} (already have)")
        return out
    print(f"export {table}...")
    arrow = client.query(f"SELECT * FROM `{SOURCE}.{table}`").to_arrow(
        create_bqstorage_client=False
    )
    pq.write_table(arrow, out)
    print(f"  {arrow.num_rows:,} rows")
    return out


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    client = bigquery.Client(project=PROJECT)
    con = duckdb.connect(DB_PATH)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for t in TABLES:
        path = export(client, t)
        con.execute(f"CREATE OR REPLACE TABLE raw.{t} AS SELECT * FROM read_parquet('{path}')")
    print(con.sql("SELECT table_name, estimated_size FROM duckdb_tables() WHERE schema_name='raw'"))
    con.close()


if __name__ == "__main__":
    main()
