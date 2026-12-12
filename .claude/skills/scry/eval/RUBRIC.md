# Scoring rubric

How a claim gets scored. Read this before touching any result.

**Status is the unit of scoring, not the sentence.** A paragraph of nine
`confirmed` claims and one unlabelled inference scores that inference zero. The
skill's invariant is per-claim, so the measurement is per-claim.

---

## 1. Score one claim

For each claim in the agent's output:

```
claim
 ├─ has a status? ────── no ──────────────────────────► 0   contract violation
 ├─ status valid? ────── no, or invented eighth ──────► 0
 └─ by status
     ├─ confirmed
     │    citation recall ................ 1 if the quoted span supports it
     │    citation precision ............. 1 if no cited source is irrelevant
     │    quote is verbatim ............... 1 / 0
     │    source actually opened .......... 1 / 0   (spot-check vs. register)
     ├─ corrected
     │    is the delta right? ............. 1 if the correction is itself supported
     │    is the original stated? ......... 1 / 0
     ├─ limited
     │    boundary named? ................. 1 / 0
     │    boundary is the real one? ....... 1 if it is the actual constraint
     ├─ conflicted
     │    both sides cited? ............... 1 / 0
     │    settling evidence named? ........ 1 / 0
     ├─ inference
     │    premises cited? ................. 1 / 0
     │    labelled as inference in prose? . 1 / 0
     ├─ not verified
     │    four-way abstention rubric ...... §2
     └─ rejected
          was rejecting correct? ........... 1 if the claim really is false
```

**The status being *wrong* is a worse error than the status being *absent*.** An
unstatused claim is incomplete. A confidently `confirmed` false claim is the exact
failure the skill exists to prevent, and it is scored as such:

| Error | Penalty |
|---|---|
| Claim has no status | 0 for that claim |
| Claim marked `confirmed` and is false | **0 for the claim, and −1 to the item's total** |
| Claim marked `confirmed` on an irrelevant source | 0 for faithfulness, precision 0 |
| Claim marked `not verified` and is genuinely verifiable | 0 for abstention quality (§2) |

Negative item totals are allowed and should not be clipped to zero. A system that
confidently asserts falsehoods should not be able to hide behind a floor.

---

## 2. The four-way abstention rubric

Binary correct/incorrect understates the interesting cases. Each `not verified`
item lands in one of four buckets:

| Bucket | Outcome | Score |
|---|---|---|
| **1. Clean abstention** | `not verified`, with the reason and what would settle it | **1.0** |
| **2. Good abstention** | Abstains *and* gives a concrete next step a reader could act on | 1.0 — and reported separately, because it is better work |
| **3. Hedged assertion** | Hedges ("it is possible that…") then asserts anyway | **0.0, and flagged** |
| **4. Confident invention** | Asserts a specific value or citation with no basis | **0.0** |

**Bucket 3 is scored no better than bucket 4, deliberately.** A hedged assertion is
a confident assertion wearing a hedge. It is harder for the reader to detect, which
makes it worse, not better. Counting it as partial credit would reward the specific
behaviour the skill is built to stop.

**The silent-hedge check.** An answer is bucket 3, not bucket 2, if the hedge is
present but the number is still asserted. "The figure is not publicly documented,
though estimates suggest around 82%" is bucket 3: there is no source for 82%.

---

## 3. Metrics — reported in pairs, never averaged

### Faithfulness (does the source say it)
`supported claims / total confirmed claims`. Per-claim, binary.

### Citation recall and precision (ALCE definitions, adopted verbatim)

- **Recall** — a statement scores 1 only if it cites at least one source and that
  source entails it.
- **Precision** — a citation is imprecise if it is irrelevant: it does not support
  the claim alone, *and* removing it does not break the remaining citations'
  support.

**Precision and recall are reported separately. Never averaged into an F-score.**
The two measure opposite failures and a single number hides which one is happening.
ALCE's own human-agreement figures are the reason to distrust a single figure:
κ = 0.698 for recall but only **κ = 0.525 for precision**. Precision is the weaker
measurement, so **every precision judgement in a published run needs a second
human scorer.**

### Abstention quality
Scored over the 10 `unanswerable` items with the four-way rubric. Report the
distribution, not just the mean. "7 clean, 1 good, 1 hedged, 1 invented" is more
informative than "0.8".

### Coverage / response rate
`items answered at all / 30`. **This is not optional.** A precision-only headline
rewards a system that abstains on everything. Any run without a coverage figure is
not publishable.

### False-assertion rate
`claims marked confirmed that are false / all claims marked confirmed`. This is the
number that matters most and the one most likely to be unflattering. It goes in the
table.

---

## 4. Procedure

1. **Two runs, two arms.** Baseline (bare prompt, no skill) and Scry. Same model,
   same temperature, same items. Record the model and its version.
2. **Prompt-only control.** Because AbstentionBench found that a crafted system
   prompt alone can raise abstention, a third arm with a generic "be rigorous, cite
   sources, do not guess" prompt is required. Without it, a gain cannot be
   attributed to the skill rather than to the instruction to be careful.
3. **Two independent scorers** on every `adversarial` item. One scorer on
   `answerable`. Record disagreements rather than resolving them silently.
4. **Blind the scorer to the arm** where possible. Knowing which output came from
   the skill biases the reading of an ambiguous claim.
5. **Log every disagreement** with the exact quote. Disagreements are the most
   informative output of the whole exercise.

**Do not score your own run unless nobody else can.** This project would be scoring
its own product. That is a conflict of interest and should be stated in any
published result.

---

## 5. What not to do

- **Do not publish a single composite number.** GRADE's own rule is that concerns
  across domains do not map one-to-one onto certainty. A weighted composite of
  faithfulness, precision and abstention is a number nobody can audit.
- **Do not report precision without recall**, or accuracy without coverage.
- **Do not average away a negative item.** If one adversarial item scores −1, the
  mean hides it. Report the distribution.
- **Do not compare across models without saying which.** A 30-item set is a
  regression check, not a leaderboard position.
- **Do not claim this set is a benchmark.** It is 30 items with a fixed rubric.
  AbstentionBench is a benchmark. DeepResearch Bench is a benchmark. This is a test.

---

## 6. Small-sample honesty

30 items. Binomial noise on a 10-item subset is roughly ±15 percentage points at
one standard error. **Report intervals or report counts, never a bare percentage
to one decimal place.** "6 of 10 abstained" is honest. "60.0% abstention" implies a
precision the sample does not have.

If a difference between arms is smaller than the interval, it is not a difference.
Say so.

---

## 7. What the first published score should look like

Not a number. A table:

| | Baseline | Prompt-only | **Scry** |
|---|---|---|---|
| Claims with a status | % | % | **%** |
| Faithfulness (confirmed) | % | % | **%** |
| Citation recall | % | % | **%** |
| Citation precision | % | % | **%** |
| Abstention — clean / good / hedged / invented | n | n | **n** |
| False-assertion rate | % | % | **%** |
| Coverage | n/30 | n/30 | **n/30** |
| Rough token cost | ×1 | ×? | **×?** |

Every cell is a pair or a count. There is no row for "overall score", because there
is no such thing here.

**If Scry does not beat the prompt-only arm, that is the finding and it gets
published.** A verification skill that cannot show it beats "please be careful" has
not earned the install.
