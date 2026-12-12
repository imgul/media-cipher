# Industry adapters

Stage 4. Fifteen fields → where the primary evidence lives, who is authoritative,
how the field lies to itself, and the one check that catches it.

Use at stage 4 to pick corpora, and at stage 6 to decide what "the right kind of
source" means for this claim. A generic tier hierarchy is not enough: the tier-1
document in law is a different object from the tier-1 document in medicine.

---

## How to read an adapter

- **Primary corpora** — where the fact originates. Search here first, not last.
- **Authorities** — who is authoritative *for this field specifically*.
- **Signature failure** — the field's characteristic way of producing claims that
  pass the citation test and fail the reading test.
- **Required check** — the one check that catches the signature failure. Non-optional.

---

### 1. Pharmaceuticals and biotech

**Primary corpora:** regulatory filings and reviews — FDA Drugs@FDA and the
review documents, EMA EPARs, ClinicalTrials.gov registrations and results, peer-
reviewed trial reports, retraction databases (Retraction Watch).
**Authorities:** regulators (FDA, EMA, MHRA) over journals; journals over company
communications; the trial protocol over the press release.
**Signature failure:** the **surrogate endpoint swap** — a trial meets a biomarker
endpoint and the claim becomes "the drug works". Also: the conference abstract that
never became a paper, and the results-not-reported trial.
**Required check:** read the *results* section and the *prespecified primary
endpoint*. If the endpoint was changed, the claim is `limited` with "post-hoc
endpoint" in the boundary. Never accept an abstract as the trial.

### 2. Financial services and markets

**Primary corpora:** regulatory filings (SEC EDGAR 10-K/10-Q/8-K, national
registers), audited accounts, central bank and statistical agency data, exchange
notices, prospectuses.
**Authorities:** the filing over the press release over the analyst note over the
article. Regulators (SEC, FCA, ESMA) for status; the filing for figures.
**Signature failure:** **the aggregator echo.** One company announcement becomes a
figure in forty market articles, then appears in a "market size" report, then is
cited as independent market data. Also: adjusted metrics presented as GAAP figures,
and fiscal-year/calendar-year slippage.
**Required check:** trace every number to a filing line item. If it is "adjusted",
non-GAAP or a company-defined metric, the definition goes in the sentence. Sort key
1 must count origins — most "market data" is one origin.

### 3. Technology and software

**Primary corpora:** documentation and changelogs, source code and issue trackers,
release notes, pricing pages (with dates), benchmark repositories, standards bodies
(IETF RFCs, W3C, IEEE), CVEs and vendor advisories.
**Authorities:** the spec and the code over the docs; the docs over the blog; the
blog over the comparison article.
**Signature failure:** **the benchmark capture.** A vendor publishes a benchmark it
ran, on hardware it chose, against a configuration of its competitor it chose. The
number is real, reproducible in that setup, and meaningless as a comparison.
**Required check:** for any performance or capability comparison — who ran it, on
what, against what configuration, and was the competitor's config verified by the
competitor. Absent that, `limited`, and the setup goes in the boundary.

### 4. Energy and utilities

**Primary corpora:** regulator filings and dockets (FERC, Ofgem, state PUCs),
grid operator data (EIA, ENTSO-E, ISO/RTO queues), interconnection queues,
utility integrated resource plans, EPC contract disclosures.
**Authorities:** the grid operator and the regulator over the trade press;
nameplate capacity claims require the capacity *factor* alongside.
**Signature failure:** **the capacity/energy conflation.** MW presented as MWh,
nameplate presented as dispatchable, and "planned" projects counted as operating.
Also: LCOE comparisons across mismatched durations.
**Required check:** state the unit and the duration in the claim itself. "500 MW"
is incomplete; "500 MW / 4-hour / operating / utility-scale" is a claim.

### 5. Healthcare delivery and public health

**Primary corpora:** national statistics agencies, WHO and CDC surveillance data,
hospital and insurer disclosure, peer-reviewed epidemiology, Cochrane reviews.
**Authorities:** the statistical agency for population figures; the systematic
review for effect estimates; the individual study for neither.
**Signature failure:** **the ecological and the absolute/relative swap.** A relative
risk reduction ("halves the risk") with no base rate; a population-level correlation
read as an individual-level effect.
**Required check:** state the base rate. Any relative effect without an absolute
effect in the same sentence is `limited`. Check the study design can support the
causal verb in the claim.

### 6. Law and regulation

**Primary corpora:** the statute or regulation as currently in force, the official
gazette, the court record (docket, opinion, order), regulatory guidance with its
own status.
**Authorities:** the primary text over any commentary; the *current* version over
the one that was cited.
**Signature failure:** **the superseded rule and the mis-cited holding.** A repealed
regulation cited as current; a case that was distinguished, reversed, or held the
opposite; a dissent cited as the holding.
**Required check:** confirm the text is **in force on the date of the claim**, and
that the quoted passage is the *holding*, not the dissent or the recital. This is
the field where the failure is most consequential and least forgivable.

### 7. Academic research and science

**Primary corpora:** the paper's methods and results, the dataset, the
pre-registration, the supplementary material, the retraction record.
**Authorities:** the paper for what it found; the systematic review for what is
known; neither for what is true.
**Signature failure:** **the abstract–paper gap and the citation-of-a-citation.**
And the preprint treated as settled: a 2026 audit found 85.3% of hallucinated
references in bioRxiv preprints survived into the published record.
**Required check:** read the results section, not the abstract. Check retraction
status on any load-bearing paper. Mark preprint status explicitly — a preprint is
`limited` at best, never `confirmed`.

