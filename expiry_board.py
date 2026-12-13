#!/usr/bin/env python3
"""
expiry-board - one board for everything that expires:
certs, licenses, contracts, domains, subscriptions.

Reads a CSV and prints a status board sorted by urgency.
Exit code 1 if anything is expired or expiring soon, so it
can gate a cron job / CI check.

CSV columns: name,type,expires,owner
  name    - what it is, e.g. "wildcard TLS cert"
  type    - cert / license / contract / domain / subscription / ...
  expires - ISO date, e.g. 2026-09-01
  owner   - who gets paged (optional)

Usage:
  python expiry_board.py items.csv
  python expiry_board.py items.csv --warn-days 45
  python expiry_board.py items.csv --today 2026-08-10   # for testing

Zero dependencies. Python 3.9+.
"""

import argparse
import csv
import sys
from datetime import date


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Print an expiry status board from a CSV file."
    )
    p.add_argument("csv_file", help="CSV with name,type,expires,owner columns")
    p.add_argument(
        "--warn-days",
        type=int,
        default=30,
        help="flag items expiring within this many days (default: 30)",
    )
    p.add_argument(
        "--today",
        default=None,
        help="override today's date (ISO format), for testing",
    )
    return p.parse_args()


def main() -> int:
    args = parse_args()
    today = date.fromisoformat(args.today) if args.today else date.today()

    rows = []
    try:
        with open(args.csv_file, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
            normalized_fieldnames = [
                name.strip() if name is not None else name
                for name in fieldnames
            ]
            if len(set(normalized_fieldnames)) != len(normalized_fieldnames):
                raise ValueError("duplicate column names in CSV header")
            reader.fieldnames = normalized_fieldnames

            required = {"name", "type", "expires"}
            if not required.issubset(set(normalized_fieldnames)):
                raise ValueError(
                    "CSV header must include name,type,expires columns"
                )

            for line_no, row in enumerate(reader, start=2):
                if None in row:
                    raise ValueError(
                        f"line {line_no}: too many fields"
                    )
                if any(row.get(column) is None for column in required):
                    raise ValueError(
                        f"line {line_no}: missing required field(s)"
                    )
                if not any((value or "").strip() for value in row.values()):
                    continue  # skip blank lines

                name = (row.get("name") or "").strip()
                if not name:
                    raise ValueError(f"line {line_no}: missing name")

                try:
                    exp = date.fromisoformat((row.get("expires") or "").strip())
                except ValueError:
                    print(
                        f"warning: line {line_no}: bad date "
                        f"{row.get('expires')!r}, skipped",
                        file=sys.stderr,
                    )
                    continue

                days = (exp - today).days
                if days < 0:
                    status = "EXPIRED"
                elif days <= args.warn_days:
                    status = "WARN"
                else:
                    status = "OK"

                rows.append(
                    (
                        days,
                        status,
                        name,
                        (row.get("type") or "").strip(),
                        exp.isoformat(),
                        (row.get("owner") or "").strip(),
                    )
                )
    except (OSError, ValueError, csv.Error) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    rows.sort()

    print(
        f"Expiry board as of {today.isoformat()} "
        f"(warn window: {args.warn_days} days)"
    )
    print(f"Items: {len(rows)}")

    for days, status, name, item_type, exp, owner in rows:
        print(
            f"{status:<8} {name:<28} {item_type:<12} "
            f"expires {exp}  ({days} days)  owner: {owner}"
        )

    expired = sum(1 for row in rows if row[1] == "EXPIRED")
    warn = sum(1 for row in rows if row[1] == "WARN")

    print(
        f"\nExpired: {expired}  Warn: {warn}  "
        f"OK: {len(rows) - expired - warn}"
    )

    return 1 if (expired or warn) else 0


if __name__ == "__main__":
    sys.exit(main())
