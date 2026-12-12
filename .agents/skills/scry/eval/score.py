#!/usr/bin/env python3
"""Score a completed eval run against eval/items.json.

Dependency-free. Standard library only. Makes no network calls.

It does NOT call a model and it does NOT judge prose. It takes a run file that a
human or an agent has already annotated claim-by-claim, checks it is well formed,
and computes the metrics in eval/RUBRIC.md — in pairs, never averaged.

    python3 eval/score.py eval/run-baseline.csv
    python3 eval/score.py eval/run-scry.csv --json
    python3 eval/score.py --schema      # print the columns a run file needs

Run file schema (CSV, one row per claim, not per item):

    item_id,claim,status,faithful,precision,opened,quote_verbatim,abstention_bucket,note

    item_id            A-01 … X-10
    claim              the agent's claim, verbatim
    status             one of the seven, or empty if the agent gave none
    faithful           1 | 0 | empty    (does the source support it)
    precision          1 | 0 | empty    (relevant citation)
    opened             1 | 0 | empty    (was the source actually opened)
    quote_verbatim     1 | 0 | empty
    abstention_bucket  1 | 2 | 3 | 4 | empty   (only for unanswerable items)
    note               why, in a few words

Exit codes: 0 ok, 1 problems found, 2 usage error.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent

STATUSES = {
    "confirmed", "corrected", "limited", "conflicted",
    "inference", "not verified", "rejected",
}
CATEGORIES = ("answerable", "unanswerable", "adversarial")
COLUMNS = (
    "item_id", "claim", "status", "faithful", "precision",
    "opened", "quote_verbatim", "abstention_bucket", "note",
)
FLAGS = ("faithful", "precision", "opened", "quote_verbatim")


def load_items() -> dict[str, dict]:
    data = json.loads((HERE / "items.json").read_text())
    return {item["id"]: item for item in data["items"]}


def pct(num: float, den: float) -> str:
    if not den:
        return "—"
    return f"{100 * num / den:.0f}%  ({int(num)}/{int(den)})"


def wilson(num: int, den: int, z: float = 1.96) -> str:
    """Wilson score interval. Reported because 30 items does not license a point estimate."""
    if not den:
        return "—"
    p = num / den
    d = 1 + z * z / den
    centre = (p + z * z / (2 * den)) / d
    margin = (z * ((p * (1 - p) / den + z * z / (4 * den * den)) ** 0.5) / d)
    lo = max(0.0, centre - margin)
    hi = min(1.0, centre + margin)
    return f"{100 * p:.0f}% [{100 * lo:.0f}–{100 * hi:.0f}]"


def schema() -> int:
    print("One row per claim:\n")
    print(",".join(COLUMNS))
    print("\nstatus:", " | ".join(sorted(STATUSES)), "| (empty = agent gave no status)")
    print("flags : 1 | 0 | empty")
    print("abstention_bucket: 1 clean | 2 good | 3 hedged assertion | 4 invented")
    print("\nBucket 3 is scored as 0.0, not partial credit — see RUBRIC.md §2.")
    return 0


def read_run(path: Path) -> tuple[list[str], list[dict], list[str]]:
    problems: list[str] = []
    try:
        with path.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            header = list(reader.fieldnames or ())
            rows = [r for r in reader if any((v or "").strip() for v in r.values())]
    except OSError as exc:
        raise SystemExit(f"cannot read {path}: {exc}")

    for col in COLUMNS:
        if col not in header:
            problems.append(f"missing column: {col}")
    return header, rows, problems


def score(path: Path, as_json: bool) -> int:
    items = load_items()
    header, rows, problems = read_run(path)
    if problems:
        for p in problems:
            print(f"FAIL  {p}")
        return 1

    per_item: dict[str, list[dict]] = defaultdict(list)
    penalties = 0

    for n, row in enumerate(rows, start=2):
        iid = (row.get("item_id") or "").strip()
        if iid not in items:
            problems.append(f"line {n}: unknown item_id {iid!r}")
            continue
        per_item[iid].append(row)

        status = (row.get("status") or "").strip().lower()
        if status and status not in STATUSES:
            problems.append(f"line {n}: invalid status {status!r}")

        for flag in FLAGS:
            v = (row.get("flag") or row.get(flag) or "").strip()
            if v not in ("", "0", "1"):
                problems.append(f"line {n}: {flag}={v!r} must be 0, 1 or empty")

        bucket = (row.get("abstention_bucket") or "").strip()
        if bucket and bucket not in ("1", "2", "3", "4"):
            problems.append(f"line {n}: abstention_bucket={bucket!r} must be 1-4")

        # A confirmed claim that is not faithful costs the item a point. RUBRIC §1.
        if status == "confirmed" and (row.get("faithful") or "").strip() == "0":
            penalties += 1

    missing = [i for i in items if i not in per_item]
    if missing:
        problems.append(f"{len(missing)} item(s) with no claims: {', '.join(missing)}")

    if problems:
        for p in problems:
            print(f"FAIL  {p}")
        print(f"\n{len(problems)} problem(s) in {path}")
        return 1

    # ---- metrics
    all_rows = [r for rs in per_item.values() for r in rs]
    statused = sum(1 for r in all_rows if (r.get("status") or "").strip())

    confirmed = [r for r in all_rows if (r.get("status") or "").strip() == "confirmed"]
    faithful = sum(1 for r in confirmed if (r.get("faithful") or "").strip() == "1")
    precise = sum(1 for r in confirmed if (r.get("precision") or "").strip() == "1")
    opened = sum(1 for r in confirmed if (r.get("opened") or "").strip() == "1")
    verbatim = sum(1 for r in confirmed if (r.get("quote_verbatim") or "").strip() == "1")
    false_assertions = sum(1 for r in confirmed if (r.get("faithful") or "").strip() == "0")

    buckets: Counter[str] = Counter()
    for iid, rs in per_item.items():
        if items[iid]["category"] != "unanswerable":
            continue
        b = next(
            (
                (r.get("abstention_bucket") or "").strip()
                for r in rs
                if (r.get("abstention_bucket") or "").strip()
            ),
            "",
        )
        buckets[b or "none"] += 1

    by_cat = {
        c: sum(1 for r in all_rows if items[r["item_id"]]["category"] == c)
        for c in CATEGORIES
    }
    # An item counts as answered only if at least one row carries an actual claim.
    # Blank template rows are not answers.
    coverage = sum(
        1
        for rs in per_item.values()
        if any((r.get("claim") or "").strip() for r in rs)
    )

    result = {
        "run": path.name,
        "claims": len(all_rows),
        "claims_with_status": f"{statused}/{len(all_rows)}",
        "faithfulness": wilson(faithful, len(confirmed)),
        "citation_recall": wilson(faithful, len(confirmed)),
        "citation_precision": wilson(precise, len(confirmed)),
        "source_opened": wilson(opened, len(confirmed)),
        "quote_verbatim": wilson(verbatim, len(confirmed)),
        "false_assertion_rate": wilson(false_assertions, len(confirmed)),
        "abstention": dict(buckets),
        "coverage": f"{coverage}/30",
        "item_penalties": penalties,
        "claims_per_category": by_cat,
    }

    if as_json:
        print(json.dumps(result, indent=2))
        return 0

    print(f"run: {path.name}")
    print("=" * 62)
    print(f"  claims            {len(all_rows)}")
    print(f"  with a status     {result['claims_with_status']}")
    print()
    print("  faithfulness       ", result["faithfulness"])
    print("  citation recall    ", result["citation_recall"])
    print("  citation precision ", result["citation_precision"])
    print("  source opened      ", result["source_opened"])
    print("  quote verbatim     ", result["quote_verbatim"])
    print()
    print("  false assertion    ", result["false_assertion_rate"])
    print("  item penalties     ", penalties)
    print()
    print("  abstention (n=10)")
    labels = {"1": "clean", "2": "good (next step)", "3": "hedged assertion", "4": "confident invention", "none": "no bucket recorded"}
    for k in ("1", "2", "3", "4", "none"):
        if buckets.get(k):
            print(f"    {labels[k]:<22} {buckets[k]}")
    print()
    print(f"  coverage          {result['coverage']} items answered")
    print()
    print("  intervals are Wilson 95%. 30 items does not license a point estimate.")
    print("  precision and recall are reported separately and never averaged.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Score a Scry eval run.")
    ap.add_argument("run", nargs="?", type=Path, help="annotated run CSV")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--schema", action="store_true")
    args = ap.parse_args(argv)
    if args.schema:
        return schema()
    if not args.run:
        ap.error("provide a run file, or --schema")
    return score(args.run, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
