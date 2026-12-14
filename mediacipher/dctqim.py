"""DCT/QIM carrier: the class that survives JPEG re-encoding.

Why this exists
---------------
Every other image path here is byte-exact — it dies the instant the file is
re-compressed. The register claimed for several passes that "DCT/QIM survives
re-encoding" on the strength of two single-author repos. This module makes it
measurable here, and in doing so found the thing those write-ups leave out.

The mechanism
-------------
A JPEG coefficient is an integer, and quantisation forces it toward a lattice.
Quantisation Index Modulation picks a parity: force the value to be an even
multiple of a step for a 0 bit, odd for a 1. Re-compressing at a similar quality
re-quantises to a similar lattice, and parity survives where the *absolute value*
does not. That is why QIM outlives LSB — it encodes a relation that survives
re-quantisation, instead of a bit that does not.

The trap (measured, not guessed)
--------------------------------
The obvious implementation modulates the **quantised** coefficient against a
fixed step. That fails, and fails confusingly: it works at one re-encode quality
and collapses to chance at others — including *higher* quality. The cause is not
noise, it is arithmetic. The payload is written against the cover's table and read
against the re-encode's table, and where the two differ (Q95 table has 1s, Q85 has
5s) the parity means something different.

Embedding in the **dequantised** domain fixes it, because the payload is then a
property of the signal rather than of the file's own table. Measured effect: from
"works only at Q90" to "exact at Q95/90/85/75/60, at 53-60 dB PSNR".

What it still does not do
-------------------------
It does not survive **resizing**. A rescale moves the 8x8 grid, so block *n*
stops referring to the same content — not degraded, desynchronised. Measured at
every amplitude tried (49.8-59.8 dB): 53-55 % bit accuracy, i.e. chance, and
raising the strength does not move it. Cropping, by contrast, keeps the grid
aligned and survives at 100 %. Same finding as the video case: geometry is a
synchronisation problem, and amplitude is not the lever.

Requires ``jpeglib`` (``pip install jpeglib``), which wraps libjpeg to expose DCT
coefficients. Without it this module imports fine and raises on use.
"""

from __future__ import annotations

import numpy as np

MAGIC = b"QIM2"
# Mid-frequency luminance slots: high enough to be invisible, low enough to keep
# through a re-encode. (u, v) in the 8x8 block, 0-indexed.
SLOTS = [(2, 1), (2, 2), (1, 2), (3, 1), (1, 3), (2, 3), (3, 2), (3, 3)]
DEFAULT_DELTA = 60.0      # dequantised-domain step; measured default
MAX_PAYLOAD = 1024


def _require_jpeglib():
    try:
        import jpeglib
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError("DCT/QIM needs jpeglib: pip install jpeglib") from exc
    return jpeglib


def frame(payload: bytes) -> bytes:
    return MAGIC + len(payload).to_bytes(2, "big") + payload


def _bits(data: bytes) -> list[int]:
    return [(b >> (7 - i)) & 1 for b in data for i in range(8)]


def _unbits(bits: list[int]) -> bytes:
    out = bytearray()
    for i in range(0, len(bits) - 7, 8):
        v = 0
        for b in bits[i : i + 8]:
            v = (v << 1) | b
        out.append(v)
    return bytes(out)


def _grid(coef: np.ndarray) -> tuple[int, int]:
    """jpeglib exposes DCT coefficients as (rows, cols, 8, 8), not a floorplan."""
    if coef.ndim != 4:
        raise ValueError(f"unexpected DCT array shape {coef.shape}")
    return coef.shape[0], coef.shape[1]


def _luma_step(qt: np.ndarray) -> np.ndarray:
    """The luminance quantisation table as an 8x8 float array.

    jpeglib returns a stack of two tables (luma, chroma); accept either a stack or
    a single table so a caller-supplied array works too.
    """
    q = np.asarray(qt, dtype=float)
    return q[0] if q.ndim == 3 else q


