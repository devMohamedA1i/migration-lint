# dev-migration-lint

Static SQL migration linter flagging lock-heavy `ALTER TABLE`, blocking index builds, destructive drops, and WHERE-less writes. Built with Python for developer tooling, ASTs, code generators, and linters, it is designed to run locally and be exercised entirely offline in tests.

## Problem

Migrations run with production locks. This linter statically flags DROP/TRUNCATE, NOT NULL without DEFAULT, non-concurrent index builds, and DELETE/UPDATE without WHERE before deploy.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Lint a migration file:

```bash
dev-migration-lint migrations/001.sql --fail-on-high
```

3. Or pipe SQL on stdin:

```bash
cat migrations/001.sql | dev-migration-lint --format json
```

## Architecture

Statements split on semicolons outside strings, then regex rules classify severity (high/medium/low) with per-statement snippets. UPDATE coverage requires an explicit WHERE; index builds expect CONCURRENTLY on Postgres.

## Usage

```python
from dev_migration_lint import lint_sql

report = lint_sql(sql_text)
print(report["findings"])
```

CLI flags: positional `sql` (or `-`), `--format {text,json}`, and `--fail-on-high`.

## License

Apache-2.0. See [LICENSE](LICENSE).
