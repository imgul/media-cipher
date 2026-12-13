# Verification log — external research pass

Three external registers were submitted (Claude, m365-chat, dola-ai 2.1-lite). This
file records what I re-opened myself, what the citations actually say, and which
citations cannot be used. **Nothing entered `docs/RESEARCH.md` on the strength of a
submitted citation alone.**

Method: every load-bearing URL was re-fetched or resolved, GitHub repositories were
checked through the API (`pushed_at`, stars, existence), and quotes were compared
character-for-character against the source text. Where a page could not be reached
from this sandbox, that is stated as *unresolved*, not as *fabricated* — the two are
different claims and only one of them is provable here.

---

## 1. Verified accurate — quote read in the source

| Finding | Submitted by | Verification |
|---|---|---|
| **Ker 2017, square-root law limits** | m365 | Opened `cs.ox.ac.uk/andrew.ker/docs/ADK71B.pdf`. Quote exact: "As a *mathematical theorem,* it is unfortunately limited to artificial models of covers that are a long way from real digital media objects". Also verified: "To our knowledge, this 2008 study has yet to be repeated for modern image steganography and steganalysis". |
| **Provos & Honeyman NDSS 2002** | dola | Opened full PDF. Exact: "We have analyzed two million images downloaded from eBay auctions and one million images obtained from a USENET archive but have not been able to find a single hidden message." |
| **ARES 2024 stegomalware survey** | dola (also A5-B in Claude) | Opened full text + talk slides. Exact: "Out of 106 stegomalware cases … network steganography predominates with 61, followed by media steganography with 36 and text with 20"; "only two malwares, *rhadamanthys* and *MoneroMiner*, hid data in audio (WAV) files"; "*None* of the evaluated malware used video formats as cover." Formats: PNG 17, JPG 13, BMP 6, GIF 2. DOI 10.1145/3664476.3670886 resolves. |
| **S-UNIWARD selection-channel attack** | m365 | Opened `suniward-attack-final.pdf`. Exact: "successfully attack S-UNIWARD" and "lowers the detection error below 2% for a wide range of payloads". **Important correction the submitter omitted:** the paper also shows "increasing the value of the stabilizing constant in UNIWARD suppresses the artifacts" and that the fixed variant "is not susceptible to the proposed attack". So S-UNIWARD was attacked *and then repaired*. |
| **Signal issue #11477, compression + EXIF** | m365 | Verified through the GitHub API, not a search snippet. Title "Sent photos are compressed", opened 2021-07-21, comment by `greyson-signal` on 2021-07-26: "Signal will always strip out EXIF data by default, and we will always compress photos by default." |
| **Phasm evaluation** (`cgaffga/phasmcore/eval/README.md`) | m365 | Opened full file. Only the *quoted* line is usable ("NEW CEILING, +25 AUC points above the CNN on identical data"), and the numbers behind it are cleaner than submitted: Phase 4c+4d CNN AUC 0.556 ± 0.003 vs 4e-gray handcrafted XGBoost AUC 0.803 ± 0.009, **n=1,496 BOSSbase grayscale, same data both arms**. Phase 5 capacity: Ghost ≈ 0.19 bpnzAC. |
| **Aletheia is maintained** | all three | API: `daniellerch/aletheia`, pushed 2026-12-09, 217 stars. Alive and current. |
| **phasmcore exists and is active** | dola, m365 | API: `cgaffga/phasmcore`, pushed 2026-12-12 (today), 16 stars, Rust, "Phasm.app Core Steganography Module". |
| **ShadowPost platform benchmark** | Claude (URL), dola (repo) | Two forks exist (`Arman-Khan-24/ShadowPost`, `sukh0i57/ShadowPost-z`). Benchmark is real but **Claude's numbers are garbled**: actual design is 45 trials × 6 channels = **270 trials**, payload up to 25 MB, RS(48,32), not "27 trials per channel / 15 cover-stego pairs / 384 bits". Confirmed results: Discord 45/45, WhatsApp **Document** 45/45, Telegram sendPhoto 36/45 (survives when cover matches Telegram's 1280 px envelope), X 0/45, Instagram 0/45, WhatsApp Image 0/45. Mean BER on failures ≈ 0.49–0.50. |
| **Stegomalware dataset** | dola | `lucacav/steg-in-the-wild` resolves, pushed **2025-12-15** — Claude's "last updated 2023-09-28" was the version ARES 2024 used, two years stale. |

