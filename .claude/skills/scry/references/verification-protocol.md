# Verification protocol

Stage 6. Applied to every claim before it reaches the user.

The governing failure is not a broken link. It is a working link to a real
document that does not support the claim attached to it. Everything here exists
to catch that one thing.

---

## The four checks

Run in order. A claim that fails a check does not proceed to the next one — it
gets a status and a note.

### Check 1 — Locate

Does the source exist, at the locator given, today?

- Open the URL, resolve the DOI, find the page, the table, the row.
- Save the retrieval date.
- "Available on request", "cited in", and a bare author-year with no locator are
  not located sources.

Fails to → `not verified`, with what was tried. Never `confirmed` by inference
from another document's description of it.

### Check 2 — Read

Does the passage say what the claim says it says? **Quote it.**

Copy the exact span into the register. If you cannot quote it, you have not read
it and the claim is not verified. This is the check that catches nearly
everything, and it is the one an agent skips when it is in a hurry.

Quote spans must be short, verbatim, and locatable — page, section, paragraph,
table cell. A paraphrase is not a quote. A quote with an ellipsis that removes
the negation is a different quote.

Fails → the claim is `corrected` if the source says something else, `limited` if
it says something narrower, `rejected` if it says the opposite.

### Check 3 — Weigh

Is this the right kind of source for this claim?

- **Currency** — does this field move fast enough that the document is stale?
- **Independence** — see the independence test in `source-hierarchy.md`. Ten
  reprints of one press release is one source.
- **Authority** — authoritative *for this specific claim*, not in general. A
  particle physicist is not an authority on drug regulation.
- **Design** — for empirical claims: does the study design support the strength
  of the claim? A cross-sectional survey cannot establish causation.

Fails → `limited`, with the boundary named. Not `rejected` — the claim may be
true, just not established this way.

### Check 4 — Corroborate

Does an *independent* source agree?

Independence is tested, not assumed. Shared author, shared institution, shared
funding, shared dataset, and shared upstream press release all break it. Two
documents that cite each other are one document.

If credible sources disagree → `conflicted`, both sides quoted, plus what would
settle it.

---

## Twelve failure shapes

Recognise the shape before the claim gets written. All twelve are ways a citation
can resolve and still not support the claim.

### 1. The superseded version
The document is real and was authoritative. A later edition, revision, erratum
or regulation replaced it. The claim cites the old number.
*Check that catches it:* 3 (Weigh — currency), then 1 (Locate the current edition).

### 2. The near-duplicate
Two documents with near-identical titles, or the same document at two versions,
or a preprint and its published version. Only one supports the claim.
*Check that catches it:* 2 (Read — you must open the exact one you cited).

### 3. The abstract–paper gap
The abstract overstates what the results section found. Hedged findings
("associated with", "in a subgroup") become flat assertions ("causes") in
derivative coverage.
*Check that catches it:* 2 (Read — read the results section, not just the abstract).

### 4. The press-release gap
The institution's press release claims more than the paper does. The press
release is then cited by forty outlets, all in agreement, all one source.
*Check that catches it:* 2 then 3 — and the independence test.

### 5. The caption drift
The figure caption, table note or key states a different value than the body
text. The claim takes the more convenient one.
*Check that catches it:* 2 (Read the whole artefact, and quote the span).

### 6. The unit shift
The number is real but the unit changed: nominal vs real, per-capita vs total,
fiscal vs calendar year, percentage vs percentage points, USD vs local currency,
monthly vs annualised. The digits survive; the meaning does not.
*Check that catches it:* 2 and 3 — state the unit in the claim itself.

### 7. The proxy substitution
A closely related statistic is substituted for the requested one: revenue for
profit, downloads for users, registrations for active accounts, citations for
quality.
*Check that catches it:* 2 — ask "is this the quantity the claim names?"

### 8. The aggregator echo
The fact appears in many places. All of them trace to one origin — usually a
blog post, a Wikipedia sentence with no citation, or a single company
announcement. Volume reads as corroboration.
*Check that catches it:* 4 — trace the chain to its origin before counting sources.

### 9. The retracted or non-independent source
The paper was retracted. The journal is predatory. The author has a disclosed
interest the claim omits. The study is funded by the party it exonerates.
*Check that catches it:* 3 (Weigh), plus a retraction check on any load-bearing
paper.

### 10. The mined quote
The sentence is real and verbatim. The surrounding paragraph negates it: "it is
a common misconception that X"; "critics claim X, but…". The quote is accurate
and the claim is false.
*Check that catches it:* 2 — never quote a span shorter than the clause that
carries its polarity.

