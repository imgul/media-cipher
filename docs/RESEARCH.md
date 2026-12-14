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
| `confirmed` | RS analysis, sample-pairs and blind ML detectors do not depend on raster order and still estimate embedding rate. | Survey + Aperi'Solve steganalysis page both list RS analysis as estimating the embedding rate; the literature is unambiguous that randomising positions raises cost, not immunity. `corrected` against a widely repeated misreading — that keying the position permutation is a *defence*: Fridrich's own text says the opposite for scattered payloads, that scattering makes rate estimation *more* accurate by removing local saturation effects, not less. Keying buys protection against naive scanners (`zsteg`, `binwalk -e`, visual attacks), not against statistics. Treat keyed LSB as "survives a scanner, not a statistician". |
| `confirmed` | Modern JPEG steganalysis is a trained-classifier problem, and the best detectors work in the spatial domain even against DCT-domain embedding. | Denemark, Boroumand & Fridrich, *Steganalysis Features for Content-Adaptive JPEG Steganography*: "The most accurate detection of such JPEG steganography is currently achieved with features that are computed in the spatial domain rather than from quantized DCT coefficients." |
| `confirmed` | Old JPEG schemes (Jsteg, F5, OutGuess) are the easy ones; J-UNIWARD-type content-adaptive schemes are the hard ones. | Holub & Fridrich, *Challenging the Doctrines of JPEG Steganography*: "early JPEG-domain stego algorithms, e.g., Jsteg, F5, and OutGuess, introduced quite detectable artifacts into the distribution of DCT coefficients"; UNIWARD "significantly outperform prior art". Their own table: at Q75 and 0.4 bpnzAC, J-UNIWARD ≈ 0.24 detection error vs OutGuess 0.0001 — J-UNIWARD is ~2,400× harder to classify correctly. |
| `confirmed` | Content-adaptive embedding cost, not payload size alone, predicts detectability. | Same table (UNIWARD at 0.1 vs 0.4 bpnzAC) plus this repo's own finding that placement matters: at 0.02 % fill a JPEG round trip still killed the payload, because the *channel* destroyed it, not a detector. `corrected` on the common assumption "smaller payload = safe": smaller payload reduces *detection* risk and does nothing for *recompression* risk. |

