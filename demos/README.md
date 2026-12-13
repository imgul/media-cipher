# Audible A/B: the robustness tradeoff, not a mockup

Three MP3s of the same 30 s synthetic chord bed, all encoded at **128 kbps** after
the fact so the comparison is honest:

| file | mark | SNR | payload recovered after MP3? |
|---|---|---|---|
| `robust_original.mp3` | none | — | nothing (no mark present) |
| `robust_quiet.mp3` | α=0.03 | 32.1 dB | **`VP-7634!`** — was `VX-7734!`, i.e. **silently wrong** |
| `robust_survives.mp3` | α=0.12 | 20.1 dB | `VX-7734!` — exact |

Listen to `original` then `quiet`: the difference is small and easy to miss. Listen to
`survives`: it is obvious. That is the whole finding in one pair of files — the
inaudible setting fails *confidently*, returning a valid-looking codeword with two bits
flipped, which for an 8-byte message is a total loss.

Reproduce:

```bash
python3 -m mediacipher watermark --hide cover.wav out.wav -m "VX-7734!" -p demo --alpha 0.12
ffmpeg -i out.wav -b:a 128k out.mp3 && ffmpeg -i out.mp3 -ac 1 -ar 44100 back.wav
python3 -m mediacipher watermark --show back.wav -p demo --len 8
```

These are synthetic tones, not music, so that nothing about the result depends on
licensing or on a particular recording. The caveat that matters: a synthetic chord bed
is *harder* to hide in than dense music (less masking) and *easier* to hear the mark in
during quiet passages. Real music sits between these extremes.
