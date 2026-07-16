"""Command-line entry point for the HTTP latency monitor."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from services.analyzer import analyze
from storage.jsonl_loader import load_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="http-latency-monitor",
        description="Calculate latency from parsed HTTP request/response records",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    analyze_parser = subparsers.add_parser(
        "analyze", help="Analyze a UTF-8 JSON Lines message file"
    )
    analyze_parser.add_argument("--input", required=True, help="Path to the JSONL file")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        loaded = load_jsonl(args.input)
    except (OSError, UnicodeError) as error:
        print(f"error: cannot read input file: {error}", file=sys.stderr)
        return 2

    result = analyze(loaded.messages, invalid_count=loaded.invalid_count)
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
