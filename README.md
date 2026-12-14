# media-cipher

Hide an encrypted message inside ordinary media — PNG, WAV, GIF, PDF, MP4 and any
container — with a working toolbox, a test suite, and a claim-level research register
that says plainly what each method survives and what it does not.

```bash
python3 -m mediacipher hide photo.png  -m secret.txt -p "pass phrase" -o out.png
python3 -m mediacipher show out.png    -p "pass phrase" -o recovered.txt
python3 -m mediacipher capacity photo.png     # how much fits
python3 -m mediacipher probe clip.mp4         # where a payload could hide
python3 -m mediacipher bench                  # reproduce every number in the docs
```

Two halves:

- **[`docs/RESEARCH.md`](docs/RESEARCH.md)** — the deep research. Techniques per medium,
  measured capacities, survival under re-encoding, what forensic triage sees, the
  square-root law of capacity, and the crypto layer. Every claim carries one of seven
  statuses (`confirmed`, `limited`, `inference`, `corrected`, `conflicted`,
  `not verified`, `rejected`), produced with the [scry](https://github.com/imgul/scry)
  skill installed at `.claude/skills/scry` and `.agents/skills/scry`.
- **`mediacipher/`** — the implementation those claims were measured against, so the
  document cites numbers from code in the same repo rather than from memory.

## What works, and where it stops

| Carrier | Method | Round trip | Survives re-encode | Detectable by triage |
|---|---|---|---|---|
| PNG | per-channel LSB, keyed shuffle | **exact** | no | chi-square at high fill, bit planes |
| WAV | per-sample LSB (16-bit PCM) | **exact** | no | LSB analysis, spectrogram |
| GIF | palette-index LSB, own codec | **exact** | no | palette-order analysis |
| PDF | incremental update / Info field | **exact** | survives `qpdf` rewrite | `pdfid`, `qpdf --qdf`, `/Prev` walk |
| MP4/MOV | appended trailer / `free` atom | **exact** | survives copy | `binwalk`, atom walk |
| any file | appended trailer | **exact** | survives copy | `binwalk`, size diff |
| JPEG/MP4 | coefficient-domain QIM | not implemented | sometimes | trained detectors |
| MP3/AAC | encoder-side / reservoir | not implemented | only at ~1 B/s | bit-reservoir statistics |

Measured this build, from `reports/bench.json`:

- PNG: 20 kB payload exact, PSNR 57.9 dB at 21 % fill; 93.7 kB max on 640×400.
- Audio: 10 kB exact, SNR 93.8 dB.
- GIF: 3 kB exact with palette reordering and transparency protection.
- PDF: 800 B exact, file still opens, `%PDF` intact.
- MP4: 2 kB exact in a trailer and in a `free` atom.
- JPEG round trip at q95/85/70/50: **0 of 4 payloads survived**.

## Install

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt        # pillow, numpy, cryptography (all optional-but-wanted)
python3 -m mediacipher --help
```

`numpy` makes the keyed shuffle fast enough for large images. `cryptography` selects
AES-256-GCM; without it the stdlib HMAC-SHA256 construction is used (both authenticate).
`ffmpeg` on `PATH` is needed only for the MP4 `udta` metadata mode and for the
media experiments.

## Design rules the code enforces

1. **Encrypt before embedding.** Everything is sealed with an AEAD before a single bit
   is written. A keyless extractor recovers noise.
2. **Keyed marker, not a magic number.** The frame marker is
   `HMAC(k_frame, "mediacipher-v1")[:8]`, so the format is not recognisable without the
   password.
3. **Keyed write order.** Positions come from a Fisher–Yates shuffle seeded by HKDF
   output, which defeats the raster-order detectors (`zsteg`) — and is explicitly *not*
   claimed to defeat RS analysis or a trained model.
4. **Wrong password fails loudly.** Authentication tag mismatch, never garbage output.
5. **Capacities are computed, not guessed.** A test asserts the exact byte growth of a
   trailer, and the frame size is derived from the AEAD backend in use.

## Layout

```
mediacipher/
  crypto.py      PBKDF2 → HKDF, AES-GCM / HMAC-SHA256-CTR, keyed frame
  carrier.py     the embedding protocol every carrier shares (salt trailer)
  bitio.py       bit packing, keyed Fisher–Yates positions, repetition, interleave
  image.py       PNG (numpy), PSNR, chi-square attack
  audio.py       WAV 16-bit PCM
  gif.py         GIF index carrier
  gifcodec.py    exact GIF LZW reader/writer (Pillow re-quantises)
  pdf.py         incremental update + Info field
  container.py   appended trailer, PNG text chunk
  video.py       atom walker, probe, trailer/free-atom/udta
  robust.py      spread-spectrum audio mark that survives MP3 (tiny, audible)
  dctqim.py      QIM in JPEG coefficients: survives re-encoding, not resizing
  experiments.py the eleven measurements behind docs/RESEARCH.md
  cli.py         hide / show / capacity / probe / bench
tests/           35 tests, including the failures that must stay failures
reports/         bench.json — generated, committed so the docs have a citable artefact
scripts/         verify_register.py — fails if the register's footer disagrees with its tables
docs/RESEARCH.md the research register
docs/RESEARCH-VERIFICATION.md  what was re-opened and what was thrown out, source by source
docs/research-prompt.md       the prompt to hand to a browsing-capable model
```

## Tests

```bash
python3 -m pytest -q            # 35 passed
```

The suite deliberately asserts the *negative* results too: a payload must die in a JPEG,
a wrong password must raise, and Pillow must still re-quantise GIF indices (if that ever
passes, the custom codec's justification needs re-checking).

Four of the tests guard the research register rather than the code: the footer's counts
must match the tables above it, no status may sit outside the fixed enum, and the
checker itself is tested against a deliberately corrupted copy. The footer in
`docs/RESEARCH.md` was hand-written and wrong once; it is now machine-checked.

## The robust option (and its price)

Everything above is byte-exact: it works only while the file stays identical. If you
need a mark that survives lossy re-encoding, that is a different product:

```bash
python3 -m mediacipher watermark --hide cover.wav out.wav -m "VX-7734!" -p password
python3 -m mediacipher watermark --show decoded.wav -p password --len 8
```

Measured (`reports/bench.json`, `spread_spectrum`), 8 bytes over 60 s of audio: **exact**
recovery through MP3 at 128k, 64k and 32k — but only at 29 dB SNR or louder, which is
audible. At a genuinely inaudible 35 dB it is 3 % BER, i.e. broken. Capacity is single
bytes per minute. This is not a file channel; it is a codeword channel. See
`docs/RESEARCH.md` §9a for why that ratio cannot be improved by a better algorithm.

## The image-side robust option

Same idea for still images, using JPEG's own coefficients instead of spread spectrum:

```bash
pip install jpeglib
python3 -m mediacipher dctqim --hide cover.jpg out.jpg -m "VX-7734!"
python3 -m mediacipher dctqim --show out.jpg
```

Measured (`dct_qim`): 8 bytes in a 512×512 image, **exact** through re-encoding at Q95,
90, 85, 75 and 60 at 51.5 dB PSNR; survives a 90 % crop; **lost to any resize** —
60 % bit accuracy, i.e. chance, and raising the mark strength does not fix it. The
distinction is *dequantised* vs *quantised* domain: modulating the quantised coefficient
only works at the one quality whose quantisation table matches the cover's, and collapses
at others — including higher ones. That is the mechanism behind the register's
"conditional on matching the destination's table" clause, measured rather than quoted.

## Honest limits

This is not a covert channel that beats a forensic examiner. Container trailers and free
atoms are the first thing a triage tool reports — this repo's own `probe` finds them.
LSB payloads are visible to statistical analysis above a few percent fill. The one
component that survives re-encoding is `robust.py`, and it buys that survival by being
audible and by carrying bytes, not documents — the research register says so with the
measurement attached rather than in a footnote.

MIT.