def capacity_bytes(path: str) -> int:
    """Payload bytes that fit, after the 6-byte frame header."""
    jpeglib = _require_jpeglib()
    img = jpeglib.read_dct(path)
    rows, cols = _grid(img.Y)
    return max(0, rows * cols * len(SLOTS) // 8 - 6)


def embed(cover: str, payload: bytes, out: str,
          delta: float = DEFAULT_DELTA, rep: int = 1) -> dict:
    """Write ``out`` with ``payload`` QIM-embedded in dequantised Y coefficients.

    ``rep`` repeats each bit in independent slots; the extractor sums the soft
    decisions. Measured to buy little against a re-encode (which is an erasure of
    whole coefficients, not sparse noise) but it is the standard move and it is
    cheap, so it is available rather than hidden.
    """
    jpeglib = _require_jpeglib()
    framed = frame(payload)
    bits = _bits(framed)
    stream = [b for b in bits for _ in range(rep)]

    img = jpeglib.read_dct(cover)
    Y = img.Y.copy()
    step = _luma_step(img.qt)
    rows, cols = _grid(Y)
    if len(stream) > rows * cols * len(SLOTS):
        raise ValueError(
            f"payload too large: {len(stream)} bits > {rows * cols * len(SLOTS)} slots"
        )

    it = iter(stream)
    written = 0
    for by in range(rows):
        if written >= len(stream):
            break
        for bx in range(cols):
            if written >= len(stream):
                break
            for (u, v) in SLOTS:
                if written >= len(stream):
                    break
                s = step[u, v]
                deq = float(Y[by, bx, u, v]) * s        # table-independent value
                q = round(deq / delta)
                if q % 2 != next(it):
                    up, down = q + 1, q - 1
                    q = up if abs(up * delta - deq) <= abs(down * delta - deq) else down
                Y[by, bx, u, v] = int(round(q * delta / s))
                written += 1

    img.Y = Y
    img.write_dct(out)
    return {
        "payload_bytes": len(payload),
        "bits_written": written,
        "repetitions": rep,
        "blocks": rows * cols,
        "slots": rows * cols * len(SLOTS),
        "delta": delta,
    }


def extract(path: str, payload_len: int | None = None,
            delta: float = DEFAULT_DELTA, rep: int = 1) -> bytes | None:
    """Read the payload back, in the same dequantised domain it was written in."""
    jpeglib = _require_jpeglib()
    img = jpeglib.read_dct(path)
    Y = img.Y
    step = _luma_step(img.qt)
    rows, cols = _grid(Y)

    soft: list[int] = []
    for by in range(rows):
        for bx in range(cols):
            for (u, v) in SLOTS:
                deq = float(Y[by, bx, u, v]) * step[u, v]
                soft.append(1 if round(deq / delta) % 2 else -1)

    if payload_len is None:
        # read enough for the header, then re-read for the declared length
        head = _unbits([1 if s > 0 else 0 for s in soft[:8 * 6]])
        if head[:4] != MAGIC:
            return None
        payload_len = int.from_bytes(head[4:6], "big")
        if payload_len > MAX_PAYLOAD:
            return None

    # the stream starts with the 6-byte frame header, so read past it
    total_bits = (payload_len + 6) * 8
    need = total_bits * rep
    if len(soft) < need:
        return None
    bits = []
    for i in range(total_bits):
        bits.append(1 if sum(soft[i * rep : (i + 1) * rep]) > 0 else 0)
    framed = _unbits(bits)
    if framed[:4] != MAGIC:
        return None
    body = framed[6 : 6 + payload_len]
    return body if len(body) == payload_len else None


def stream_bit_accuracy(path: str, payload: bytes,
                        delta: float = DEFAULT_DELTA) -> float:
    """Bit accuracy over the raw embedded frame, independent of the header check.

    ``extract`` is all-or-nothing: a single flipped bit in the 4-byte magic makes it
    return ``None``, which reads as total loss. That is the right behaviour for a
    caller and the wrong number for a register — it conceals a repairable 2-bit
    error as a 100 % failure. This reports the gradient.
    """
    jpeglib = _require_jpeglib()
    img = jpeglib.read_dct(path)
    Y = img.Y
    step = _luma_step(img.qt)
    rows, cols = _grid(Y)

    want = _bits(frame(payload))
    got: list[int] = []
    for by in range(rows):
        for bx in range(cols):
            for (u, v) in SLOTS:
                if len(got) >= len(want):
                    break
                deq = float(Y[by, bx, u, v]) * step[u, v]
                got.append(int(round(deq / delta)) % 2)
            if len(got) >= len(want):
                break
        if len(got) >= len(want):
            break
    if len(got) < len(want):
        return 0.0
    return sum(x == y for x, y in zip(got, want)) / len(want)


def bit_accuracy(original: bytes, recovered: bytes | None) -> float:
    """Fraction of correctly recovered bits; 0.0 when nothing came back."""
    if recovered is None or len(recovered) != len(original):
        return 0.0
    a, b = _bits(original), _bits(recovered)
    return sum(x == y for x, y in zip(a, b)) / len(a)


def psnr(path_a: str, path_b: str) -> float:
    """PSNR between two image files, for reporting distortion honestly."""
    from PIL import Image

    a = np.asarray(Image.open(path_a).convert("RGB"), dtype=float)
    b = np.asarray(Image.open(path_b).convert("RGB"), dtype=float)
    mse = float(np.mean((a - b) ** 2))
    return float("inf") if mse == 0 else 10 * float(np.log10(255.0**2 / mse))
