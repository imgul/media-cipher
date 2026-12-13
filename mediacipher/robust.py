"""Robust (spread-spectrum) audio watermark — the class that survives sharing.

Every other module in this package hides bytes *exactly*. That only works while the
file stays byte-identical. This module makes the opposite trade: a small payload
that survives lossy re-encoding, at the cost of audible energy and tiny capacity.

Why this survives where LSB does not
------------------------------------
LSB replacement puts one bit in one sample, and an MP3 encoder discards those
samples wholesale. Spread spectrum multiplies each bit by a pseudo-noise sequence
and adds it to a whole block of samples. The codec attenuates the signal, but
attenuation does not destroy the *correlation* with the keyed sequence — and
correlation over thousands of samples integrates the signal back out of the noise.
What annihilates LSB (re-quantisation) barely touches a correlator.

The three costs, stated up front because they are the whole point:
  * capacity is tens of bits per minute of audio — a control channel, nothing more
  * at the amplitude needed to survive 64 kbps MP3 the mark is audible on quiet
    material (measured in ``exp_spread_spectrum``; see docs/RESEARCH.md §9)
  * it is not undetectable. A correlator that knows the key can read it, and an
    attacker who knows the algorithm can subtract it. Robust to ordinary
    handling, not to a targeted removal attack.

Design
------
One bit per block of ``B = len(host) // nbits`` samples. Each block gets its own
PN sequence, derived from the key and the block index, so blocks are mutually
independent — this is what makes per-bit correlation possible at all. A shared
PN across the whole signal (the obvious implementation) is a bug: every block
sees nearly the same coefficients, so the bits become indistinguishable.
"""

from __future__ import annotations

import hashlib

import numpy as np

BAND = (300.0, 4000.0)     # Hz: a band MP3, AAC and AAC-HE all preserve
DEFAULT_ALPHA = 0.03       # mark amplitude relative to host peak


def _bit_pn(n: int, key: bytes, index: int, fs: int,
            band: tuple[float, float] = BAND) -> np.ndarray:
    """Band-limited pseudo-noise of length ``n`` for bit ``index``."""
    seed = int.from_bytes(hashlib.sha256(key + index.to_bytes(4, "big")).digest()[:8], "big")
    rng = np.random.default_rng(seed)
    spec = np.zeros(n // 2 + 1, dtype=complex)
    freqs = np.fft.rfftfreq(n, 1.0 / fs)
    lo, hi = band
    sel = (freqs >= lo) & (freqs <= hi)
    spec[sel] = np.exp(2j * np.pi * rng.random(int(sel.sum())))
    out = np.fft.irfft(spec, n)
    std = out.std()
    return out / std if std > 1e-12 else out


def _bits(payload: bytes) -> list[int]:
    return [(byte >> (7 - i)) & 1 for byte in payload for i in range(8)]


def _unbits(bits: list[int]) -> bytes:
    out = bytearray()
    for i in range(0, len(bits) - 7, 8):
        byte = 0
        for b in bits[i : i + 8]:
            byte = (byte << 1) | b
        out.append(byte)
    return bytes(out)


def capacity_bytes(samples: int, min_block: int = 6000, rep: int = 1) -> int:
    """Payload bytes that fit while keeping ``min_block`` samples per bit.

    The 6000-sample floor is empirical: below it the correlator cannot outvote the
    host signal at any amplitude that stays inaudible. At 44.1 kHz that is about
    136 ms per bit, i.e. ~7 bit/second, i.e. ~60 bytes per minute.
    """
    return max(0, samples // (min_block * rep) // 8)


def embed(host: np.ndarray, payload: bytes, key: bytes, fs: int,
          alpha: float = DEFAULT_ALPHA, rep: int = 1) -> np.ndarray:
    """Add a spread-spectrum mark carrying ``payload`` to mono float ``host``.

    ``rep`` repeats each bit with an independently keyed PN, and the extractor
    sums the soft correlations. This is what drives the error rate to zero: it is
    not redundancy in the coding-theory sense, it is extra integration time bought
    at the cost of capacity.
    """
    bits = _bits(payload)
    n = len(host)
    per = n // (len(bits) * rep)
    if per < 64:
        raise ValueError(
            f"payload too large: {len(payload)} B x rep={rep} needs "
            f"{len(bits) * rep} blocks in {n} samples"
        )
    mark = np.zeros(n)
    for i, bit in enumerate(bits):
        sign = 1.0 if bit else -1.0
        for r in range(rep):
            idx = i * rep + r
            pn = _bit_pn(per, key, idx, fs)
            mark[idx * per : (idx + 1) * per] = sign * pn
    peak = float(np.max(np.abs(host))) or 1.0
    return host + alpha * peak * mark / (float(np.max(np.abs(mark))) or 1.0)


def extract(observed: np.ndarray, payload_len: int, key: bytes, fs: int,
            rep: int = 1) -> bytes:
    """Correlate each block against its keyed PN, sum repetitions, threshold."""
    nbits = payload_len * 8
    per = len(observed) // (nbits * rep)
    if per < 64:
        raise ValueError("signal too short for that payload length")
    bits = []
    for i in range(nbits):
        score = 0.0
        for r in range(rep):
            idx = i * rep + r
            pn = _bit_pn(per, key, idx, fs)
            score += float(np.dot(observed[idx * per : (idx + 1) * per], pn))
        bits.append(1 if score > 0 else 0)
    return _unbits(bits)


def ber(original: bytes, recovered: bytes | None) -> float:
    """Bit error rate against a known payload, for measurement."""
    if recovered is None or len(recovered) != len(original):
        return 1.0
    a, b = _bits(original), _bits(recovered)
    return sum(x != y for x, y in zip(a, b)) / len(a)