### 1.3 Robustness: the number that changes decisions

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Any JPEG re-encode destroys spatial-domain LSB payloads, at every quality tested. | Own measurement, bench `jpeg_survival`: qualities 95/85/70/50, payload 4,000 B, **0/4 survived**. Corroborated by the practitioner measurement: "Every catastrophic failure I measured came out at roughly 50 % bit error rate, which is the same as guessing" (dev.to, Sep 2026) and by the Aperi'Solve note "JPEG recompression destroys pixel LSBs". |
| `confirmed` | Repetition coding does not rescue it — a re-encode is a whole-block error, not sparse noise. | Own measurement, bench `repeat_ecc`: repeat=1 and repeat=3 both fail at JPEG q95; fill rises from 2.2 % to 6.5 % for nothing. The practitioner says the same from the other side: "both Reed–Solomon and bit repetition assume errors are sparse"; when the damage is whole-block "turning the feature off fixed it". |
| `confirmed` | DCT-domain embedding with quantisation-index modulation *can* survive re-encoding; survival is conditional on matching the destination's quantisation table and geometry. | Two independent open-source implementations report measurement: `bwboesch/Steganograph` ("0 bit-errors down to JPEG Q60 (Δ≥20)" for DCT/QIM, but "~50 % bit-errors at ×0.5" resize), and `Rijzzz/resilient-dct-stego` ("DCT steganography that survives WhatsApp and Instagram compression", QIM + Reed–Solomon RS(24,14) + 16-way interleaving + drift feedback). Also the dev.to measurement: re-encoding on Meta's own table moved survival "from 85.9 % to 100 %". **Now reproduced here** — see the next row, which also identifies the specific mechanism behind the "matching the quantisation table" clause. |
| `confirmed` | The clause that matters is *which domain you modulate*. QIM against the cover's own quantised table fails, and fails confusingly: it works at one re-encode quality and collapses at others, including **higher** ones. Modulating the **dequantised** coefficient instead survives every quality tested. | Own measurement, bench `dct_qim` (`mediacipher/dctqim.py`), 512×512 cover, 8-byte payload: quantised-domain embedding gives 100 % only at the quality whose table happens to match (Q90), and 51–54 % bit accuracy at Q95, Q85, Q75, Q60 — i.e. chance. Dequantised-domain embedding gives **exact** recovery at Q95/90/85/75/60, with `stream_bit_accuracy` 98.2 % at Q50 and 99.1 % at Q40, at 51.5 dB PSNR. The cause is arithmetic, not noise: the payload is written against the cover's table (Q92: min step 1) and read against the re-encode's (Q85: min step 5), so the same coefficient means a different parity. `corrected` on the loose way the claim is usually stated — it is not "survives re-encoding" in general, it is "survives *if* the modulation domain is table-independent". |
| `confirmed` | DCT/QIM survives **cropping** but not **resizing**, and no amount of extra amplitude fixes the resize case. | Same bench. Crop 90 % (grid preserved): exact, 100 %. Resize ×0.5 and ×0.8 (grid broken): 60.7 % bit accuracy — chance-plus-noise — and identical at both scales, because the loss is structural. A WhatsApp-shaped chain (1600 px + Q70) gives 61.6 %. Raising the step from 60 to 90 *lowers* the low-quality result (85.7 % at Q40 vs 99.1 %), so the intuitive "push harder" answer is wrong here. This is the §9a synchronisation result in its purest form: the payload is desynchronised, not degraded, and amplitude is not the lever. |
| `corrected` | "Bit error rate" in a stego register must be measured on the **bit stream**, not on whether extraction succeeded. | Own measurement, this module's own first draft: `extract` returned `None` whenever the 4-byte magic failed to match, which reported a 2-bit error at Q50 as **0 % bit accuracy — total loss** — when the stream was 98.2 % correct and plainly repairable with an error-correcting code. All-or-nothing extraction conceals near-misses and makes a technique look useless exactly when it is closest to working. `stream_bit_accuracy` exists because of this; the register reports both numbers. |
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
| `confirmed` | Band-limited spread spectrum survives lossy audio re-encoding where LSB does not, and the BER after MP3 is the same as the BER with no attack at all. | Own measurement, bench `spread_spectrum` (`mediacipher/robust.py`): 8 bytes over 60 s, per-bit keyed PN in 300–4000 Hz, 16× repetition. At α=0.06 (29.2 dB SNR) and α=0.12 (23.2 dB) recovery is **exact** through MP3 at 128k, 64k and 32k; at α=0.03 (35.2 dB) it is 3.1 % BER at *every* bitrate including clean. `inference`: the codec is not the limiting factor, the host signal is — which is the mechanical reason LSB dies and correlation does not. |
| `confirmed` | The price of that robustness is a payload of single-digit bytes per minute and an audible mark. | Same bench: `capacity_bytes` at these settings is 3 bytes/minute; error-free delivery needs ~23 dB SNR, which is plainly audible on quiet material. Attenuating to a genuinely inaudible 35 dB breaks the payload. This is the trade the whole robustness literature is about, measured on this machine. |
| `confirmed` | Cinavia is the only widely deployed watermark designed to survive the analog hole — and its robustness is a vendor claim, not an independently benchmarked result. | Verance/VCMS/AV, mandatory in consumer Blu-ray players since 2012; audible-band, single-channel-sufficient, designed against lossy compression, downmixing and microphone re-recording; a documented community test triggered the mute from a camcorder pointed at a wall. `not verified` on the robustness claim itself: I found no independent public benchmark, and that absence is the finding. |
| `limited` | MP3Stego's own compression+encryption is 3DES and zlib — legacy, not what you should build today. | Tool description is explicit: "compressed with zlib and encrypted with 3DES". True of the tool; not a recommendation. Key derivation guidance for a modern build: PBKDF2 → AES-GCM (see §7). |

---

