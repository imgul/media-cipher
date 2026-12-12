#!/usr/bin/env python3
"""Scaffold and validate a Scry evidence register.

Dependency-free. Standard library only. Makes no network calls.

Usage
-----
    # create an empty register with the header row
    python3 new_evidence_register.py claims.csv

    # append a status summary footer
    python3 new_evidence_register.py --summary register.csv

    # validate columns, statuses and required fields
    python3 new_evidence_register.py --check register.csv

Exit codes
----------
    0   ok
    1   validation failed
    2   usage error

The validator deliberately cannot check whether a quote appears in the source.
That requires reading the source, which is the agent's job and not a script's.
Pretending otherwise would be the worst kind of feature.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

STATUSES = (
    "confirmed",
    "corrected",
    "limited",
    "conflicted",
    "inference",
    "not verified",
    "rejected",
)

COLUMNS = (
    "id",
    "claim",
    "status",
    "source",
    "quote",
    "date",
    "independence",
    "boundary",
    "settles",
)

# Columns that must be non-empty for a given status.
REQUIRED_BY_STATUS = {
    "confirmed": ("source", "quote", "date", "independence"),
    "corrected": ("source", "quote", "date", "boundary"),
    "limited": ("source", "quote", "date", "boundary"),
    "conflicted": ("source", "quote", "date", "settles"),
    "inference": (),
    "not verified": ("settles",),
    "rejected": ("source", "quote", "date"),
}

MAX_QUOTE_WORDS = 25


def write_header(path: Path) -> int:
    if path.exists():
        print(f"refusing to overwrite existing file: {path}", file=sys.stderr)
        return 2
    with path.open("w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow(COLUMNS)
    print(f"created {path} with {len(COLUMNS)} columns")
    print("statuses:", " | ".join(STATUSES))
    return 0


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = list(reader.fieldnames or ())
        rows = [r for r in reader if any((v or "").strip() for v in r.values())]
    return header, rows


def validate(path: Path) -> int:
    try:
        header, rows = read_rows(path)
    except OSError as exc:
        print(f"cannot read {path}: {exc}", file=sys.stderr)
        return 2

    problems: list[str] = []

    missing = [c for c in COLUMNS if c not in header]
    if missing:
        problems.append(f"missing column(s): {', '.join(missing)}")
    extra = [c for c in header if c not in COLUMNS]
    if extra:
        problems.append(f"unexpected column(s): {', '.join(extra)}")

    if missing:
        for p in problems:
            print(f"FAIL  {p}")
        print(f"\n{len(problems)} problem(s) in {path}")
        return 1

    seen_ids: set[str] = set()

    for index, row in enumerate(rows, start=2):
        rid = (row.get("id") or "").strip()
        status = (row.get("status") or "").strip().lower()
        where = rid or f"line {index}"

        if not rid:
            problems.append(f"{where}: empty id")
        elif rid in seen_ids:
            problems.append(f"{where}: duplicate id")
        else:
            seen_ids.add(rid)

        if not (row.get("claim") or "").strip():
            problems.append(f"{where}: empty claim")

        if not status:
            problems.append(f"{where}: empty status")
            continue

        if status not in STATUSES:
            problems.append(
                f"{where}: unknown status {status!r} "
                f"(allowed: {', '.join(STATUSES)})"
            )
            continue

        for column in REQUIRED_BY_STATUS[status]:
            if not (row.get(column) or "").strip():
                problems.append(f"{where}: status {status!r} requires '{column}'")

        quote = (row.get("quote") or "").strip()
        if quote and len(quote.split()) > MAX_QUOTE_WORDS:
            problems.append(
                f"{where}: quote is {len(quote.split())} words "
                f"(max {MAX_QUOTE_WORDS})"
            )

        if status == "confirmed" and (row.get("independence") or "").strip() == "0":
            problems.append(
                f"{where}: confirmed claim with 0 independent origins "
                "- trace the chain or downgrade to 'not verified'"
            )

    if problems:
        for p in problems:
            print(f"FAIL  {p}")
        print(f"\n{len(problems)} problem(s) in {path}")
        return 1

    print(f"ok  {path}: {len(rows)} claim(s), columns valid, statuses valid")
    return 0


def summarise(path: Path) -> int:
    try:
        header, rows = read_rows(path)
    except OSError as exc:
        print(f"cannot read {path}: {exc}", file=sys.stderr)
        return 2

    if "status" not in header:
        print(f"no 'status' column in {path}", file=sys.stderr)
        return 2

    counts: dict[str, int] = {s: 0 for s in STATUSES}
    unknown = 0
    for row in rows:
        status = (row.get("status") or "").strip().lower()
        if status in counts:
            counts[status] += 1
        elif status:
            unknown += 1

    total = sum(counts.values()) + unknown
    print(f"Sort key: independence -> tier -> recency -> decision-relevance")
    print(f"Fixed at: <ISO timestamp of stage 4>   <-- fill this in")
    parts = [f"{s} {counts[s]}" for s in STATUSES if counts[s]]
    print(f"Claims: {total} | " + " | ".join(parts))
    if unknown:
        print(f"WARNING: {unknown} row(s) with unrecognised status")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold and validate a Scry evidence register."
    )
    parser.add_argument("path", type=Path, help="CSV file to create or check")
    parser.add_argument(
        "--check", action="store_true", help="validate an existing register"
    )
    parser.add_argument(
        "--summary", action="store_true", help="print a status-count footer"
    )
    args = parser.parse_args(argv)

    if args.check and args.summary:
        parser.error("choose one of --check or --summary")
    if args.check:
        return validate(args.path)
    if args.summary:
        return summarise(args.path)
    return write_header(args.path)


if __name__ == "__main__":
    raise SystemExit(main())