### 11. The moved page
The URL works, but the content behind it changed since the claim was made, or
the URL now redirects to a different document.
*Check that catches it:* 1 (Locate, with a retrieval date) and archived snapshots
where the original matters.

### 12. The self-referential loop
A company cites an analyst who cites the company. Two sources, one origin, and
the agreement between them is manufactured.
*Check that catches it:* 4 — the independence test, run explicitly.

---

## Worked failures

Five documented cases. Where a case is a real incident it is cited. Where it is a
constructed illustration it is labelled as such — the distinction is the point.

### 1. Six cases that did not exist
*Mata v. Avianca, Inc.*, No. 22-cv-1461 (PKC), 678 F. Supp. 3d 443 (S.D.N.Y.
22 June 2023). Counsel filed an affirmation citing and quoting six judicial
decisions that did not exist. The court found that the attorney "did not have the
full text of any of them when he cited and quoted from them", and imposed Rule 11
sanctions of $5,000 jointly and severally.
**Which check catches it:** 1 (Locate). The citations could not be resolved at
all. This is the *easy* failure — and note what made it sanctionable was not the
use of an AI tool but standing by the fakes after the court questioned them.
**Limit of this example:** it demonstrates the crude failure, not the subtle one.
A skill that only catches this has caught almost nothing.

### 2. Citations that exist and do not support
Gao, Yen, Yu & Chen, *Enabling Large Language Models to Generate Text with
Citations*, EMNLP 2023 (ALCE). Generating an answer closed-book and attaching the
best-matching passage afterwards stayed competitive on correctness (38.3% vs
40.4% EM recall, ASQA) while citation recall collapsed from 73.6% to 26.7% — a
46.9-point drop. The passages were real. The support was not.
**Which check catches it:** 2 (Read) — per claim, with the quote required. Every
metric based on "does the citation resolve" would score this system well.

### 3. Fabrication in the published record
Topaz, Roguin, Gupta, Zhang & Peltonen, *The Lancet* (9 May 2026), reporting an
audit of ~2.5 million biomedical papers: 4,046 confirmed fabricated citations,
with the rate rising from roughly 4 to 56.9 per 10,000 papers between 2023 and
early 2026. Reported by *STAT* as one paper in 2,828 (2023) → one in 458 (2025) →
one in 277 in the first seven weeks of 2026.
**Which check catches it:** 1 (Locate) at audit scale; 2 (Read) at claim scale.
**The finding that matters most for Scry:** the audit counted only *non-existent*
references. It explicitly did not capture real citations used to support claims
they do not make. The measured rate is a floor.

### 4. Model-level fabrication rates, measured
A cross-model audit of 10 commercially deployed LLMs, 69,557 citation instances
verified against CrossRef, OpenAlex and Semantic Scholar, reports hallucination
rates spanning 11.4%–56.8%, varying by model, domain and prompt framing; 55% of
GPT-3.5 citations and 18% of GPT-4 citations fabricated in one earlier study of
84 generated literature reviews.
**Which check catches it:** 1. But the useful finding is the one that *should*
deter overclaiming: fabrication is prompt-induced, not constant — "no model
spontaneously generates citations when unprompted."
**Limit:** rates for specific products move fast. Any number quoted here is a
snapshot with a date on it, and Scry's own rule says a dated number is a `limited`
claim, not a `confirmed` one.

### 5. The shape Scry was built for
*Constructed illustration, not a documented incident.* A claim states "regulator
X classified substance Y as carcinogenic in 2023." A real, resolving, on-topic
document is cited. The document is a summary of two independent evaluations
published the same day, one addressing hazard classification and one addressing
safe intake levels, which reached different conclusions. The claim accurately
quotes the first and omits that the second exists and is the one a reader would
act on.
**Which checks catch it:** 3 (Weigh — is this document the right one for this
claim?) and 4 (Corroborate — does the other evaluation agree?). Checks 1 and 2
both pass. This is the case that justifies Scry existing, and it is why "the
citation opens" is not a quality bar.
**Labelled constructed** because it is a pattern, and inventing a citation for a
pattern would be exactly the failure under discussion.

---

## Applying the protocol to yourself

The protocol binds the agent's own draft. Before delivery:

- Every sentence in the bottom line has a status.
- No claim in the summary that is not in the register.
- No `confirmed` claim without a quoted span.
- No source cited that was not opened.
- Any claim that came from memory and found a citation afterwards — re-check it
  from the source, forwards, not backwards.

The last one is the failure mode that survives every other check: a true claim,
found in memory, with a real citation attached afterwards that happens to support
it. The claim may be right. The process did not verify it. Say so.
