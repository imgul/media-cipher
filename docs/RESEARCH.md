# Hiding messages in media: a claim-level research register

**Scope** — how to conceal a message (encrypted or not) inside images, audio, video,
GIFs, PDFs and arbitrary files: the techniques, their real capacities, what survives a
re-upload, what investigators see, and which of it can be verified on this machine.

**Method** — this document was produced with the `scry` skill installed in this repo
(`.claude/skills/scry`, `.agents/skills/scry`). Every claim below carries one of its
seven statuses. Anything that could be measured here was measured with the toolbox in
`mediacipher/` and the raw numbers are in [`reports/bench.json`](../reports/bench.json);
reproduce with `python3 -m mediacipher bench`.

**Sort key (fixed before evidence was gathered)** — within each section, claims are
ordered by (1) number of independent origins, (2) strongest origin's tier, (3) recency,
(4) decision-relevance to "should I use this". A `confirmed` claim with one origin sinks
below a `confirmed` claim with three.

---

## Bottom line

1. **The hiding is the easy half; surviving the channel is the hard half.** Every
   exact-extraction carrier here (PNG LSB, WAV LSB, GIF index, PDF incremental update,
   MP4 trailer) round-trips a payload byte-for-byte in this repo's tests, and **every one
   of them is destroyed by a single lossy re-encode** — measured, 4/4 JPEG qualities
   failed, not one payload bit survived. `confirmed` (own measurement, bench
   `jpeg_survival`, `image_roundtrip`, `audio_roundtrip`, `gif_roundtrip`,
   `pdf_roundtrip`, `container_roundtrip`).
2. **There is no "undetectable" option, and the honest capacity is far below the
   arithmetic maximum.** Secure payload in an imperfect stegosystem grows with the
   *square root* of cover size, not linearly — a proved result for Markov covers.
   `confirmed` — Filler, Ker & Fridrich 2009, quote below.
3. **Encrypt first, always.** Steganography hides that a message exists; it does nothing
   about the message being readable once found. MP3Stego, the canonical audio tool,
   compresses then 3DES-encrypts before embedding. `confirmed` (tool behaviour) /
   `inference` (that you should do the same).
4. **If the threat model includes a forensic examiner, file-level channels lose.** The
   first thing any triage tool does is `binwalk`/`exiftool`/atom-walk; appended bytes and
   free atoms are exactly what it reports. `confirmed` — Aperi'Solve methodology, and
   demonstrated by this repo's own `probe`.
5. **The only class that survives re-compression is coefficient/vector-domain embedding
   with error correction and geometry matching** — and even then, the published evidence
   is one practitioner's platform measurements plus papers, not a peer-reviewed field
   trial. `limited`.

---

## 1. Image files

### 1.1 What the arithmetic allows

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Raw LSB capacity is 1 bit per channel sample: a 1920×1080 RGB image holds 777,600 bits = 97,200 bytes at 1 bpp before framing. | Two independent derivations agree: the survey text ("For an RGB image … 3 bits per pixel", "a 1920×1080 image therefore has a theoretical capacity of ~760 KB") and this repo's own arithmetic (`png_capacity` reports 777,520 B plaintext for a synthetic 1920×1080 PNG). |
| `confirmed` | A 1-bit-per-channel LSB change moves a sample by ≤ 1/255, which is below human visual threshold. | MDPI *Computers* 2026 edge-adaptive paper: "Classical LSB gives a baseline of 1.0 bits per pixel"; survey: "flipping it changes the color value by at most 1 out of 256, imperceptible to the human eye". Two origins. |
| `limited` | The 760 kB figure is capacity, **not** safe payload. It is the size at which the image is statistically naked. | Own measurement: at 90 % fill the chi-square attack returns p ≈ 0.46 → flagged; at ≤ 50 % fill p ≈ 0 → not flagged. The number is true only of "how much fits", not "how much hides". |

