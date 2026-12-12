"""Bit packing, keyed position selection and light error correction.

Nothing here is cryptography. It is the plumbing that turns a byte string into
a list of carrier positions, and turns damaged bits back into bytes.
"""

from __future__ import annotations

import struct

from .crypto import Keys


def bytes_to_bits(data: bytes) -> list[int]:
    return [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]


def bits_to_bytes(bits) -> bytes:
    bits = list(bits)
    if len(bits) % 8:
        raise ValueError("bit count is not a multiple of 8")
    out = bytearray(len(bits) // 8)
    for i, bit in enumerate(bits):
        if bit:
            out[i >> 3] |= 1 << (7 - (i & 7))
    return bytes(out)


def positions(keys: Keys, nonce: bytes, count: int, available: int) -> list[int]:
    """A keyed, collision-free order over ``available`` carrier slots.

    Uses a Fisher-Yates shuffle driven by the keyed keystream. Without the
    password the write positions are uniformly random, which is what defeats
    sequential-embedding detectors (chi-square, RS) that assume raster order.

    The shuffle is O(available) in memory, so for a large PNG it is done with
    numpy when numpy is present and with a list otherwise.
    """
    if count > available:
        raise ValueError(f"payload needs {count} slots, carrier has {available}")
    stream = keys.prng_stream(nonce, 4 * available)
    try:
        import numpy as np
    except ImportError:
        np = None

    if np is not None:
        state = np.frombuffer(stream, dtype=">u4").astype(np.uint64)
        # Vectorised Fisher-Yates is sequential, so do the classic loop but on
        # a uint32 index array: one Python loop, no per-element boxing.
        idx = np.arange(available, dtype=np.uint32)
        for i in range(available - 1, 0, -1):
            j = int(state[i] % (i + 1))
            idx[i], idx[j] = idx[j], idx[i]
        return idx[:count].tolist()

    idx = list(range(available))
    state = struct.unpack(f">{available}I", stream)
    for i in range(available - 1, 0, -1):
        j = state[i] % (i + 1)
        idx[i], idx[j] = idx[j], idx[i]
    return idx[:count]


def repeat_encode(bits: list[int], factor: int) -> list[int]:
    """Repetition code: every bit written ``factor`` times."""
    if factor <= 1:
        return list(bits)
    return [bit for bit in bits for _ in range(factor)]


def repeat_decode(bits: list[int], factor: int) -> list[int]:
    """Majority vote over ``factor`` copies. Short chunks pad by repetition."""
    if factor <= 1:
        return list(bits)
    out = []
    for i in range(0, len(bits) - factor + 1, factor):
        chunk = bits[i:i + factor]
        out.append(1 if sum(chunk) * 2 >= len(chunk) else 0)
    return out


def interleave(bits: list[int], span: int) -> list[int]:
    """Spread adjacent bits ``span`` apart so a burst error hits one bit per word."""
    if span <= 1 or not bits:
        return list(bits)
    words = [bits[i::span] for i in range(span)]
    out = []
    for i in range(len(words[0])):
        out.extend(w[i] for w in words if i < len(w))
    return out


def deinterleave(bits: list[int], span: int) -> list[int]:
    """Inverse of :func:`interleave` for a known output length."""
    if span <= 1 or not bits:
        return list(bits)
    total = len(bits)
    per = total // span
    extra = total % span
    lens = [per + (1 if i < extra else 0) for i in range(span)]
    out = [0] * total
    cursor = 0
    for i in range(per + 1):
        for w in range(span):
            if i < lens[w]:
                out[w + i * span] = bits[cursor]
                cursor += 1
    return out


def bit_error_rate(a: bytes, b: bytes) -> float:
    """Fraction of differing bits, used by the robustness experiments."""
    if not a and not b:
        return 0.0
    n = min(len(a), len(b)) * 8
    if n == 0:
        return 1.0
    diff = bin(int.from_bytes(a[: n // 8], "big") ^ int.from_bytes(b[: n // 8], "big")).count("1")
    return (diff + abs(len(a) - len(b)) * 8) / max(len(a), len(b)) / 8