### 8. Manufacturing and industrials

**Primary corpora:** company filings, customs and trade statistics, industry
association production data, standards (ISO, ASTM, IEC), supplier disclosures.
**Authorities:** audited filings for financials; standards bodies for specifications;
trade associations for volumes, with their membership bias stated.
**Signature failure:** **the trade-association volume.** An association reports a
market size that is really its members' aggregate revenue, then that figure circulates
as an independent market estimate.
**Required check:** who compiled the number, from what inputs, and do they sell into
the market they are sizing. If yes, `limited`, with the interest named.

### 9. Agriculture and food

**Primary corpora:** FAO and national agriculture departments, USDA NASS and WASDE,
crop insurance and futures data, EFSA/FDA safety assessments, import/export records.
**Authorities:** the statistics agency for production and price; the safety
assessment for consumption risk.
**Signature failure:** **the seasonal and geographic overclaim.** A single-season or
single-region yield figure generalised to "global"; a harvest estimate from one
country's ministry presented as world supply.
**Required check:** state the season, the region and whether the figure is an
estimate or a measurement. Harvest forecasts are revisions-prone — `limited`.

### 10. Education

**Primary corpora:** national and state education departments, assessment and
inspection bodies (Ofsted, NCES, PISA/OECD), longitudinal cohort studies, district
enrolment and finance records.
**Authorities:** the assessment body for attainment; the longitudinal study for
effects; the district for its own enrolment.
**Signature failure:** **the cohort swap and the selection effect.** Test-score
gains from a self-selected school generalised to a policy; the school effect read
without the intake.
**Required check:** the comparison group. Any school- or programme-level effect claim
requires the baseline/intake in the same sentence, or it is `limited`.

### 11. Real estate and construction

**Primary corpora:** land registries, cadastral records, planning applications and
approvals, mortgage and lending data, valuation surveys (with methodology), permit
issuance.
**Authorities:** the registry for title and price paid; the planning authority for
approval status.
**Signature failure:** **the asking-price-as-price and the pipeline-as-built.**
Listing prices reported as transaction prices; units "in development" counted as
supply; completions conflated with starts.
**Required check:** is this price paid or price asked; is this built, permitted,
approved or proposed. Any pipeline claim states its stage in the sentence.

### 12. Government, policy and public finance

**Primary corpora:** the budget document itself, the appropriations act, audit office
reports (GAO, NAO), public accounts, FOI releases, official statistics.
**Authorities:** the audited account over the ministry's press release; the statute
over the policy summary.
**Signature failure:** **the announcement-as-expenditure.** A funding announcement
counted as money spent; a multi-year commitment reported as an annual figure; a
gross figure reported as net.
**Required check:** allocated, appropriated, committed, spent or disbursed — pick
one and state it. Every stage of the money has a different number.

### 13. Defence and security

**Primary corpora:** official procurement notices and contract awards
(USASpending, TED, national gazettes), defence budget documents, audit office
reports, parliamentary committee evidence, declassified releases.
**Authorities:** the contract award for procurement status; the audit office for
cost and delivery.
**Signature failure:** **the capability claim and the undisclosed classification.**
Specifications from marketing material treated as capability; "in service" claims
from announcements while operational status is unverified.
**Required check:** contract award ≠ delivered ≠ operational ≠ effective. State
which. Where the source is a vendor, `limited` with the interest named.

### 14. Non-profit, philanthropy and civil society

**Primary corpora:** charity regulator filings (IRS 990, Charity Commission,
OAG), audited accounts, grant agreements, programme evaluations.
**Authorities:** the regulator filing over the annual report over the impact page.
**Signature failure:** **the output-as-outcome.** People reached, session counts and
"lives touched" reported as outcomes; "£X raised" counted as "£X programmed"; the
evaluation designed and run by the programme's own funder.
**Required check:** find the external evaluation or say there isn't one. Any impact
figure from an internal evaluation is `limited`; the ownership interest goes in the
boundary.

### 15. Sports, entertainment and media

**Primary corpora:** league and federation official records, contract and transfer
registrations, box office trackers with disclosed methodology, ratings bodies,
rights-holder filings.
**Authorities:** the official record for statistics and status; the rights holder
for financials.
**Signature failure:** **the leaked-and-reported number.** A contract figure from
"a source close to" becomes an established salary after four repeats. And the
attendance/streaming figure that counts one thing and reports another.
**Required check:** is this an official record or a reported estimate. If reported,
name the reporter, count it as one origin, and `limited`.

---

## Cross-field notes

**Fields where the regulator is the tier-1 source and the journal is not:**
pharma, financial services, law, energy, public finance. In these, a peer-reviewed
paper about regulation is secondary to the regulation.

**Fields where no one measures the thing you want:** most proprietary unit
economics, most platform-level usage, most internal corporate process. These are
data voids, not research gaps — see `source-hierarchy.md`.

**Fields with a known retraction problem:** life sciences, psychology, and
increasingly anything AI-generated. Check retraction status on load-bearing papers
regardless of field.

**Fields where 18 months is stale:** technology, AI, crypto, regulatory status in
moving-policy jurisdictions, tariffs and trade rules.

**Fields where a 30-year-old figure is still right:** physical constants, historical
facts, statutory definitions that have not been amended, established mathematics.

The tier hierarchy is constant across fields. **What counts as tier 1 is not.**