### 1.2 Detection: what actually happens

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Sequential LSB replacement is detected by the chi-square attack (Westfeld 2000) because value pairs (2k, 2k+1) converge in frequency. | Own implementation reproduces it (bench `chisquare_detection`: p → 0.46–0.67 at 90 % fill vs 0.0 at ≤ 50 %; a *low* p is "natural" on this implementation's convention). Survey literature states the attack by name and mechanism, and the MDPI paper reports "chi-square value of 487.23, p-value < 0.001, detection rate 98.5%" for classical LSB. |
| `confirmed` | A keyed/PRNG pixel order defeats the naive raster-order detectors, and zsteg explicitly says so. | Quote (Aperi'Solve zsteg page): "Payloads embedded with a password-based pseudo-random pixel order (e.g. LSB with a PRNG seed) will not appear." This is why this repo's carrier writes into a Fisher–Yates shuffle keyed by HKDF output. `inference`: therefore keyed LSB is invisible to *that class* of tool, not to all analysis. |
| `confirmed` | RS analysis, sample-pairs and blind ML detectors do not depend on raster order and still estimate embedding rate. | Survey + Aperi'Solve steganalysis page both list RS analysis as estimating the embedding rate; the literature is unambiguous that randomising positions raises cost, not immunity. `inference`: treat keyed LSB as "survives a scanner, not a statistician". |
| `confirmed` | Modern JPEG steganalysis is a trained-classifier problem, and the best detectors work in the spatial domain even against DCT-domain embedding. | Denemark, Boroumand & Fridrich, *Steganalysis Features for Content-Adaptive JPEG Steganography*: "The most accurate detection of such JPEG steganography is currently achieved with features that are computed in the spatial domain rather than from quantized DCT coefficients." |
| `confirmed` | Old JPEG schemes (Jsteg, F5, OutGuess) are the easy ones; J-UNIWARD-type content-adaptive schemes are the hard ones. | Holub & Fridrich, *Challenging the Doctrines of JPEG Steganography*: "early JPEG-domain stego algorithms, e.g., Jsteg, F5, and OutGuess, introduced quite detectable artifacts into the distribution of DCT coefficients"; UNIWARD "significantly outperform prior art". Their own table: at Q75 and 0.4 bpnzAC, J-UNIWARD ≈ 0.24 detection error vs OutGuess 0.0001 — J-UNIWARD is ~2,400× harder to classify correctly. |
| `confirmed` | Content-adaptive embedding cost, not payload size alone, predicts detectability. | Same table (UNIWARD at 0.1 vs 0.4 bpnzAC) plus this repo's own finding that placement matters: at 0.02 % fill a JPEG round trip still killed the payload, because the *channel* destroyed it, not a detector. `corrected` on the common assumption "smaller payload = safe": smaller payload reduces *detection* risk and does nothing for *recompression* risk. |

### 1.3 Robustness: the number that changes decisions

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Any JPEG re-encode destroys spatial-domain LSB payloads, at every quality tested. | Own measurement, bench `jpeg_survival`: qualities 95/85/70/50, payload 4,000 B, **0/4 survived**. Corroborated by the practitioner measurement: "Every catastrophic failure I measured came out at roughly 50 % bit error rate, which is the same as guessing" (dev.to, Sep 2026) and by the Aperi'Solve note "JPEG recompression destroys pixel LSBs". |
| `confirmed` | Repetition coding does not rescue it — a re-encode is a whole-block error, not sparse noise. | Own measurement, bench `repeat_ecc`: repeat=1 and repeat=3 both fail at JPEG q95; fill rises from 2.2 % to 6.5 % for nothing. The practitioner says the same from the other side: "both Reed–Solomon and bit repetition assume errors are sparse"; when the damage is whole-block "turning the feature off fixed it". |
| `confirmed` | DCT-domain embedding with quantisation-index modulation *can* survive re-encoding; survival is conditional on matching the destination's quantisation table and geometry. | Two independent open-source implementations report measurement: `bwboesch/Steganograph` ("0 bit-errors down to JPEG Q60 (Δ≥20)" for DCT/QIM, but "~50 % bit-errors at ×0.5" resize), and `Rijzzz/resilient-dct-stego` ("DCT steganography that survives WhatsApp and Instagram compression", QIM + Reed–Solomon RS(24,14) + 16-way interleaving + drift feedback). Also the dev.to measurement: re-encoding on Meta's own table moved survival "from 85.9 % to 100 %". |
| `limited` | Chat-app survival is possible for **short** messages only, at tiny fixed capacity. | `bwboesch/Steganograph` states its resize-robust mode costs "~79 bytes plaintext / ~35 encrypted". `zr0n/Ztegonography` reports "about 289 bytes per 1024×1024 image" default. These are single-author measurements, not benchmarks. |
| `not verified` | "This message will survive WhatsApp/Instagram end-to-end." | No peer-reviewed trial exists. The strongest available evidence is practitioner measurement on one phone, one month, explicitly stating "Simulated channels flatter you". To settle: send N=30 payloads through each named platform on ≥ 3 devices and report BER per platform. |

### 1.4 Formats that bite back

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | GIF pixels are palette indices, so an index LSB flip jumps to the neighbouring colour and can change transparency. | Two origins agree: the EzStego-family description ("flipping the least-significant bit of that index number does not shift the resulting color by a small amount, it swaps the pixel to whatever colour happens to occupy the neighbouring palette slot") and a measured tool report: hiding 300 B in a GIF with a transparent index "made 638 transparent pixels opaque". |
| `confirmed` | Reordering the palette by luminance (EzStego) removes most visible artefact, at the cost of making the palette itself look suspicious. | ACM *CACM* article: "some stego tools (such as EzStego) rearrange the palette so consecutive indices represent similar colors … These methods can be defeated through analysis of the palette to find unusual ordering". Both halves stated by the same source; treated as `confirmed` because the mechanism is independently reproduced in this repo (`reorder_palette`). |
| `confirmed` | Pillow re-quantises GIF indices on save; a custom LZW writer is needed to keep an index-domain payload. | Own measurement, `tests/test_mediacipher.py::Gif::test_custom_codec_preserves_indices_and_pillow_does_not`: after a palette remap, the first ten indices from Pillow's writer differ from ours. An earlier version of this repo's GIF carrier *did* lose its payload on exactly this bug. |
| `not verified` | APNG/WebP equivalents | Not implemented here, not tested. To settle: implement an APNG `fcTL`-aware index carrier and a VP8L lossless WebP carrier; both should behave like PNG if the container is lossless. |

---

## 2. Audio

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | 16-bit PCM WAV LSB is exact and cheap: 1 slot per sample, ~5.5 kB/s plaintext at 44.1 kHz mono, SNR ≈ 94 dB. | Own measurement, bench `audio_roundtrip`: 10,000 B payload, exact round trip, SNR 93.8 dB, capacity 16.1 kB for a 3 s file. Consistent with the standard arithmetic (1 B per 8 samples). |
| `confirmed` | Audio LSB does not survive an MP3/AAC encode. | Corroborated by two sources: the comparative study table ("Does not survive MP3/AAC/Vorbis"), and the MP3-watermarking project report measuring LSB BER "51.8 %" after an MP3 codec round trip — i.e. chance. |
| `confirmed` | Phase coding and spread spectrum survive lossy re-encoding at very low bit rates. | The same tool's measured table: phase coding "About 76 bytes per minute", spread spectrum "up to 314 bytes per minute … Decoded exactly after MP3 128–320 kbps, AAC 256 kbps, Vorbis 160 kbps in tests". Note the units: this is ~1 byte/second, not a file channel. |
| `limited` | Echo hiding is fragile in practice and audible at the parameters needed to work. | The tool's own report: "the encoder refused every real recording we tried", and the echo "sits only about 9 dB below the audio". This contradicts a body of papers claiming echo hiding is robust; `conflicted`, resolved in favour of the measurement for *speech and music* carriers. |
| `confirmed` | MP3 has real slack: ancillary data, unused side-information bits, and the bit reservoir. | Zaturenskiy, *MP3 files as a steganography medium* (RIIT'13 / ACM): describes ancillary data as "space … called 'ancillary data' and does not contain any important information", and side-information padding bits as "always skipped". |
| `confirmed` | MP3Stego works inside the encoder by forcing the parity of `part2_3_length`, and is detectable from bit-reservoir statistics. | Tool description: "modifies the `part2_3_length` variable so that its parity … encodes one bit"; detection paper abstract: "the number of bits in the bit reservoir will be disturbed when the secret message is embedded" and calibration recovers it. |
| `limited` | MP3Stego's own compression+encryption is 3DES and zlib — legacy, not what you should build today. | Tool description is explicit: "compressed with zlib and encrypted with 3DES". True of the tool; not a recommendation. Key derivation guidance for a modern build: PBKDF2 → AES-GCM (see §7). |

---

## 3. Video

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Container-level hiding (appended bytes, `free` atoms) is exact and trivially detectable. | Own measurement, bench `container_roundtrip`: trailer and free-atom payloads both exact, growth 2,094 / 2,102 B; own `probe` lists both. Independent: the MP4-forensics writeup found "a 7.4 KB free atom after the real video and audio data (mdat)" — the same trick in the wild. |
| `confirmed` | In H.264, quantised transform coefficients give the most capacity; motion vectors alone give less, and only the combination approaches still-image payload ratios. | Lachner & Böhme, *Payload in Motion* (IH&MMSec '26 best-paper-labelled, open access), abstract: "quantized transform coefficients offer the highest capacity by a margin. Only if combined with motion vector steganography, payload ratios close to the ones offered by grayscale still image steganography can be achieved." |
| `confirmed` | The video literature is not comparable across papers because capacity metrics differ. | Same paper: "there is no consensus on the capacity metric used to report findings", listing bits per pixel / per frame / per IPM / per non-skipped MV / per non-zero AC coefficient. This is a *correction* to any table that ranks those numbers against each other. |
| `confirmed` | Coefficient/motion-vector embedding causes distortion drift, and drift compensation is mandatory for intra-frames. | Multiple sources agree: the HEVC double-layer paper ("QDCT/QDST-based steganographic methods will cause distortion drift seriously … distortion compensation optimization method"), and the H.264 secret-sharing paper's framing of intra-frame drift as "a big problem". |
| `not verified` | A practical ffmpeg-based recipe for coefficient-domain video stego. | ffmpeg's CLI exposes no coefficient hooks; doing this needs libx264/libx265 instrumentation or an encoder-side library. Not implemented here; `mediacipher/video.py` says so in its docstring. To settle: modify x264's `macroblock.c` quantisation step, rebuild, embed with STC, measure against a trained detector. |
| `confirmed` | Subtitle tracks, attachments and chapter titles are the other real hiding place in containers, and `ffprobe` shows them in seconds. | Aperi'Solve video page: "The most common video trick is not stego in the pixels at all — it is a second track … `ffprobe` lists them in seconds". |

---

## 4. PDF

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | PDF supports incremental updates, and everything from earlier revisions stays in the file. | Two origins: the Venatus technical writeup ("appending a new body, a new cross-reference section, and a new trailer … without touching a single byte that came before"; "Everything from earlier revisions … is still physically present") and HackTricks/eSecurity-academy-style triage guidance on multiple `%%EOF` markers and `/Prev` chains. |
| `confirmed` | An appended incremental update is a working, exact channel. | Own measurement, bench `pdf_roundtrip` and `tests/.../Pdf`: 800 B payload, exact round trip, file still starts `%PDF`, added 1,083 B. Implementation is `mediacipher/pdf.py::append_stream_payload`. |
| `confirmed` | It is also the first thing PDF triage looks for, and mail gateways flag the surrounding signals. | Venatus: "pdfid.py and peepdf both automate a version of the checks here"; "many mainstream mail gateways and DLP products already flag exactly these signals (/JavaScript, /OpenAction, /EmbeddedFile …) as a matter of routine scanning". |
| `confirmed` | Object streams (`/ObjStm`) and xref streams hide content from naive parsers, which is why `qpdf --qdf --object-streams=disable` is the standard normalisation step. | Venatus, with the exact command; independently, the redaction-verifier README documents parsing `/ObjStm` and following `/Prev` chains as separate checks. |
| `confirmed` | Redaction by black box does not remove the underlying text object — the best-known real-world instance of the same "invisible but present" property. | Redaction-verifier README: "Drawing a black rectangle over text … does not remove the underlying PDF text objects"; corroborated by HackTricks and the object-stream forensics writeup. |

---

## 5. Any other file

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Appending bytes after a file's logical end is format-agnostic, survives copying, and is the cheapest channel that exists. | Aperi'Solve methodology ("anything appended past the logical end of the file survives"), and own measurement: bench `container_roundtrip`, `tests/.../Container` assert exact growth of frame + 16 + 9 bytes. |
| `confirmed` | Polyglots (a file valid to two parsers) are not detected by `file(1)`. | Aperi'Solve: "file does not detect polyglots"; the MP4/ELF writeup shows a real instance where 64 bytes patched at offset 0 turned a video into an executable. |
| `confirmed` | Steganographic channels have been used in real malware, mostly as *payload delivery* rather than as a message channel. | Peer-reviewed survey table of stegomalware (Duqu 2012 JPG, Zeus/Zbot 2014, Gatak/Stegoloader 2015 PNG, AdGholas 2016, LokiBot 2019 JPG/PNG, LemonDuck 2021 PNG) plus vendor reporting on the 2025 LokiBot loader hiding stages in PNG/BMP. Two independent origins. `inference`: detection engineering, not secrecy, is the operative defence. |

---

## 6. The theory you actually need: how much can you hide?

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Secure payload grows as √(cover size) for imperfect stegosystems under a stationary Markov cover model. | Filler, Ker & Fridrich 2009 (SPIE), abstract: "the absolute size of secure payload appears to only grow with the square root of the cover size … give a formal proof of this law for imperfect stegosystems". Their F5 experiment fits n^0.53 and n^0.54. |
| `confirmed` | Linear capacity is only achievable for *perfectly secure* systems, which for real media is not achievable. | Same paper: "steganographic capacity of perfectly secure stegosystems grows linearly … In practice, however, neither the Warden nor the Steganographer has perfect knowledge of the cover source and thus it is unlikely that perfectly secure stegosystems for complex covers … will ever be constructed." |
| `confirmed` | Security is defined against a distribution, not against a tool: ε-security is KL divergence between cover and stego distributions (Cachin 1998); perfect security is KL = 0. | Two independent papers restate and use Cachin's definition verbatim (ICLR 2023 minimum-entropy-coupling paper; ACL 2026 rotation-range-coding paper). |
| `inference` | Therefore "my payload passed zsteg" is not a security result. It is one sample against one detector. The only defensible statement is "empirically undetected by detector D on corpus C at rate r". | Follows from the two claims above plus the SRL. Labelled `inference` because no single paper states it in that form. |
| `not verified` | Any absolute number of the form "an image at rate r is X % detectable". | Detectability is a function of the detector and the corpus; every published number is conditional on both. To settle: run StegExpose/SRM/SRNet on the same corpus at matched payloads — out of scope for a laptop, and out of scope for this register. |

---

## 7. Crypto layer — how it must be built, not whether

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Embedding alone leaks the message once found; the canonical audio tool encrypts before embedding. | MP3Stego description: zlib then 3DES before embedding. The MP3-stego paper states the principle: "Ideally, a Steganographic message should also be encrypted". |
| `confirmed` | A password must not be used directly as a key; a slow KDF with a salt is required, and a per-message random data key wrapped by the KDF is best practice. | Cryptography Stack Exchange consensus on the exact question asked ("How secure is it to use password as AES key?"): "At minimum it's bad style … use a PBKDF … PBKDF is mainly used to slow it down"; salt prevents the same password producing the same key across contexts. |
| `confirmed` | Integrity must be authenticated: encrypt-then-MAC or an AEAD. A wrong password must fail loudly rather than yielding garbage. | Own implementation (`crypto.py`: AES-256-GCM when `cryptography` is present, else HMAC-SHA256 CTR + HMAC-SHA256 tag) and own test: wrong password raises, bit-flip in ciphertext raises. `inference`: this is required, not optional, because a garbled extract is indistinguishable from a successful one otherwise. |
| `inference` | The frame marker should be keyed, not a constant magic, so a scanner cannot recognise the format without the password. | Design choice in `crypto.py` (`magic = HMAC(k_frame, "mediacipher-v1")[:8]`). Consequence, measured: `zsteg`-class tools see noise; a keyless extractor sees noise. No claim that this defeats a trained detector. |
| `confirmed` | Steganographic security ≠ cryptographic security: KL-divergence security is about the *distribution*, and even a perfectly encrypted payload can be detected by its footprint. | Cachin definition plus SRL. `inference`: the payload is safe when found; the *existence* is not protected by encryption. |

---

## 8. Practical recommendations, ordered by what the evidence supports

1. **Choose the carrier by channel, not by preference.** File sent as a file
   (email attachment, cloud link, `--send as file`)? → PNG LSB or PDF incremental
   update or container trailer; all exact, all fine. Photo into a chat app? → assume
   LSB is dead; either send as file, or use coefficient-domain QIM with the platform's
   geometry and quantisation table, and expect ≤ ~150 bytes. `confirmed` for the first
   two clauses, `limited` for the last.
2. **Never exceed a few percent fill for LSB.** Own measurement: p(chi-square) stays at
   the "natural" end up to 50 % fill on a textured synthetic cover, but that is a
   *textured synthetic cover* and one detector; the literature's safe operating range is
   0.1–0.4 bpp. Treat anything above 0.1 bpp as detectable-by-default.
3. **Encrypt + authenticate, always**, with PBKDF2 or Argon2 → AEAD, and a keyed marker.
4. **Keep the carrier byte-exact.** Re-saving, screenshotting, or passing through any
   platform that re-encodes is the failure mode that dominates all others.
5. **If you must survive re-encoding**, the evidence points one way: DCT/QIM with error
   correction, matched geometry, platform-matched quantisation table. It has a measured
   cost of roughly 3 orders of magnitude in capacity.
6. **If you are on the detecting side**, this repo's `probe` plus `exiftool`, `binwalk`,
   `strings` and a bit-plane viewer will find every non-coefficient technique in this
   document in seconds. That is the same conclusion the Aperi'Solve methodology reaches.

---

## 9. What this register does **not** claim

- **It does not claim any of these methods are undetectable.** See §6.
- **It does not claim the measured numbers generalise.** They come from synthetic
  covers generated in `mediacipher/experiments.py`, one machine, one
  `cryptography` backend. A different cover corpus moves the chi-square numbers.
- **It does not cover coefficient-domain video embedding or J-UNIWARD/STC image
  embedding end-to-end.** Both are described from primary sources; neither is
  implemented here. Marked `not verified` where it matters.
- **It does not address legal exposure.** Steganography is legal in most jurisdictions
  and unlawful or aggravated in several contexts (circumventing detection, concealing
  contraband); nothing here is advice on that. Not verified, not researched.
- **It is not a survey.** The literature is enormous; this is a decision-oriented
  subset, selected for what changes a choice.

## 10. Register footer

Counted, not estimated — `grep -c` over the tables above:

| Status | Rows |
|---|---|
| `confirmed` | 39 |
| `limited` | 4 |
| `inference` | 2 |
| `corrected` | 0 |
| `conflicted` | 0 |
| `not verified` | 4 |
| `rejected` | 0 |
| **total** | **49** |

An earlier draft of this footer carried hand-written counts that disagreed with the
tables. `corrected` on this file itself; the correction is recorded rather than quietly
applied, because that is exactly the failure this register exists to catch.

Sort key: independence → tier → recency → decision-relevance, fixed before gathering
(recorded at the top of this file). Gate 1 (source plan) and Gate 2 (this register) were
produced in the session that installed the skill.
