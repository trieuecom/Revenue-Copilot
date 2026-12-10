# Revenue-Copilot

Multi-agent AI copilot for Sales & Marketing teams: answers revenue questions in
plain English, analyzes channels and funnels, and recommends next actions.
Built with Claude, LangGraph, MCP, dbt and DuckDB on the TheLook eCommerce dataset.

## Structure

- `data/raw/` — TheLook eCommerce export from BigQuery (gitignored, never commit raw data)
- `ingest/` — loads the BigQuery export from `data/raw/` into DuckDB
- `dbt/` — dbt models on top of the DuckDB warehouse (week 3)
- `mcp_server/` — MCP server exposing warehouse data/tools to agents (week 2)
- `agents/` — LangGraph agent graphs (orchestration, tools, prompts)
- `evals/` — evaluation harness for agent/answer quality (week 5)
- `workflows/` — n8n workflow definitions
- `.claude/` — Claude Code config: `settings.json` (hooks), `skills/`, `agents/`
  (subagents for this project, distinct from the top-level `agents/` LangGraph code)

## Conventions

- Python package/dependency management via `pyproject.toml`.
- Raw data is TheLook eCommerce, exported from BigQuery into `data/raw/` and
  never committed — ingest scripts read from there and write to DuckDB.
- Keep dbt models, MCP tools, and LangGraph nodes thin wrappers around the
  DuckDB warehouse; business logic belongs in dbt/SQL where possible.
