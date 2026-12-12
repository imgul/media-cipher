# Source hierarchy

Stage 4 and stage 6. What counts as evidence, and when two sources are really one.

---

## The five tiers

Tiers describe **proximity to the fact**, not quality of writing or prestige of
publisher. A tier-1 document can be wrong and a tier-4 document can be right —
the tier tells you how much verification the document itself required.

### Tier 1 — Primary, contemporaneous, first-hand

The document that originated the fact.

- Statute, regulation, court filing, gazette, official register
- Company filing: 10-K, annual report, prospectus, audited accounts
- Peer-reviewed study's **methods and results section**, dataset, or code
- Instrument reading, sensor log, transaction record, raw measurement
- Contemporaneous correspondence, minutes, transcript
- The original survey questionnaire and its topline

**Use for:** numbers, dates, legal status, formal statements, anything a regulator
or auditor would want. **Accept alone for:** factual claims about what the
document itself says.

### Tier 2 — Primary analysis of tier-1 material

Someone has processed first-hand material and shown their work.

- Statistical agency releases, central bank data, official statistics
- Systematic reviews and meta-analyses with a stated protocol
- Official evaluations, audits, inspectorate reports
- Reputable research institutions' own analyses with methods disclosed
- Company earnings call transcripts and investor decks (the company's own words)

**Use for:** synthesis across many tier-1 documents, effect sizes, comparisons.
**Accept alone for:** claims about the state of the evidence, provided the review
is current and its inclusion criteria fit the claim.

### Tier 3 — Secondary reporting by an outlet with its own access

Journalism and trade press that did original reporting — it called someone, it
attended, it obtained a document.

- Beat reporting with named sources or a document
- Specialist trade press with editorial standards
- Investigative pieces that publish their evidence

**Use for:** leads, context, timelines, and statements by people who will not
speak on the record elsewhere. **Accept alone for:** almost nothing factual. Use
to find the tier-1 document. If the outlet is reporting a document, the claim
belongs to the document.

### Tier 4 — Aggregation and commentary

The fact has travelled and been resummarised.

- Analyst reports, market research summaries
- Encyclopaedias, textbooks, explainers
- Conference talks, blog posts by informed practitioners
- Anything whose citation to the original you have not followed

**Use for:** orientation, vocabulary, finding tier-1 sources. **Never accept
alone** for a number, a date, or an attribution. Every tier-4 fact must be traced
one hop back before use.

### Tier 5 — Unattributed, generated, or self-interested

- Content farms, SEO pages, undated listicles
- AI-generated summaries, chat answers, "as an AI" content
- Press releases and company marketing about itself
- Wikipedia sentences with no citation (the article may be fine; that sentence
  is not a source)
- Anything that cites only itself

**Use for:** leads only, and treat as a claim to verify, never as evidence.
**Never accept.** A tier-5 document is a hypothesis generator.

---

## The independence test

**Two sources are one source if they share an origin.** Count origins, not
documents. This is the first sort key and the most commonly faked.

Ask, of every pair:

1. **Shared upstream?** Do both ultimately derive from the same press release,
   announcement, dataset, filing or interview? If yes, count 1.
2. **Shared author or institution?** Same people, same lab, same company, same
   funder? Count 1 unless the disagreement between them is itself the finding.
3. **Circular citation?** Does A cite B and B cite A? Count 1.
4. **Shared interest?** Do both benefit from the claim being true? Count 1 for
   corroboration purposes, and note the interest.
5. **Shared method?** Two studies using the same flawed instrument are weaker
   corroboration than they look. Count 1.5 — note it, do not silently round.

**Worked example.** A company announces a milestone. Its press release is
covered by four trade outlets, all quoting the release, none with independent
access. An analyst note repeats the figure, citing one of the outlets. Scry files
this as: **one tier-5 origin, four tier-3 reports, one tier-4 aggregation, one
independent source — none.** The claim's independence count is 0.

**The reverse trap.** Two documents that disagree are strong evidence *that a
disagreement exists*, and weak evidence for either side. Disagreement is not
corroboration of the more convenient reading.

---

## Source archaeology

When the origin is not obvious, dig. This is the work most agents skip.

1. **Find the earliest occurrence.** Sort by date, not by relevance. The first
   document that states the number is usually not the one being cited.
2. **Read the earliest document's own citation.** Follow it one hop. Repeat until
   a document states the fact as its own finding, or the trail ends.
3. **If the trail ends at a document that does not contain the fact**, you have
   found a broken chain. The claim is `not verified` and the break is the finding.
4. **Check for the number's relatives.** If a figure appears as 12% in one place
   and 1.2% in another, one is a transcription error. Find which is original.
5. **Check the archive.** For anything where the live page may have changed, fetch
   a dated snapshot. Cite the snapshot's date.
6. **Check retraction and correction.** For any load-bearing paper: retraction
   notices, errata, expressions of concern, and the journal's own record.

**The archaeology rule:** you have not finished tracing until you either reach a
tier-1 document that states the fact as its own, or reach a point where the chain
visibly breaks. Stopping at "a reputable outlet said it" is stopping early.

---

## Data voids

Some numbers do not exist publicly. Recognising this early saves the whole budget.

A **data void** is a claim for which no accessible public source states the value,
for structural reasons:

- The figure is commercially confidential (private company unit economics)
- The regulator collects it but does not publish it at that granularity
- It exists only in a paywalled database with no abstract-level disclosure
- It is measured by no one (nobody counts this)
- It existed once and the source has been withdrawn

**How to handle a void:**

1. **Say it is a void**, explicitly, next to the claim it undercuts. Not in a
   footnote. Not at the end.
2. **Show the nearest available evidence** and label the gap: "the closest
   published figure is X, which measures a different quantity."
3. **Name what would fill it** — the filing, the FOI request, the dataset, the
   interview. This converts an abstention into a next step.
4. **Never substitute a proxy silently.** A proxy is a `limited` claim naming the
   substitution in the sentence, or it is not allowed.

**Proxies that are routinely passed off as the real thing:**

| Asked for | Commonly substituted | Why it fails |
|---|---|---|
| Profit | Revenue | Revenue is not profit |
| Active users | Registered / downloads | Registration is not use |
| Market size | Total addressable market estimate | TAM is a model, not a measurement |
| Quality | Citations / stars / downloads | Popularity is not quality |
| Causation | Correlation from a survey | Design cannot support it |
| Current | Last published year | The number is stale, the label is not |

If you substitute, the substitution goes in the sentence. Every time.

---

## A note on tier inflation

Prestige is not tier. A famous consultancy's estimate is tier 4 unless it
publishes its method. A government department's press release is tier 5 about its
own performance unless the underlying data is published. A well-known newspaper
restating a press release is tier 3 reporting a tier-5 origin.

The tier attaches to **the document in front of you and its relationship to the
fact**, not to the logo on it.