### Second pass — video batch (m365 Batch 2) and the AV1 lead

| Finding | Submitted by | Verification |
|---|---|---|
| **AV1 motion-vector embedding** (`TeDeMos/av1_steganography`) | m365, as "maintainer-code, NUMBERS NOT VERIFIED" | API: repo exists, C, pushed 2026-04-07. The submitter under-reported it badly — the repo ships a **15.7 MB BSc thesis** (Malec, Warsaw University of Technology, 2026, *Data hiding in the AV1 video stream using motion vectors*), which I downloaded through the blob API and read in full. It contains the measured capacity and PSNR/SSIM/VMAF tables the register said did not exist, plus a 30-person perceptual study. This is now the strongest single source in the corpus. |
| **Scientific Reports video watermarking** | m365, with "platform BER NOT VERIFIED" | Opened; open access; real experiments uploading to **YouTube, TikTok and Bilibili**, NC > 0.9 across platforms. Verified. But the transferable lesson is narrower than it looks: the payload is a copyright identifier, and the design's whole trick is rotation-invariant ring embedding (synchronisation, not capacity). |
| **FlowMark** (arXiv:2607.05261) | m365 | Abstract opened, exists as cited, 128-bit messages under YouTube/Facebook re-encoding at 50.08 dB. 128 bits. |
| **H.264/HEVC implementation set** (5 repos) | m365 | All confirmed via API. **Two were renamed** — `m-ghasempr/DataHidingH264` now redirects to `mohamgp/DataHidingH264`, and the extractor to `mohamgp/DataExtractorH264`. Not fabrications, just stale owners; the redirect papered over it. None was built, so "runnable" stays `not verified` for all five. |

## 2. Real content, wrong locator — the important failure class

These are the dangerous ones: the finding is true, the citation is invented or
mangled. A reader who trusts the URL finds nothing and may wrongly conclude the
finding is false.

| Submitted citation | Reality |
|---|---|
| `github.com/the-m-fort/conseal` | **404.** The library is real and is `github.com/uibk-uncover/conseal` ("Simulators of image steganography methods", pushed 2026-11-17), from the Innsbruck uncover group — consistent with the claimed authorship (Beneš / Lorch). Content real, owner fabricated. |
| SammaPix WhatsApp article with a made-up path (`/whatsapp-image-compression-2026`) | Site is a real commercial image-compression product. The *substance* checks out against independent sources: 1600 px long edge, JPEG re-encode ~70–100 KB, Document mode sends the original. Real article path is `/blog/compress-images-whatsapp-quality`. |
| `ws2.binghamton.edu/fridrich/research/suniward-attack-final.pdf` | Works, but the canonical path is `http://ws2.binghamton.edu/fridrich/research/...` (lowercase, no `s`) — a guess that happened to land. |
| Signal URI cited only as "issue #11477" | Real, but the submitter said "original link … exact URL not in original answer", i.e. it never had the URL and reconstructed it. |

## 3. Could not be resolved from this sandbox — treat as unusable until independently confirmed

My sandbox has a restricted egress allowlist, so `000` here means *no route*, not
*does not exist*. I am listing these as **unresolved**, and none of them entered the
register. Some are highly suspicious on inspection alone (recorded in the notes).

- `sammapix.com/whatsapp-image-compression-2026`, `mondallabs.com/…`, `pixelbatch.io/…`,
  `mediaoptim.com/…` — three different "labs" with identical slug patterns
  (`<topic>-<year>`), which is a generation artefact, not how real sites name articles.
- `ijirset.com/shadowpost-steganography-evaluation` — ShadowPost is real, but this
  article path is not a journal path; IJIRSET articles are PDF-only.
- `tandfonline.com/steganalysis-tool-comparison`, `diva-portal.org/steganography-watermark-compatibility`
  — a bare slug, not a publisher path. DivA is a dissertation archive; it does not serve
  topic landing pages.
