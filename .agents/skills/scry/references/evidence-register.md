# The evidence register

Stage 6 output. One row per claim. This is the artefact the whole pipeline exists
to produce.

The register is not a bibliography. A bibliography lists sources. The register
lists **claims** and what each source actually says about each one.

---

## Columns

Nine columns. All required except the last two, which are conditionally required
and explained below.

| # | Column | Required | Contents |
|---|---|---|---|
| 1 | `id` | always | Stable short id: `C-001`. Never reused, never renumbered |
| 2 | `claim` | always | The assertion, in one sentence, as it will appear to the user |
| 3 | `status` | always | One of the seven. No eighth value, no blank |
| 4 | `source` | unless `inference` | Publisher, title, date, and a locator: page, section, table, row |
| 5 | `quote` | unless `inference` / `not verified` | Verbatim span, ≤ 25 words, with polarity intact |
| 6 | `date` | unless `inference` | Publication date of the source, and retrieval date if the source is live |
| 7 | `independence` | unless `inference` | Count of *independent origins*, and the tier of the strongest |
| 8 | `boundary` | if `limited` / `corrected` / `conflicted` | What the claim is true of, or what the correction/config is |
| 9 | `settles` | if `not verified` / `conflicted` | The specific evidence that would resolve it |

`status` is never inferred from other columns. A row with a source, a quote and a
date but no status is **incomplete**, not implied-`confirmed`.

---

## The worked example

A landscape brief on grid-scale battery storage. Eleven claims, mixed outcomes.
Note how many rows fail — a register where most claims come back `confirmed` is
usually a register where the reading was shallow.

```
id    | claim                                              | status       | source
------|----------------------------------------------------|--------------|---------------------------------------
C-001 | US grid-scale battery capacity more than doubled   | confirmed    | EIA, Battery Storage in the United
      | 2023→2024                                          |              | States, 2025-02, Table 1, row "Total"
      |                                                    |              | (EIA-860M)
C-002 | Battery storage is now the largest source of new   | limited      | EIA, Preliminary Monthly Electric
      | US generation capacity                             |              | Generator Inventory, 2025-01 — true of
      |                                                    |              | utility-scale additions only, not
      |                                                    |              | behind-the-meter
C-003 | US battery capacity reached 26 GW by end-2023      | corrected    | EIA states 16.2 GW utility-scale at
      |                                                    |              | end-2023; 26 GW is the end-2024 figure
C-004 | Storage costs fell 89% 2010–2023                   | not verified | Origin traced to a 2019 projection;
      |                                                    |              | the current figure could not be located
      |                                                    |              | in a primary dataset
C-005 | Lithium carbonate prices drove the 2022 cost rise  | conflicted   | Two independent analyses agree on
      |                                                    |              | direction; disagree on share of cost
C-006 | Grid-scale storage typically displaces gas peakers  | inference    | Premises C-001, C-007; the displacement
      |                                                    |              | mechanism is reasoning, not stated in
      |                                                    |              | either source
C-007 | 4-hour systems dominate new US deployments         | confirmed    | EIA, 2024-11, Table 3, duration column
C-008 | "Storage is cheaper than new gas peakers" (industry | rejected     | LCOE comparison omits 4-hour duration
      | claim, widely repeated)                            |              | constraint; the cited source compares
      |                                                    |              | 2-hour systems against peakers
C-009 | Global installed storage passed 100 GW             | limited      | Figure is 2023, excludes pumped hydro;
      |                                                    |              | the claim as stated omits both
C-010 | China accounts for ~half of global new additions    | confirmed    | Two independent sources: CNESA
      |                                                    |              | (industry) and IEA (agency)
C-011 | Fire risk per MWh is falling                       | not verified | No public dataset normalises incidents
      |                                                    |              | by installed MWh. Data void, not a gap
      |                                                    |              | in the search
```

What the register buys you, immediately visible:

