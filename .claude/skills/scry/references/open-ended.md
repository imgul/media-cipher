# Open-ended research

Stages 3 and 8. Load when the ask has no single question, or when the user wants
a landscape rather than an answer.

The claim discipline does not change. What changes is **what is being arranged**
and **what the arrangement is allowed to claim**.

---

## The reframe

**Open-ended does not mean unconstrained.**

Open-ended research means no question was given. So the output's *structure* is
the deliverable — and when there is no question to be right about, the only thing
that can be right or wrong is the arrangement. Which is exactly where the
discipline has to go.

One sentence: **the same seven statuses, applied to a landscape instead of an
answer, with the evidence-bearing part ordered by them.**

---

## Two registers, and only one is sorted

Every open-ended output is assembled in two parts. They are physically separate
sections, because conflating them is the failure this whole file exists to prevent.

### Register A — the spine

**What the evidence supports.** Sorted by the locked sort key. Cold, conservative,
ordered by strength. Nothing surprising leads here just because it is surprising.

### Register B — the map

**The landscape.** Players, numbers, history, mechanisms, live debates, early
signals, the boundaries of the field. Not sorted. Descriptive order — chronology,
or grouping by sub-topic. Every claim still carries a status; none is ordered by it.

**Why the map is not sorted.** Because a landscape has no "more supported" end.
A map is *supposed* to carry the surprising, the contrarian and the single-sourced
early signal — that is what makes it a map and not a summary. Sorting a landscape
by evidence strength buries the novel signal under well-trodden consensus and
produces something worse than either: a summary that looks authoritative.

**This is the answer to `innovation=1`.** Turning exploration up does not turn
assertion up, because exploration lives in Register B, where per-claim status
does the work that ordering cannot.

---

## Register B is not a licence

Freedom of arrangement, not freedom from status. The rules that still bind it:

- Every claim in the map carries one of the seven statuses.
- A single-sourced, contrarian or early signal claim is **`not verified`** or
  **`limited`** and says so in the sentence. It is never `confirmed` on one source.
- A speculative connection between two facts is **`inference`**, labelled in the
  prose, with its premises cited.
- The map may present a claim the spine would put at the bottom. It may not
  present it as settled.

The map is where a brief earns its usefulness. It is also where an unstatused
claim does the most damage, because a confident map is **undetectable** to a
reader in a way a wrong answer is not — there is no answer to check it against.
That is why this mode needs more gating, not less.

---

## The five lanes

Seven statuses map to five destination lanes. Lanes are about **where a claim
sits in the output**, not what was checked.

| Lane | Holds | Placement rule |
|---|---|---|
| **1. This holds** | `confirmed` | Top of the spine, ordered by the sort key |
| **2. This holds, with a boundary** | `limited` · `corrected` · `conflicted` | The boundary travels **inline**, in the same sentence. Never a footnote |
| **3. This is reasoning** | `inference` | Its own section. Premises cited. Never mixed into 1 or 2 |
| **4. This is the edge** | `not verified` | **Attached to the claim it undercuts**, in place. Never collected at the end |
| **5. Do not use** | `rejected` | Short. Worth a line when the reader has probably heard the myth |

**Lane 4 is the one a "sort by strength" instinct gets wrong.** A dangling
"unknowns" section at the bottom is where unclear findings go to be ignored. In a
landscape, the *shape of the void* is a finding — but only if it sits next to the
thing it fails to support.

**Lane 2 is the one a summarising instinct gets wrong.** The boundary is not a
caveat to be tucked after the claim. It is part of the claim. "Battery storage now
supplies the largest share of new US capacity" and "(utility-scale only, not
behind-the-meter)" are one sentence or they are a misquote.

---

## The sort key, applied

Unchanged from `SKILL.md`, restated here because sorting is the feature:

1. **Independent-source count** — origins, not documents.
2. **Strongest independent source's tier**.
3. **Recency** — only where the field moves fast.
4. **Decision-relevance** — against the criterion locked at stage 2.

**Fixed at stage 4. Never reordered afterwards.** Record it, with a timestamp, in
the register footer and in the output.

### The pre-registration rule is the whole thing

- **Locked before evidence arrives**, the sort is a gate: it constrains what the
  output can lead with.
- **Locked after**, the sort is rhetoric: lead with whatever turned out most
  striking, then rationalise the order.

They are indistinguishable in the finished document. That is why the timestamp is
mandatory — it is the only record that distinguishes them.

### What the sort is not

- **Not a confidence score.** Do not average the four checks. A claim is in lane 1
  because it passed the checks, not because it scored well.
- **Not a citation count.** Five documents that all trace to one origin is one
  source, sorted low for a reason.
- **Not a majority vote.** Ten reprints of a press release do not outrank one
  primary measurement.
- **Not novelty.** The most interesting claim does not rise. It goes in the map,
  where interesting is the point.

### The three abuses this prevents

| Abuse | Mitigation |
|---|---|
| Leading with the best-evidenced claim rather than the one that matters | Sort key 4 is pre-registered at stage 2, before anyone knows which claim will be best evidenced |
| Padding with volume — many thin claims outranking one strong one | Sort key 1 counts origins, not claims |
| Burying a novel signal under consensus | The map register exists and is not sorted |

