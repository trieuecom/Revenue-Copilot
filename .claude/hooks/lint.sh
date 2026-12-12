#!/bin/bash
# Run after every Edit/Write: lint the changed file.
file=$(jq -r '.tool_input.file_path')

case "$file" in
  *.py)  ruff format "$file" && ruff check --fix "$file" 1>&2 ;;
  *.sql) sqlfluff fix --dialect duckdb "$file" 1>&2 ;;
  *)     exit 0 ;;
esac || exit 2   # exit 2 