---
name: data-quality-check
description: Use when asked to check, validate or profile data quality of a DuckDB table or dbt model, or after an ingest script or model changes, to run standard checks and report issues.
allowed-tools: Read, Bash(duckdb -readonly:*)
---

# Data quality check

Read-only: never modify, delete or "fix" data while checking. Report issues and
let the user decide. Always open the database with `duckdb -readonly revenue.duckdb`.

## Step 1: Row count
- Count rows and compare with what is expected
  (e.g. `raw.reviews` must have exactly 5,000 rows).
- Flag any table with 0 rows or a count far from the expected value.

## Step 2: Keys
- Primary key is unique: `SELECT id, COUNT(*) FROM t GROUP BY id HAVING COUNT(*) > 1`
- Primary key has no NULLs.
- Foreign keys point to existing rows, e.g. every `orders.user_id` exists in `users.id`
  (use `LEFT JOIN ... WHERE right.id IS NULL` to find orphans).

## Step 3: NULLs and values
- NULL rate per column; flag columns above 5% that should be filled.
- Accepted values for categories, e.g. `status`, `traffic_source`, `rating` in 1-5.
- Numbers in a sane range: no negative `sale_price`, `spend_usd`, `clicks`.
- Logical rules: `clicks <= impressions`; `delivered_at > created_at`
  (skip NULLs = not delivered yet; flag exact equality as suspicious).

## Step 4: Dates
- Min/max date per table; flag dates in the future.
- Flag placeholder dates that usually mean "missing": `1900-01-01`, `1970-01-01`, `9999-12-31`.
- Flag dates older than the dataset start (TheLook starts in 2019); they add no
  value for current analysis.
- Flag dates out of order across an entity's lifecycle, e.g. an order created
  before the user signed up, or a review before the order was delivered.
- Check gaps in daily tables (missing days in `ad_spend`).

## Step 5: Report
Output a short table, worst issues first:

| table | check | result | rows affected |
|---|---|---|---|
| raw.orders | user_id exists in users | FAIL | 12 |
| raw.reviews | row count = 5000 | PASS | - |

End with 1-3 suggested fixes, but do not apply them.