- `sigma.heyshahrukh.me` — Sigma's actual home is `sigmahq.io`. A third-party mirror on a
  personal domain is possible, but not a citable authority.
- `detections.org`, `nhimg.org` — no independent trace of either as detection aggregators.
- DOI `10.26438/ijsrcse.v13i6.756` — prefix `10.26438` is real but the suffix implies
  *IJSRCSE* while the citation says *IJSRE*; the two are different journals.
- `arXiv:2608.29212`, `2605.07123`, `2603.22850` — IDs in the 26xx range that I could not
  resolve. Treated as unusable.

## 4. Claims I checked and found wrong or overstated

- **"Keyed random permutation defeats steganalysis."** The submitted registers treat this
  as a discovery; it is not. Fridrich's own text (quoted in Claude's E2-A) says RS analysis
  is *more* accurate on scattered messages than localised ones. This does not upgrade my
  keyed shuffle to a security claim — it downgrades it, and my register already said so.
  Net effect: wording hardened, no new claim.
- **S-UNIWARD "suffered a published attack"** — true, but omitting that the authors fixed it
  in the same paper overstates the lesson. Recorded with the fix.
- **Phasm "undetectable"** — the upstream repo explicitly retracts its own earlier "% of
  capacity" rows: the 25/50/75/100 % runs all embedded the same ~70-byte frame, i.e.
  ≈0.02 bpnzAC, "not ~0.19 bpnzAC eq". A register that quoted those rows would be repeating
  a retracted number. The honest figure is P_E ≈ 0.08 (v1) / 0.11 (v2) at true max capacity.
- **Audio LSB "BER 0.0000 through WhatsApp"** — internally impossible on the compressed
  audio path; the transmission path was never stated. Marked unusable.

## 5. What this pass actually changed in the register

Fourteen new rows and one amended row; footer recounted 49 → 63 rows
(`confirmed` 39 → 51, `not verified` 4 → 6).

| Where | Change |
|---|---|
| §1.2 | **Amended.** Keyed-shuffle row demoted from an implied defence to `corrected`: scattering aids rate estimation, it does not hinder it. |
| §3 | Two rows: video has **0 of 106** measured real-world cases; coefficient-domain work is a frontier, not an observed channel. |
| §5 | ARES 2024 format census as a measured row — image dominates, video is absent. |
| §6 | Ker's theorem/rule-of-thumb boundary; Provos & Honeyman null result; detector-choice dominance (CNN 0.556 vs XGBoost 0.803 on identical data). |
| **§9 (new)** | Delivery channels. Five rows on resize/re-encode/strip behaviour and the document-vs-image distinction, because the largest measured failure mode in the whole corpus is transport, not steganalysis — and the previous register had no section for it. |

The single most consequential change is Ker 2017. My §6 already carried the √n law as
`confirmed`; the paper makes clear that as a *theorem* it covers only artificial cover
models, while its empirical adherence is what justifies using it. A reader of the old row
would reasonably have taken it as stronger than the evidence allows. The second is the
zero-video finding, which undercuts the practical importance of the coefficient-domain
work I had been treating as the frontier.

## 5a. What I deliberately did not import

- Every fabricated-locator claim in §2 — the findings may be true, but importing them
  attached to dead URLs is how a register rots. `uibk-uncover/conseal` is cited under its
  real owner instead.
- Claude's ShadowPost trial arithmetic (27/channel, 384-bit payloads). The real benchmark
  is better and I used it instead.
- The "82 WhatsApp outputs, identical table" quantisation matrix. Shape plausible,
  provenance admitted missing, so it is a `not verified` row describing what to measure
  rather than a number.
- Anything from the invented-looking aggregator domains in §3, whatever it claimed.

## 6. Files

- Additions: `docs/RESEARCH.md` §3 (3 rows), §5, §6 (3 rows), §9 (new section)
- Amendments: §1.2 (keyed shuffle); §8 recommendation 7 (do not use video for a message)
- Footer: recounted 49 → 63
- Guard: `scripts/verify_register.py` + `tests/test_register.py` now fail the build if the
  footer and the tables disagree, or if a status value escapes the enum
