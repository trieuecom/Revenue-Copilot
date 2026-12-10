# ingest

Loads the TheLook eCommerce export from BigQuery, staged in `data/raw/`, into
the DuckDB warehouse used by `dbt/`, `mcp_server/`, and `agents/`.