## 3. Video

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Container-level hiding (appended bytes, `free` atoms) is exact and trivially detectable. | Own measurement, bench `container_roundtrip`: trailer and free-atom payloads both exact, growth 2,094 / 2,102 B; own `probe` lists both. Independent: the MP4-forensics writeup found "a 7.4 KB free atom after the real video and audio data (mdat)" — the same trick in the wild. |
| `confirmed` | In H.264, quantised transform coefficients give the most capacity; motion vectors alone give less, and only the combination approaches still-image payload ratios. | Lachner & Böhme, *Payload in Motion* (IH&MMSec '26 best-paper-labelled, open access), abstract: "quantized transform coefficients offer the highest capacity by a margin. Only if combined with motion vector steganography, payload ratios close to the ones offered by grayscale still image steganography can be achieved." |
| `confirmed` | The video literature is not comparable across papers because capacity metrics differ. | Same paper: "there is no consensus on the capacity metric used to report findings", listing bits per pixel / per frame / per IPM / per non-skipped MV / per non-zero AC coefficient. This is a *correction* to any table that ranks those numbers against each other. |
| `confirmed` | Coefficient/motion-vector embedding causes distortion drift, and drift compensation is mandatory for intra-frames. | Multiple sources agree: the HEVC double-layer paper ("QDCT/QDST-based steganographic methods will cause distortion drift seriously … distortion compensation optimization method"), and the H.264 secret-sharing paper's framing of intra-frame drift as "a big problem". |
| `not verified` | A practical ffmpeg-based recipe for coefficient-domain video stego. | ffmpeg's CLI exposes no coefficient hooks; doing this needs libx264/libx265 instrumentation or an encoder-side library. Not implemented here; `mediacipher/video.py` says so in its docstring. Confirmed by the implementations below: every one of them modifies an *encoder*, not a filter graph. To settle: modify x264's `macroblock.c` quantisation step, rebuild, embed with STC, measure against a trained detector. |
| `confirmed` | AV1 motion-vector embedding is implemented and measured end-to-end, with real capacity and quality numbers. | Malec, *Ukrywanie informacji w strumieniu wideo AV1 z wykorzystaniem wektorów ruchu*, BSc thesis, Warsaw University of Technology, 2026 — full 49-page PDF read (Polish; code in C). Modifies libaom's `av1_rd_pick_partition` and prediction-mode selection so that 4 bits ride in the two fractional bits of each motion-vector difference component, with the high-precision LSB deliberately left unused at the speed settings used. Capacity, 1080p30, 180-frame clips: coffee 21.0 kB (0.57 % of file, 934 bit/frame), view 9.69 kB (0.29 %), vlog 43.0 kB (1.44 %), downhill 83.2 kB (1.77 %, 3.70 kbit/frame). So ~1–4 kbit per 1080p frame — this is a control channel, not a file channel. Two real implementation details worth keeping: a 4-bit group of all zeros is unencodable (a zero difference cannot carry non-zero fractional bits), so the encoder forces the fourth bit and advances by 3; and `reuse_prev_rd_results_for_part_ab` must be disabled because it reuses blocks in a different order and corrupts the bitstream. |
| `confirmed` | The quality cost of motion-vector embedding is smaller than the cost of the encoder settings needed to make it possible — and on high-motion content it is still visible to humans. | Same thesis, Tables 1–5 and the perceptual test (N=30). VBR: PSNR drops 0.81–3.03 dB and VMAF 0.19–3.83. But the isolated control experiment (Table 3, downhill) shows full-feature encoder 30.94 dB → restricted-settings encoder 28.17 dB → with message 27.91 dB: **most of the loss is the settings, not the payload**. And the 30-person perceptual test found 83.3 % correctly identified the stego clip for the high-motion sequence under VBR — versus ~50 % chance. `corrected` on "motion-vector stego is imperceptible": it is imperceptible *on low-motion content*, and visibly not on high-motion content, which is exactly the content where capacity is highest. Capacity and invisibility trade against each other here more sharply than for images. |
| `confirmed` | Video *watermarks* (not stego payloads) do survive real platform upload → download pipelines. | Fu, Liang, Lu, Wang & Tang, *Robust and blind video watermarking against online sharing platforms*, Scientific Reports 15:7860 (2025), open access — results section read. Watermarked videos uploaded to and downloaded from **YouTube, TikTok and Bilibili**; normalised correlation stays above 0.9 across platforms (Abstract and Table 12), and above 0.96 for `MNC` under rotation. Design is ring/wedge-shaped embedding in the DTCWT low-frequency domain chosen for rotation invariance — i.e. a synchronisation trick, the same lesson as the image case. **Caveat that limits its transfer**: this is a copyright watermark, so the payload is an identifier, not an arbitrary message; capacity is correspondingly tiny. It proves the *channel* can carry a few robust bits, not that it can carry a file. Independent: FlowMark (arXiv:2607.05261, Asnani/Agarwal/Collomosse, 6 Jul 2026) reports 128-bit recovery under "YouTube and Facebook re-encoding" at up to 50.08 dB PSNR — 128 bits, again identifier-scale. |
| `not verified` | A runnable, maintained implementation of H.264/HEVC coefficient-domain embedding that builds today. | Repositories confirmed to exist through the API, but none was built or run here, so "runnable" is unestablished in every case: `mohamgp/DataHidingH264` (C, JM-based, pushed 2022-06-08; renamed from `m-ghasempr`, which now redirects), `sjilss/h264_qdct_ptc` (Batchfile, pushed 2022-11-10 — README states it releases only "associate/necessary revised .c files" until publication, so the source is incomplete by design), `drgaliano/HEVCSteganography` (MATLAB, pushed 2020-06-30), `NKTriS/h265-stego-labtainer` (HTML, pushed 2026-05-26, a Labtainer teaching exercise, not a production tool). `LukasBommes/mv-extractor` (410★, pushed 2025-10-14) is the maintained one and **only extracts** motion vectors — no embedding path, so it is an analysis tool, not a carrier. Verdict: public code exists, *verified-runnable* code does not, and the only end-to-end measured video result in this register is the AV1 thesis above. |
| `confirmed` | Subtitle tracks, attachments and chapter titles are the other real hiding place in containers, and `ffprobe` shows them in seconds. | Aperi'Solve video page: "The most common video trick is not stego in the pixels at all — it is a second track … `ffprobe` lists them in seconds". |
| `confirmed` | Video stego has **no measured real-world prevalence at all** — so the coefficient-domain work above is a research frontier, not a description of an observed channel. | ARES 2024 survey, read in full: across 106 stegomalware cases there are "0 cases of video Steganography". This is an *absence measurement over a defined corpus*, not an assumption — it is the strongest available statement, and it is still only "nobody has published one", not "none exists". Consequence: capacity and detectability numbers for video describe what is *possible*, while container-level tricks are what is *observed*. |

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
| `confirmed` | Measured over 106 real stegomalware cases (133 reports, to June 2024), media stego is overwhelmingly image stego: PNG 17, JPG 13, BMP 6, GIF 2, WAV 2, **video 0**. | Strachanski, Petrov, Schmidbauer & Wendzel, *A Comprehensive Pattern-based Overview of Stegomalware*, ARES 2024, DOI 10.1145/3664476.3670886 — read in full. Verbatim: "*None* of the evaluated malware used video formats as cover"; "only two malwares, *rhadamanthys* and *MoneroMiner*, hid data in audio (WAV) files"; network stego 61 of 106, media 36, text 20. The two audio cases are both trivial (append-after-EOF, LSB). |

---

## 6. The theory you actually need: how much can you hide?

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | Secure payload grows as √(cover size) for imperfect stegosystems under a stationary Markov cover model. | Filler, Ker & Fridrich 2009 (SPIE), abstract: "the absolute size of secure payload appears to only grow with the square root of the cover size … give a formal proof of this law for imperfect stegosystems". Their F5 experiment fits n^0.53 and n^0.54. |
| `confirmed` | The √n law has two parts that must not be conflated: as a **theorem** it holds only for artificial cover models, while as a **rule of thumb** it survives contact with real media. | Ker, *The Square Root Law of Steganography: Bringing Theory Closer to Practice*, IH&MMSec '17, DOI 10.1145/3082031.3083235 — read in full. Verbatim: "As a *mathematical theorem,* it is unfortunately limited to artificial models of covers that are a long way from real digital media objects: independent pixels or first-order stationary Markov chains. It is also limited to models of embedding where the changes are uniformly distributed and, for the most part, independent." And on the empirical side: "Close adherence to a square root capacity law was observed, even though pixels in digital images are far from independent". The paper's own contribution is to extend the theorem to Markov random fields, including inhomogeneous chains and Ising models, and to state a *conjecture* for adaptive embedding. `corrected` on the row above: that row is stronger than the theory supports unless this boundary is stated. |
| `confirmed` | Linear capacity is only achievable for *perfectly secure* systems, which for real media is not achievable. | Same paper: "steganographic capacity of perfectly secure stegosystems grows linearly … In practice, however, neither the Warden nor the Steganographer has perfect knowledge of the cover source and thus it is unlikely that perfectly secure stegosystems for complex covers … will ever be constructed." |
| `confirmed` | Security is defined against a distribution, not against a tool: ε-security is KL divergence between cover and stego distributions (Cachin 1998); perfect security is KL = 0. | Two independent papers restate and use Cachin's definition verbatim (ICLR 2023 minimum-entropy-coupling paper; ACL 2026 rotation-range-coding paper). |
| `inference` | Therefore "my payload passed zsteg" is not a security result. It is one sample against one detector. The only defensible statement is "empirically undetected by detector D on corpus C at rate r". | Follows from the two claims above plus the SRL. Labelled `inference` because no single paper states it in that form. |
| `not verified` | Any absolute number of the form "an image at rate r is X % detectable". | Detectability is a function of the detector and the corpus; every published number is conditional on both. To settle: run StegExpose/SRM/SRNet on the same corpus at matched payloads — out of scope for a laptop, and out of scope for this register. |
| `confirmed` | In a blind test of the open internet, nobody found a hidden message: ~3 million images, 0 recovered. | Provos & Honeyman, *Detecting Steganographic Content on the Internet*, NDSS 2002 — full paper read. Verbatim: "We have analyzed two million images downloaded from eBay auctions and one million images obtained from a USENET archive but have not been able to find a single hidden message." Zero here is an artefact of the *detector and dictionary*, not proof of absence — the paper reports it as a null result, and it should be read the same way. |
| `confirmed` | Detector choice changes the verdict by more than the payload does: on one corpus, hand-crafted features beat a dedicated CNN by 25 AUC points. | `cgaffga/phasmcore`, `eval/README.md`, read in full (last commit 2026-12-12). Same-data comparison, BOSSbase grayscale n=1,496: dedicated CNN AUC 0.556 ± 0.003 vs hand-crafted XGBoost AUC 0.803 ± 0.009, which the repository labels "NEW CEILING, +25 AUC points above the CNN on identical data". A near-chance CNN result is therefore *not* evidence of undetectability. Caveat that matters: this is a maintainer's own benchmark of a commercial product, one cover source, one payload regime. |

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
7. **Do not choose video for a message you actually need to deliver.** The only measured
   end-to-end video result in this register carries **~1–4 kbit per 1080p frame** (935 B
   for a 6 s 1080p clip at the low end, 83 kB at the high end), needs a rebuilt encoder,
   and loses most of its quality budget to the encoder settings that make it possible;
   on high-motion content 83 % of viewers spotted it in a blind test. Real malware used
   video **0 times** in 106 cases (ARES 2024). Video is where a carrier is technically
   possible and practically the worst choice — unless what you want to send is an
   identifier, in which case a watermark survives YouTube/TikTok/Bilibili upload. The
   split is capacity vs robustness, and it is the same split as everywhere else.

---

## 9. Delivery channels: the transport destroys more payloads than any detector

This section exists because the largest measured failure mode in the whole corpus is
not steganalysis — it is the recompression the recipient's app applies by default.
Numbers here come from independent measurement of the platforms themselves, not from
steganography papers, which mostly assume a clean channel.

| Status | Claim | Evidence |
|---|---|---|
| `confirmed` | WhatsApp standard photo mode resizes to ~1600 px on the long edge, re-encodes as JPEG, and strips EXIF — and **Document mode sends the original bytes untouched**. | Three independent measurements agree: a vendor blog (SammaPix, real site, cited path in the submitted register was fabricated) states the resize/re-encode/strip sequence and names Document as the bypass; AccioPix, a measured 2026-09-07 five-client test, reports "in standard quality, to between 1280 and 1600 pixels on the long side depending on the sending device … with the camera metadata removed" and "The one route that sends the original is Document"; WhatsApp's own partner documentation (Superchat help centre) states 2 GB document transfer "bypasses compression entirely". `corrected`: quality is client- and source-dependent (approximate q 67–92 in the measured test), so any single "WhatsApp uses quality X" figure is false. |
| `confirmed` | The channel, not the algorithm, decides survival: the same stego JPEG recovers 100 % as a document and 0 % as an image. | ShadowPost benchmark, 270 real delivery trials over 6 channels (`Arman-Khan-24/ShadowPost`, `phase5_results/platform_trials.csv`; repo genuine, **Claude's trial counts were garbled** — it reported 27 trials/channel and 384-bit payloads; actual is 45/channel and payloads up to 25 MB). Measured: Discord 45/45, WhatsApp **document** 45/45, Telegram `sendPhoto` 36/45, X 0/45, Instagram 0/45, WhatsApp **image** 0/45; mean BER on the failures ≈ 0.49–0.50, i.e. chance. The failures are attributed to spatial lattice desynchronisation (rescale shifts the 8×8 DCT grid), not to coefficient destruction. |
| `confirmed` | Telegram's photo path resizes and can drop EXIF; survival depends on the cover already matching Telegram's ~1280 px envelope. | Same benchmark: 36/45 with the failure mode stated as "survives when cover dimensions match Telegram 1280px envelope". Corroborated by the practitioner report of a 3456×4608 JPEG arriving as 1280×960 with tested EXIF removed. `inference`: pre-conditioning geometry before embedding is worth more than any error-correction choice. |
| `confirmed` | Signal states plainly that it always compresses photos and always strips EXIF — by design, not by bug. | Verified through the GitHub API, not a summary: `signalapp/Signal-Android` issue #11477, "Sent photos are compressed", opened 2021-07-21; maintainer `greyson-signal`, 2021-07-26: "Signal will always strip out EXIF data by default, and we will always compress photos by default." Verbatim match to the submitted quote. The same thread documents the obvious workaround (send as a file/archive), which is why the file path is the only byte-exact route on every platform measured. |
| `not verified` | Per-platform quantisation tables and resize kernels as reproducible constants. | One submission offered a full 8×8 luminance table claimed stable across 82 WhatsApp outputs. The *shape* is plausible (non-Annex-K, minimum 6) and consistent with independent reports of nonstandard tables, but the source was a practitioner post whose URL the submitter admitted it did not have. Not usable as a number. To settle: send a fixed cover through each client/version, parse `DQT` with Pillow, and record the table per build — cheap, and nobody in this corpus has actually done it across versions. |

---

## 9a. What survives *any* channel: the robustness frontier

The question this section answers is "what cannot be caught, and cannot be destroyed
when the file is shared". The honest short answer is: **a watermark, not a stego
message.** Those are different products with different physics, and conflating them is
the most common error in this literature. Below is what each class actually survives,
with the class of method that achieves it.

### The three things being asked for are mutually exclusive in pairs

| Want | Cost |
|---|---|
| **Undetectable** (steganalysis-resistant) | payload must be tiny *and* the detector set not known; gives up robustness |
| **Survives re-encoding / resizing / cropping** | payload falls to tens–hundreds of bits; signal must be strong enough to hear/see |
| **Survives screen recording or a camera pointed at a screen** | payload falls to ~32–127 bits, PSNR drops to ~31 dB, and the mark is *designed to be perceivable-adjacent* |
| **Survives all of the above with a file-sized payload** | does not exist. Not "is hard": is excluded by capacity arithmetic. |

The trade is not a technology gap that better models will close. `arXiv:2510.12812`
establishes capacity upper bounds under a PSNR constraint and a *linear* robustness
constraint, and finds that even under the most aggressive crop-and-rescale, a 256×256
image should hold ≥904 bits — i.e. current models are far *below* the bound, so capacity
is not the wall. The wall is elsewhere: the same paper notes robustness to geometric
transformation is fundamentally a **synchronisation** problem, not a signal-strength
problem, and `arXiv:2609.01050` measures the three mechanisms that break block-grid
schemes (payload-grid desynchronisation, codec distortion that resists training, and a
narrowing usable-strength window) and finds none of them are fixed by more training.

### What actually survives, ranked by how much abuse it takes

**1. Audio copy-control watermarks — the strongest real-world existence proof.**
**Cinavia** (Verance, VCMS/AV) is the only widely deployed mark designed to survive the
*analog hole*. It rides in the audible band, one channel is enough, and Verance's design
claim is that it survives lossy compression (MP3, DTS, Vorbis), downmixing, broadcast,
and re-recording through a microphone. It has been mandatory in consumer Blu-ray players
since 2012, and there is a documented community report of a camcorder pointed at a wall
with a movie playing in the background triggering the mute. Two limits matter: the
payload is a few bits identifying a *policy*, not a message; and it only works because
players are compelled to enforce it — "requires a Cinavia-enabled player" is the whole
mechanism. **Caveat: this robustness rests on the vendor's design claim, not on an
independent public benchmark.** I could not find one, and that absence is itself a
finding.

**2. Neural audio watermarks — robust to ordinary handling, not to resynthesis.**
AudioSeal (16-bit payload, ICML 2024) survives MP3 to 32 kbps and 16→8→16 kHz resampling
with 100 % message accuracy in an independent small replication; it also survives AAC
64 kbps. But **neural codec round-trips destroy it**: AudioMarkBench measures EnCodec/DAC
resynthesis driving its bit-error rate to ~98 %, and a 2026 cross-codec study reports it
"catastrophically fails" against SpeechTokenizer, Mimi, SNAC and NanoCodec while
surviving DAC. Same pattern for WavMark, which MP3 alone can remove. The lesson
generalises: **neural marks are robust to the distortions in their training set and
brittle outside it** — `arXiv:2609.01050` calls codec-induced distortion the mechanism
that training cannot fix.

**3. Neural video watermarks — 96–256 bits through compression and crop.**
VideoSeal (Meta, `arXiv:2412.09492`, open weights) carries 96 bits, or 256 bits in v1.0,
and is the most robust model under *combined* H.264 CRF30 + brightness + 50 % crop,
reaching log₁₀(p) ≈ −6.1. Two design details are worth stealing regardless of method:
**temporal propagation** (embed once every *k* frames and copy the distortion, so the
extractor can average over time) and **extractor-only fine-tuning** (freeze the embedder,
train the reader — robustness improves with zero quality cost). But note what the same
paper shows: under purely geometric attack, bit accuracy collapses toward 0.5 (chance) —
0.52–0.76 depending on corpus. **Compression is beaten; geometry is not.**

**4. Classic video watermarks through real platforms — a few hundred bits.**
Verified in the previous pass: Scientific Reports 15:7860 reports NC > 0.9 for marks
uploaded to and downloaded from YouTube, TikTok and Bilibili, and FlowMark reports 128
bits through YouTube/Facebook re-encoding. The trick that buys this is **rotation- and
crop-invariant synchronisation** (ring/wedge embedding in a transform domain), not
stronger signalling. That is the single most transferable insight in this whole section:
*robustness to geometry is pattern design, not amplitude.*

**5. Screen-shooting / camera-recapture — ~32–127 bits at ~31 dB PSNR.**
This is the "cannot be destroyed by any transfer" case taken literally, and the numbers
are unforgiving. Current work reports 127-bit payloads at PSNR 30.94 dB / SSIM 0.94 with
1–3 % BER across distances and angles (PIMoG-style noise layers plus a JND perceptual
loss); older schemes sit at 32–64 bits; the best recent invertible-network result claims
400 bits at 99.8 % extraction accuracy but at 128×128 resolution. Every one of these is
an *identifier*, and every one is trained against a simulator of moiré, perspective,
defocus, motion blur and sensor noise. Two hard limits are stated by the authors
themselves: 50 % crop or translation beyond the ring radius breaks extraction, and
screen *recording* (as opposed to a still) is still described as unsolved.

### What this means for this project, concretely

The repository now implements the class that answers the question, and measures its
price. `mediacipher/robust.py` is band-limited spread spectrum in 300–4000 Hz with a
per-bit keyed PN and 16× repetition. Measured in `reports/bench.json` (`spread_spectrum`),
8 bytes over 60 seconds of audio:

| mark amplitude | SNR | clean | MP3 128k | MP3 64k | MP3 32k |
|---|---|---|---|---|---|
| α=0.03 | 35.2 dB | 3.1 % BER | 3.1 % | 3.1 % | 3.1 % |
| α=0.06 | 29.2 dB | **exact** | **exact** | **exact** | **exact** |
| α=0.12 | 23.2 dB | **exact** | **exact** | **exact** | **exact** |

Three results from doing it rather than reading about it:

- **The codec is not the limiting factor; the host signal is.** At every amplitude the
  BER after 32 kbps MP3 is *the same* as the BER with no attack at all. MP3 removes the
  same energy it would remove from any 300–4000 Hz signal, and the correlation
  integrates back the rest. This is why spread spectrum works where LSB dies — LSB is
  destroyed by re-quantisation, correlation is not.
- **The binding constraint is audibility, and it is severe.** 8 bytes needs ~23 dB SNR
  to be error-free. That is not subtle — it is plainly audible on quiet passages. At
  35 dB (a genuinely inaudible mark) the payload is 3 % BER, i.e. broken. Capacity:
  `capacity_bytes` caps at 3 bytes per minute at these settings.
- **An implementation trap worth recording:** a single PN shared across the signal does
  not work. Every block then sees nearly the same low-frequency coefficients, the bits
  become indistinguishable, and extraction fails *on clean audio*. The PN must be
  derived per-bit from the key and the bit index.

### The two ways to get "never lost" that do not depend on the media at all

Both are outside this project's threat model but they are the honest answer for anyone
who needs a message to arrive intact, so:

- **Reed–Solomon over a container trailer + a platform that sends the file as a file.**
  Already measured here: 100 % for WhatsApp Document mode, 0 % for WhatsApp image mode
  (`docs/RESEARCH.md` §9). The channel, not the algorithm, decides.
- **Do not put it in the media.** A short code, a key, and an out-of-band store. Every
  robust-watermark paper that reports a few hundred bits is describing an *identifier
  pointing at a database* — `arXiv:2609.01050` states the consequence plainly: the
  watermark's usefulness "ends the moment access to that database is lost".

### What is genuinely still open

- **No independent break of Cinavia.** Its reputation is vendor-claimed. Consumer tools
  exist (a pitch-shift by 13 % reportedly renders it unreadable, at an audible cost;
  DVDFab sells a track-replacement removal), but I found no peer-reviewed attack. Treat
  both the robustness claim and the attacks as unverified.
- **Screen *recording*** (video, not a still) of a watermarked video, through a platform
  re-encode, is not solved by any paper I opened.
- **Nobody has published a payload that is simultaneously** >1 kB, >35 dB SNR, and
  robust to crop+rotate+recompress. The bounds say it may be possible
  (`arXiv:2510.12812`); no method reaches it.

## 10. What this register does **not** claim

- **It does not claim any of these methods are undetectable.** See §6.
- **It does not claim the measured numbers generalise.** They come from synthetic
  covers generated in `mediacipher/experiments.py`, one machine, one
  `cryptography` backend. A different cover corpus moves the chi-square numbers.
- **It does not claim coefficient-domain video embedding or J-UNIWARD/STC image
  embedding end-to-end.** Both are described from primary sources; neither is
  implemented here. Marked `not verified` where it matters.
- **It does not import a citation it did not open.** Three external research registers
  were submitted for this file; their sources were re-fetched one by one and the
  results are in `docs/RESEARCH-VERIFICATION.md`. Anything whose locator did not resolve
  is absent from this register rather than silently downgraded — including at least one
  case where the finding was real and only the URL was invented.
- **It does not address legal exposure.** Steganography is legal in most jurisdictions
  and unlawful or aggravated in several contexts (circumventing detection, concealing
  contraband); nothing here is advice on that. Not verified, not researched.
- **It is not a survey.** The literature is enormous; this is a decision-oriented
  subset, selected for what changes a choice.

## 11. Register footer

Counted, not estimated — `grep -c` over the tables above:

| Status | Rows |
|---|---|
| `confirmed` | 56 |
| `limited` | 4 |
| `inference` | 2 |
| `corrected` | 1 |
| `conflicted` | 0 |
| `not verified` | 6 |
| `rejected` | 0 |
| **total** | **69** |

Recounted after the §1.3 DCT/QIM additions, the §2 robust class and §9a. The command is:

```
awk '/^## 11\. Register footer/{exit} {print}' docs/RESEARCH.md \
  | grep -c '^| `confirmed` |'
```

The awk guard matters: the table below itself contains `|` `status` rows, so an
unguarded `grep -c` over the whole file overcounts by exactly the footer's own seven
rows. That is how this file got its first wrong footer.

An earlier draft of this footer carried hand-written counts that disagreed with the
tables. `corrected` on this file itself; the correction is recorded rather than quietly
applied, because that is exactly the failure this register exists to catch.

Sort key: independence → tier → recency → decision-relevance, fixed before gathering
(recorded at the top of this file). Gate 1 (source plan) and Gate 2 (this register) were
produced in the session that installed the skill.
