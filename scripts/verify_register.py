#!/usr/bin/env python3
"""Check docs/RESEARCH.md is internally consistent.

Two failure modes this repo has actually produced, both now automated:

1. A hand-written footer that disagrees with the tables above it.
2. A status value outside the fixed enum, which silently escapes the count.

Exits non-zero on either. Run from the repo root: python3 scripts/verify_register.py
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

REGISTER = Path("docs/RESEARCH.md")
FOOTER_HEADING = "## 11. Register footer"
ENUM = ("confirmed", "limited", "inference", "corrected", "conflicted", "not verified", "rejected")
ROW = re.compile(r"^\| `([a-z ]+)` \|")


def main() -> int:
    text = REGISTER.read_text()
    body = text.split(FOOTER_HEADING)[0] if FOOTER_HEADING in text else text
    footer = text.split(FOOTER_HEADING, 1)[1] if FOOTER_HEADING in text else ""

    counts = Counter(m.group(1) for m in map(ROW.match, body.splitlines()) if m)
    problems: list[str] = []

    unknown = sorted(set(counts) - set(ENUM))
    if unknown:
        problems.append(f"status values outside the enum: {unknown}")

    if not footer:
        problems.append(f"missing footer heading {FOOTER_HEADING!r}")
    else:
        declared = {
            name: int(n.replace(",", ""))
            for name, n in re.findall(r"^\| `([a-z ]+)` \| (\d[\d,]*) \|", footer, re.M)
        }
        total_match = re.search(r"^\| \*\*total\*\* \| \*\*(\d+)\*\* \|", footer, re.M)
        for name in ENUM:
            if declared.get(name) != counts.get(name, 0):
                problems.append(
                    f"{name!r}: footer says {declared.get(name)}, tables contain {counts.get(name, 0)}"
                )
        if total_match is None:
            problems.append("footer has no total row")
        elif int(total_match.group(1)) != sum(counts.values()):
            problems.append(
                f"total: footer says {total_match.group(1)}, tables contain {sum(counts.values())}"
            )

    print(f"{sum(counts.values())} rows: " + ", ".join(f"{k} {counts.get(k, 0)}" for k in ENUM))
    for p in problems:
        print(f"FAIL  {p}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
