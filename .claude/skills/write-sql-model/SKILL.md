---
name: write-sql-model
description: Use when creating or editing a dbt model (SQL file under dbt/models) to follow the project's layering, naming, SQL style and testing rules.
---

# Write a dbt model

SQL style (UPPERCASE keywords, full join types, CTEs) follows CLAUDE.md.

## Step 1: Pick the layer
- `staging/stg_{source}__{table}.sql`: one model per raw table. Only rename,
  cast types and clean values. No joins, no business logic.
- `marts/fct_{event}.sql`: one row per business event (order, session, review).
- `marts/dim_{entity}.sql`: one row per thing (user, product, channel).

## Step 2: State the grain
Start every model with a comment saying what one row is:
`-- Grain: one row per order_id`

## Step 3: Structure the SQL
```sql
-- Grain: one row per order_id
WITH orders AS (
    SELECT * FROM {{ ref('stg_thelook__orders') }}
),

users AS (
    SELECT * FROM {{ ref('stg_thelook__users') }}
),

final AS (
    SELECT
        orders.order_id,
        orders.user_id,
        users.traffic_source,
        orders.created_at
    FROM orders
    LEFT JOIN users ON orders.user_id = users.user_id
)

SELECT * FROM final
```
- Import CTEs first (one per ref/source), then logic CTEs, then `final`.
- Use `ref()` and `source()`, never hard-coded table names.
- List columns explicitly in `final`; no `SELECT *` there.
- Column names in snake_case; timestamps end in `_at`, dates in `_date`,
  booleans start with `is_`/`has_`.

## Step 4: Add tests
In the folder's `schema.yml`, for every model:
- `unique` + `not_null` on the grain column.
- `relationships` for each foreign key.
- `accepted_values` for status/category columns.
- A range/plausibility test for any numeric or date column, based on what
  that column actually means — not just "not null":
  - Money and counts (`cost`, `retail_price`, `spend_usd`, `clicks`,
    `impressions`) can't be negative: `dbt_utils.accepted_range` with
    `min_value: 0`.
  - Bounded scales use their real bounds, e.g. `rating` is
    `accepted_values: [1, 2, 3, 4, 5]`, a percentage is `0`-`100`.
  - Dates stay inside the dataset's real window: not before TheLook's
    start (2019) and not further in the future than the day the table
    was loaded — flag, don't silently accept, a `delivered_at` that lands
    after today's run.
  - Ordering between related timestamps holds, e.g. `review_at` is after
    `delivered_at`, `delivered_at` is after `created_at`.
- One-line `description` for the model and each key column.

## Step 5: Run and verify
- `dbt build --select {model}` (runs the model and its tests).
- Check the row count matches the grain, e.g. `fct_orders` = number of orders.