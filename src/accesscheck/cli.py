"""Command-line interface for AccessCheck."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from accesscheck.scanner import scan_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check static HTML for frequent accessibility issues.")
    parser.add_argument("path", type=Path, help="HTML file or directory to scan recursively")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--fail-on", choices=("none", "warning", "error"), default="none", help="Return exit code 1 when findings meet this severity")
    args = parser.parse_args(argv)
    try:
        findings = scan_path(args.path)
    except ValueError as exc:
        print(f"accesscheck: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps({"finding_count": len(findings), "findings": [asdict(item) for item in findings]}, indent=2, ensure_ascii=False))
    elif not findings:
        print("No issues matched the current checks.")
    else:
        for item in findings:
            print(f"{item.path}:{item.line}: {item.severity.upper()} {item.rule}: {item.message} ({item.element})")
        print(f"\n{len(findings)} finding(s)")
    if args.fail_on == "none":
        return 0
    rank = {"warning": 1, "error": 0}
    severities = {"error": 0, "warning": 1}
    return int(any(severities.get(item.severity, 99) <= rank[args.fail_on] for item in findings))


if __name__ == "__main__":
    raise SystemExit(main())

