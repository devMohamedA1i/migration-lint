"""Static SQL migration linter for lock-heavy and destructive DDL."""

from __future__ import annotations

import re
from pathlib import Path

RULES = [
    (
        "drop-table",
        "high",
        re.compile(r"\bDROP\s+TABLE\b", re.I),
        "DROP TABLE destroys data; use a rename + follow-up migration instead",
    ),
    (
        "drop-column",
        "high",
        re.compile(r"\bDROP\s+COLUMN\b", re.I),
        "DROP COLUMN is irreversible in the same deploy",
    ),
    (
        "truncate",
        "high",
        re.compile(r"\bTRUNCATE\b", re.I),
        "TRUNCATE wipes the table; guard with an explicit approval",
    ),
    (
        "delete-no-where",
        "high",
        re.compile(r"\bDELETE\s+FROM\s+\w+\s*;", re.I),
        "DELETE without WHERE empties the table",
    ),
    (
        "update-no-where",
        "high",
        re.compile(r"\bUPDATE\s+\w+\s+SET\b[^;]*;", re.I | re.S),
        "UPDATE pattern needs reviewer check for a WHERE clause",
    ),
    (
        "add-not-null-no-default",
        "medium",
        re.compile(r"\bADD\s+COLUMN\b[^;]*\bNOT\s+NULL\b(?![^;]*\bDEFAULT\b)", re.I | re.S),
        "Adding a NOT NULL column without DEFAULT fails on populated tables",
    ),
    (
        "create-index-blocking",
        "medium",
        re.compile(r"\bCREATE\s+(UNIQUE\s+)?INDEX\b(?!\s+CONCURRENTLY)", re.I),
        "CREATE INDEX without CONCURRENTLY locks writes (Postgres)",
    ),
    (
        "alter-add-constraint",
        "medium",
        re.compile(r"\bADD\s+(CONSTRAINT|FOREIGN\s+KEY)\b", re.I),
        "Adding constraints scans/locks the table; validate separately",
    ),
    (
        "rename-column",
        "low",
        re.compile(r"\bRENAME\s+COLUMN\b", re.I),
        "Renames break running code; expand-contract instead",
    ),
]


def split_statements(sql):
    # naive splitter respecting single-quoted strings
    statements, current, in_string = [], "", False
    for ch in str(sql):
        if ch == "'":
            in_string = not in_string
        if ch == ";" and not in_string:
            current += ch
            if current.strip():
                statements.append(current.strip())
            current = ""
        else:
            current += ch
    if current.strip():
        statements.append(current.strip())
    return statements


def lint_sql(sql):
    findings = []
    statements = split_statements(sql)
    for index, statement in enumerate(statements, 1):
        for rule, severity, pattern, message in RULES:
            match = pattern.search(statement)
            if not match:
                continue
            if rule == "update-no-where" and re.search(r"\bWHERE\b", statement, re.I):
                continue
            findings.append(
                {
                    "statement": index,
                    "rule": rule,
                    "severity": severity,
                    "message": message,
                    "snippet": " ".join(statement.split())[:120],
                }
            )
    return {
        "findings": findings,
        "statements": len(statements),
        "ok": not any(f["severity"] == "high" for f in findings),
    }


def lint_file(path):
    return lint_sql(Path(path).read_text(encoding="utf-8"))
