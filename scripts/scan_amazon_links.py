"""Scan all BharatBazaro JSON payloads and SQLite databases for broken Amazon.in /dp/<ASIN> links
and replace them non-destructively with tagged Amazon.in search URLs.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dealbot.amazon_link_guard import scan_and_repair_datasets


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan and repair broken Amazon.in /dp/<ASIN> links.")
    parser.add_argument("--dry-run", action="store_true", help="Report findings without modifying files or DBs.")
    parser.add_argument("--pace", type=float, default=0.1, help="Delay between live requests in seconds.")
    parser.add_argument("--timeout", type=float, default=8.0, help="HTTP request timeout in seconds.")
    args = parser.parse_args()

    summary = scan_and_repair_datasets(
        root_dir=ROOT_DIR,
        timeout=args.timeout,
        pace_seconds=args.pace,
        apply_changes=not args.dry_run,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
