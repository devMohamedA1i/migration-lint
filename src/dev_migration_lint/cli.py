"""CLI for dev-migration-lint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import lint_file, lint_sql


def build_parser():
    p = argparse.ArgumentParser(
        prog="dev-migration-lint", description="Lint SQL migrations for risky DDL."
    )
    p.add_argument("sql", nargs="?", default="-", type=Path)
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--fail-on-high", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        report = lint_file(args.sql) if str(args.sql) != "-" else lint_sql(sys.stdin.read())
        if args.format == "json":
            print(json.dumps(report, indent=2))
        else:
            for finding in report["findings"]:
                print(
                    f"stmt {finding['statement']}: {finding['severity']} "
                    f"{finding['rule']}: {finding['message']}"
                )
            print(f"findings={len(report['findings'])} statements={report['statements']}")
        high = any(f["severity"] == "high" for f in report["findings"])
        return 1 if args.fail_on_high and high else 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
