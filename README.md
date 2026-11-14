# expiry-board

Everything in IT expires — TLS certs, licenses, contracts, warranties — and the dates live in different inboxes and portals. expiry-board puts them on one board, sorted by days left.

## What it is

A single-file, zero-dependency Python script (Python 3.8+). You give it a CSV; it prints every item sorted by days remaining and flags each one `EXPIRED`, `WARN`, or `OK`.

## Quick start

```sh
python3 expiry_board.py sample.csv
python3 expiry_board.py sample.csv --warn-days 45
python3 expiry_board.py sample.csv --today 2026-11-10
```

## Example output

```text
Expiry board as of 2026-11-10  (warn window: 30 days)
Items: 4
EXPIRED  legacy-vpn-cert              certificate  expires 2026-10-30 (-11 days)  owner: network-team
WARN     design-tool-license          license      expires 2026-12-02 (22 days)  owner: itam
OK       core-support-contract        contract     expires 2027-03-14 (124 days)  owner: procurement
OK       laptop-warranty-batch        warranty     expires 2027-06-01 (203 days)  owner: itam

Expired: 1  Warning: 1  OK: 2
```

## Input format

A CSV file with the header `name,type,expires,owner`, where `expires` is a date in `YYYY-MM-DD` format:

```csv
name,type,expires,owner
legacy-vpn-cert,certificate,2026-10-30,network-team
```

## Exit codes

- `0` — nothing expired or inside the warning window.
- `1` — expired or warning items present.
- `2` — usage or file error (for example, a missing file or a bad header).

The default warning window is 30 days (`--warn-days` changes it). `--today` overrides today's date, for testing.

## What it does not do

- It is read-only: it never modifies, renews, or deletes anything.
- It makes no network calls and does not fetch expiry dates from vendors — the CSV is the source of truth.
- It does not send alerts or emails by itself. The exit code is the signal: hook it into a cron job or CI pipeline.

## License

MIT licensed. Python 3.8+, no dependencies.
