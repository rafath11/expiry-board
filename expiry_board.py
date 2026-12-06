#!/usr/bin/env python3
"""
expiry-board - one board for everything that expires:
certs, licenses, contracts, warranties.

Zero-dependency Python 3.8+. Reads a CSV you give it;
never modifies it.

Exit codes:
0 = nothing expired or inside the warning window;
1 = expired or warning items present;
2 = usage/file error.
"""

import argparse
import csv
import sys
from datetime import date


def parse_date(value):
    return date.fromisoformat(value.strip())


def nonnegative_int(value):
    n = int(value)
    if n < 0:
        raise argparse.ArgumentTypeError("--warn-days must be >= 0")
    return n


def main():
    ap = argparse.ArgumentParser(
        description="Board of expiring items, sorted by days left."
    )
    ap.add_argument(
        "file",
        help="CSV file with header: name,type,expires,owner",
    )
    ap.add_argument(
        "--warn-days",
        type=nonnegative_int,
        default=30,
        help="Days before expiry that count as WARN (default: 30)",
    )
    ap.add_argument(
        "--today",
        type=parse_date,
        default=None,
        help="Override today's date, e.g. 2026-12-31 (default: today)",
    )
    args = ap.parse_args()
    today = args.today or date.today()
    try:
        fh = open(args.file, newline="", encoding="utf-8")
    except OSError as e:
        print(f"error: cannot read {args.file}: {e}", file=sys.stderr)
        return 2
    rows = []
    with fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            print("error: CSV needs a header: name,type,expires,owner", file=sys.stderr)
            return 2
        normalized_fields = [field.strip() for field in reader.fieldnames]
        required_fields = {"name", "type", "expires", "owner"}
        if not required_fields.issubset(normalized_fields):
            print(
                "error: CSV header is missing one of:"
                " name,type,expires,owner",
                file=sys.stderr,
            )
            return 2
        if reader.fieldnames != normalized_fields:
            print(
                "error: CSV header names must not contain"
                " leading/trailing whitespace",
                file=sys.stderr,
            )
            return 2
        if sorted(normalized_fields) != sorted(required_fields):
            print(
                "error: CSV has unexpected column(s):"
                f" {sorted(set(normalized_fields) - required_fields)}",
                file=sys.stderr,
            )
            return 2
        for i, row in enumerate(reader, start=2):
            if None in row:
                print(
                    f"error: line {i}: row has more values than the CSV header",
                    file=sys.stderr,
                )
                return 2
            empty_fields = [
                field
                for field in ("name", "type", "expires", "owner")
                if row.get(field) is None or not row[field].strip()
            ]
            if empty_fields:
                print(
                    f"error: line {i}: missing value(s) for "
                    f"{','.join(empty_fields)}",
                    file=sys.stderr,
                )
                return 2
            try:
                exp = parse_date(row["expires"])
            except (ValueError, AttributeError):
                print(
                    f"error: line {i}: bad expires date {row.get('expires')!r}",
                    file=sys.stderr,
                )
                return 2
            days = (exp - today).days
            status = "EXPIRED" if days < 0 else (
                "WARN" if days <= args.warn_days else "OK"
            )
            rows.append(
                (
                    days,
                    status,
                    row["name"].strip(),
                    row["type"].strip(),
                    exp.isoformat(),
                    row["owner"].strip(),
                )
            )

    rows.sort()

    print(
        f"Expiry board as of {today.isoformat()} "
        f"(warn window: {args.warn_days} days)"
    )
    print(f"Items: {len(rows)}")

    for days, status, name, item_type, exp, owner in rows:
        print(
            f"{status:<8} {name:<28} {item_type:<12} "
            f"expires {exp} ({days} days)  owner: {owner}"
        )

    expired = sum(1 for row in rows if row[1] == "EXPIRED")
    warn = sum(1 for row in rows if row[1] == "WARN")

    print(
        f"\nExpired: {expired}  Warning: {warn}  "
        f"OK: {len(rows) - expired - warn}"
    )

    return 1 if (expired or warn) else 0


if __name__ == "__main__":
    sys.exit(main())
