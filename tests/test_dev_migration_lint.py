import json

from dev_migration_lint import lint_sql
from dev_migration_lint.cli import main

BAD = (
    "DROP TABLE legacy_users;\n"
    "ALTER TABLE users ADD COLUMN email TEXT NOT NULL;\n"
    "CREATE INDEX idx_users_email ON users(email);\n"
    "DELETE FROM sessions;\n"
)
GOOD = (
    "ALTER TABLE users ADD COLUMN email TEXT;\n"
    "CREATE INDEX CONCURRENTLY idx_users_email ON users(email);\n"
    "UPDATE users SET seen = true WHERE id = 1;\n"
)


def test_bad_migration_flagged():
    report = lint_sql(BAD)
    rules = {f["rule"] for f in report["findings"]}
    assert {
        "drop-table",
        "add-not-null-no-default",
        "create-index-blocking",
        "delete-no-where",
    } <= rules
    assert report["ok"] is False


def test_good_migration_passes():
    report = lint_sql(GOOD)
    assert report["findings"] == []
    assert report["ok"] is True


def test_cli(tmp_path, capsys):
    migration = tmp_path / "001.sql"
    migration.write_text(BAD)
    assert main([str(migration), "--format", "json", "--fail-on-high"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["statements"] == 4
