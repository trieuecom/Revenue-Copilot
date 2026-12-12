---
name: coding-standards
description: Use when writing or refactoring Python code in this repo (ingest scripts, MCP tools, LangGraph nodes, evals) to follow the project's structure, naming, typing, security and error-handling rules.
---

# Coding standards (Python)

## Structure
- Every script has a `main()` and ends with `if __name__ == "__main__": main()`,
  so it can be imported without running.
- Constants (paths, seeds, sizes) go at the top in UPPER_CASE, never hard-coded
  inside functions.
- One function = one job. If a function needs an "and" to describe it, split it.
- Keep functions under ~40 lines; move repeated logic into a helper.

## Readability
- Prefer readable over clever. One step per line; give intermediate results a name
  instead of chaining everything into one expression.
- Comprehensions are fine for one simple transform; switch to a `for` loop when
  they need nested loops or more than one condition.
- Break long pandas chains one method per line inside parentheses.
- Example:
  # Bad:  df = con.sql(q).df().query("x > 0").groupby("d")["s"].sum().reset_index()
  # Good:
  orders = con.sql(query).df()
  paid_orders = orders.query("spend_usd > 0")
  daily_spend = paid_orders.groupby("date")["spend_usd"].sum().reset_index()

## Naming
- `snake_case` for functions and variables, `PascalCase` for classes.
- Name DataFrames after what one row is: `orders`, `daily_spend`, not `df`, `df2`.
- Functions start with a verb: `load_orders()`, `build_ad_spend()`.

## Types and docs
- Type hints on every function signature, e.g.
  `def build_ad_spend(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:`
- Docstrings and comments follow the `code-comment-style` skill.

## Secrets
- Never put API keys, tokens or passwords in code, comments, notebooks or commits.
- Read them from environment variables loaded from `.env`
  (`os.environ["ANTHROPIC_API_KEY"]`); `.env` is gitignored.
- Keep a `.env.example` with the variable names and empty values.
- Never print or log a secret, even partially.

## DuckDB
- Open the connection once in `main()` with `with duckdb.connect(DB_PATH) as con:`
  and pass `con` into functions; never connect inside a helper.
- Values from users or agents go in as parameters, never f-strings:
  `con.execute("... WHERE country = ?", [country])`. f-strings are fine only for
  constants written in the code.

## Paths
- Build paths with `pathlib.Path`, relative to the repo root,
  never absolute paths like `/Users/...`.

## Errors and output
- Fail loudly: raise a clear error instead of silently skipping bad data,
  e.g. `raise ValueError(f"Expected 5000 reviews, got {len(reviews)}")`.
- Use `logging` instead of `print` for progress messages.
- End each script by logging row counts of every table it wrote.