- **C-001 and C-010 sit at the top of the spine** — independent origin, tier 1–2.
- **C-002 and C-009 look like headlines but are `limited`** — the qualifier is the
  whole story, and the qualifier would have been dropped in a normal summary.
- **C-003 is a one-year slip** — the kind of error that survives every spellcheck
  and every "the citation opens" test.
- **C-004 is the interesting one** — an 89% figure in wide circulation that traces
  to a projection, not a measurement. That is a finding, not a failure.
- **C-008 is `rejected`** and is the most widely repeated claim on the list.
- **C-011 is a data void**, not a research gap. It goes next to the claim it
  undercuts, with the nearest available evidence.

---

## Anti-patterns

Each of these produces a register that looks complete and verifies nothing.

### 1. The bibliography in disguise
One row per *source*, not per claim. If two claims come from one document, that
is two rows with the same source. If one claim uses two documents, that is one
row with both in `source` and `independence` counted honestly.

### 2. The blanket status
Every row `confirmed`. This means the register was filled in after the conclusion
was written. A real register has a mix; if nothing came back `limited`,
`conflicted` or `not verified`, the reading was too shallow to find the boundaries.

### 3. The paraphrase quote
Column 5 contains a summary, not a verbatim span. A paraphrase cannot be checked
by the reader, which defeats the only purpose the column has. If you cannot quote
25 words or fewer that carry the claim, the claim is not supported by that source.

### 4. The undated source
No `date`. Undated web content is the commonest route for a superseded figure to
re-enter circulation. If the page has no date, say "undated" and treat the claim
as `limited` at best.

### 5. The invisible proxy
The quote supports a *nearby* quantity — revenue for profit, registrations for
users — and the `claim` column states the quantity the user actually asked about.
The row reads clean and is wrong. State the substitution in `claim` or in
`boundary`, never in neither.

### 6. The independence fiction
`independence` says "2 sources" when both are coverage of the same announcement.
Count origins. The test is in `source-hierarchy.md`.

### 7. The status upgrade
The row is `not verified`, then the prose says "confirmed". The register binds the
output. If the prose claims more than the register, the prose is wrong — and the
register is the artefact that proves it.

### 8. The dangling void
The `not verified` rows are exported to a section at the bottom of the output,
away from the claims they undercut. The reader never connects them. Voids belong
next to the claim, in the same paragraph.

### 9. The retconned sort
Claims were gathered first, then the sort key was chosen to put the best-evidenced
claims on top. This is indistinguishable from the honest version in the output and
dishonest in the process. `SKILL.md` requires the key at stage 4 for exactly this
reason — record it in the register file footer, with a timestamp.

### 10. The unread source
A source is cited that was never opened — only its title, abstract or search
snippet was read. This is the single commonest failure in AI-assisted research and
the hardest to see in the register, because the row looks complete. Enforce it
mechanically: **no `quote`, no row.** If the quote column would have to be written
from a snippet, the source has not been read.

---

## File format

Markdown tables are fine for short registers. Past ~30 claims, use the bundled
script, which emits CSV and validates the columns:

```bash
python3 scripts/new_evidence_register.py claims.csv --out evidence.csv
python3 scripts/new_evidence_register.py --check evidence.csv
```

`--check` fails on: unknown status, missing `source` on a non-`inference` row,
missing `quote` on a `confirmed` row, and duplicate ids. It does not check whether
the quote actually appears in the source — that cannot be automated, and pretending
otherwise would be the worst kind of feature.

## Footer — required

Every register ends with:

```
Sort key: independence → tier → recency → decision-relevance
Fixed at: <ISO timestamp of stage 4>
Claims: <n> | confirmed <n> | limited <n> | corrected <n> | conflicted <n> |
        inference <n> | not verified <n> | rejected <n>
```

The status distribution is part of the output. A brief with fourteen `confirmed`
and one `not verified` is telling the reader something about the depth of the
work, and they should be able to see it.
