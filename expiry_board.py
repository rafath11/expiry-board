#!/usr/bin/env python3
"""expiry-board - one board for everything that expires: certs, licenses, contracts, warranties.
Zero-dependency Python 3.8+. Reads a CSV you give it; never modifies it.
Exit codes: 0 = nothing expired or inside the warning window; 1 = expired or warning items present; 2 = usage/file error.
"""
import argparse
import csv
import sys
from datetime import date


def parse_date(value):
    return date.fromisoformat(value.strip())


def nonnegative_int(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a non-negative integer")

    if number < 0:
        raise argparse.ArgumentTypeError("must be a non-negative integer")

    return number


def main():
    ap = argparse.ArgumentParser(
        description="Board of expiring items from a CSV: name,type,expires,owner"
    )
    ap.add_argument(
        "file",
        help="CSV file with header name,type,expires,owner (expires = YYYY-MM-DD)",
    )
    ap.add_argument(
        "--warn-days",
        type=nonnegative_int,
        default=30,
        help="warn when an item expires within N days (default: 30)",
    )
    ap.add_argument(
        "--today",
        help="override today's date (YYYY-MM-DD) - for testing",
    )
    args = ap.parse_args()

    try:
        today = parse_date(args.today) if args.today else date.today()
    except ValueError:
        print(f"error: bad --today date: {args.today}", file=sys.stderr)
        return 2

    try:
        fh = open(args.file, newline="", encoding="utf-8")
    except OSError as e:
        print(f"error: cannot read {args.file}: {e}", file=sys.stderr)
        return 2

    rows = []

    with fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None or "expires" not in [
            field.strip() for field in reader.fieldnames
        ]:
            print(
                "error: CSV needs a header with at least name,type,expires,owner",
                file=sys.stderr,
            )
            return 2

        for i, row in enumerate(reader, start=2):
            try:
                exp = parse_date(row["expires"])
            except (ValueError, AttributeError, KeyError):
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
                    (row.get("name") or "").strip(),
                    (row.get("type") or "").strip(),
                    exp.isoformat(),
                    (row.get("owner") or "").strip(),
                )
            )

    rows.sort()

    print(
        f"Expiry board as of {today.isoformat()}  "
        f"(warn window: {args.warn_days} days)"
    )
    print(f"Items: {len(rows)}")

    for days, status, name, typ, exp, owner in rows:
        print(
            f"{status:<8} {name:<28} {typ:<12} "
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
