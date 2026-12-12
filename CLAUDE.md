# Revenue-Copilot

Multi-agent AI copilot for Sales & Marketing teams: answers revenue questions in
plain English, analyzes channels and funnels, and recommends next actions.
Built with Claude, LangGraph, MCP, dbt and DuckDB on the TheLook eCommerce dataset.

## Stack
- Python 3.11, pandas, numpy; dependencies in `pyproject.toml`
- DuckDB: local warehouse at `revenue.duckdb` (schema `raw` = source tables)
- dbt-duckdb, LangGraph, MCP, n8n
- Lint/format: ruff (Python), sqlfluff with the duckdb dialect (SQL), run by hook

## Setup
- `python -m venv .venv && source .venv/bin/activate`
- `pip install .` (this is an app, not a library — no `-e`)

## Structure
- `data/raw/`: TheLook export from BigQuery (gitignored)
- `ingest/`: loads `data/raw/` into DuckDB and generates synthetic tables
- `dbt/`: SQL models on top of the warehouse (staging -> marts)
- `mcp_server/`: MCP server exposing warehouse data/tools to agents
- `agents/`: LangGraph agent graphs (orchestration, tools, prompts)
- `evals/`: evaluation harness for agent/answer quality
- `workflows/`: n8n workflow definitions
- `.claude/`: Claude Code config: `settings.json` (hooks), `skills/`, `agents/`
  (subagents for this project, distinct from the top-level `agents/` LangGraph code)

## Data
- Real: 7 TheLook tables exported once from BigQuery to `data/raw/*.parquet`
- Synthetic: `raw.ad_spend`, `raw.reviews` from `ingest/generate_syntheticdata.py`

## Business terms
- Lead: a user who visited the site or added something to the cart
  (has rows in `raw.events`) but has never placed an order.
- Channel: where the user came from, stored in `traffic_source`
  (Search, Facebook, Display, Email, Organic).

## Commands
- Export TheLook: `python ingest/export_thelook.py`
- Generate synthetic data: `python ingest/generate_syntheticdata.py`
- Inspect: `duckdb revenue.duckdb "SHOW ALL TABLES"`

## Conventions
- Code and comments in English, following the `code-comment-style` skill
- Business logic belongs in dbt/SQL; MCP tools and LangGraph nodes stay thin
  wrappers around the DuckDB warehouse
- Keep files under ~400 lines; split by responsibility when larger
- SQL keywords in UPPERCASE (`SELECT`, `FROM`, `WHERE`)
- Always write the full join type: `INNER JOIN`, `LEFT JOIN`, never a bare `JOIN`,
  so it is clear which rows are kept when debugging
- Use CTEs instead of nested subqueries; one dbt model per file

## Do
- Filter before `USING SAMPLE`: it samples the FROM table before WHERE/JOIN run
- Keep scripts re-runnable: use `CREATE OR REPLACE` and `SEED = 42`
  so every run gives the same output

## Don't
- Don't query BigQuery again; work only from the local DuckDB
- Don't edit files in `data/raw/` by hand
- Don't commit data files or `*.duckdb`

## Before finishing a task
- Re-run the changed script and check row counts in DuckDB