---

## Claim-gated exploration

The second mechanism: **claim statuses steer what gets explored next, not just
what gets shown.**

The loop, after a first pass over the material:

| Finding | Next move | Budget |
|---|---|---|
| `not verified` — nothing found | Search **one** targeted alternative corpus; then record what was tried and stop | 1 attempt |
| `not verified` — something found but not readable | Record the paywall/gate as the reason. Do not accept the abstract | 0 attempts |
| `limited` — boundary is the point | One attempt to find data **inside the boundary** | 1 attempt |
| `conflicted` — two sources disagree | **Mandatory.** Find the source both cite, or the source that would settle it | 1 attempt |
| `rejected` — claim is false | Find whether the false claim has a **live origin** and name it | 1 attempt |

**The budget is the point.** Claim-gated exploration is a cost amplifier: every
`not verified` in a first pass spawns another search. Without a cap it becomes an
unbounded loop that spends the user's budget chasing voids that are voids. The cap
is one attempt per claim, and the second attempt is never automatic.

**Stop conditions** — all four, not any:

1. Every `conflicted` claim has had its resolving attempt.
2. Every lane-4 claim records what was tried.
3. No new claim has been added in the last pass.
4. The budget cap has been reached.

**Never gate exploration on a `confirmed` claim.** Confirmation is where a search
ends, not where it starts. Continuing to search a confirmed claim is how an agent
talks itself out of a correct answer, or into a second source that disagrees and
looks like progress.

---

## Translating "innovation = 1"

If the user asks for exploratory or open-ended output — or sets sampling
parameters — translate them into **epistemic** settings, not just stylistic ones.
Parameter values are not evidence and must never colour a status.

| Setting | What changes | What does not change |
|---|---|---|
| Exploration on | Third-party analysis, practitioner commentary and trade press enter the corpus; contrarian and early-signal claims get room in the map | The four checks. A contrarian claim is still `not verified` on one source |
| Exploration off / focused | Corpus narrows to tier 1–3; map shrinks | The four checks |
| "Innovative / novel" framing | Novel **connections** get made — those are `inference`, labelled, premises cited | A novel *fact* is not novel because it is new to the agent. It is verified or it is `not verified` |
| Any parameter value | Nothing about status | — |

**The rule:** parameters widen the *search*, never the *assertion*.

A model told to be novel will invent. A model told to be novel **within a status
discipline** will invent connections and label them. The second is useful. The
first is the problem Scry exists to solve.

---

## Landscape output contract

The question register uses the contract in `SKILL.md`. The landscape register
replaces the middle sections; the invariant does not change.

```markdown
## Bottom line
<2–4 sentences. Every claim in the spine. Nothing new here.>

## What the evidence supports
<Register A. Lane 1, ordered by the locked sort key. Each claim:
 status · statement · source · quote · date.>

## Boundaries and corrections
<Lane 2. Boundaries inline, not footnoted.>

## The landscape
<Register B. Not sorted. Grouped by sub-topic or chronology. Every claim
 statused in place. Early signals allowed here — labelled `not verified`
 or `limited`, never `confirmed` on one source.>

## Inferences
<Lane 3. Premises cited. Reasoning shown.>

## Not verified
<Lane 4. In place where the claim needs it, or gathered here only if the
 output would otherwise repeat the same void five times. What was tried.
 What would settle it.>

## Rejected
<Lane 5. Optional, if empty.>

## Sort key
<The key, the timestamp it was fixed, and the status distribution.>
```

---

## Landscape-specific failures

- **The confident map.** Wide coverage, thin evidence, every claim reading as fact.
  The most dangerous output this skill can produce, because it cannot be
  fact-checked — there is no answer to be wrong against. Guard: lane discipline,
  and a visible status distribution in the footer.
- **The sorted landscape.** Register B ordered by evidence strength. Kills the map
  and leaves the reader with a summary that pretends to be a survey.
- **The orphaned void.** `not verified` rows exported to the bottom. The reader
  never learns that the most interesting number in the brief does not exist.
- **The retrofitted key.** Sort key chosen after gathering. Undetectable in the
  output. The timestamp is the only defence.
- **The unbudgeted loop.** Claim-gated exploration without the cap. Cost explodes,
  and the extra searching makes the output *worse* — it buries confirmation under
  manufactured doubt.
- **The boundary drop.** `limited` claims restated without their boundary in the
  bottom line. The single most common way a careful register produces a careless
  summary.
- **The parameter fog.** `innovation=1` treated as permission to speculate in the
  spine. Parameters widen the search, never the assertion.

---

## When to use which register

| The ask looks like | Register |
|---|---|
| "What is the market size for X?" | Question |
| "Is it true that Y?" | Question |
| "Research the X industry" | Landscape |
| "What's happening in X?" | Landscape |
| "Should we enter X?" | Both — landscape for the field, question for the decision |
| "Tell me about X's competitors" | Landscape, spine limited to the comparable facts |
| "Write me a report on X" | Landscape — and ask what decision it feeds before starting |

The third column of the last row is not a pedantic aside. A report whose purpose
is unstated has no decision-relevance key, and sort key 4 is the one that makes
the output useful. Ask at stage 1.
