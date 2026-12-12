"""PNG carrier: per-channel LSB with a keyed shuffle.

Capacity is ``width * height * channels`` slots at one bit per channel, minus
208 slots for the salt trailer. A 1920x1080 RGB PNG therefore holds about
777 kB of plaintext. That number is arithmetic, not a promise: at that fill
ratio the histogram is a smoking gun for chi-square analysis. See
``docs/RESEARCH.md`` §Images for what 0.1–0.4 bpp buys in undetectability.
"""

from __future__ import annotations

from .carrier import CarrierError, Capacity, SlotCarrier, embed, extract


class PngCarrier(SlotCarrier):
    """Flat pixel view. Uses numpy when available, list-of-bytearray otherwise."""

    bits = 1
    method_id = 1

    def __init__(self, img, flat=None):
        import numpy as np

        self.img = img
        self.channels = len(img.getbands())
        if flat is None:
            flat = np.frombuffer(img.tobytes(), dtype=np.uint8).copy()
        self.flat = flat
        self._np = np

    @property
    def n(self) -> int:
        return int(self.flat.size)

    def get(self, index: int) -> int:
        return int(self.flat[index])

    def set(self, index: int, value: int) -> None:
        self.flat[index] = value & 0xFF

    def get_many(self, indices):
        return self.flat[indices]

    @classmethod
    def load(cls, path: str):
        from PIL import Image

        img = Image.open(path)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA" if "A" in img.mode else "RGB")
        return cls(img)

    def to_image(self):
        from PIL import Image

        return Image.frombytes(self.img.mode, self.img.size, self.flat.tobytes())

    def save(self, path: str) -> None:
        self.to_image().save(path, "PNG", optimize=False)


def png_capacity(path: str) -> Capacity:
    carrier = PngCarrier.load(path)
    return Capacity(slots=carrier.n)


def png_hide(cover: str, payload: bytes, password: str, out: str,
             name: str = "payload.bin", repeat: int = 1) -> dict:
    if repeat < 1:
        raise ValueError("repeat must be >= 1")
    carrier = PngCarrier.load(cover)
    stats = embed(carrier, payload, password, name, PngCarrier.method_id, repeat)
    carrier.save(out)
    stats["method"] = "png-lsb"
    return stats


def png_extract(stego: str, password: str, repeat: int = 1) -> tuple[str, bytes]:
    return extract(PngCarrier.load(stego), password, repeat)


def png_psnr(cover: str, stego: str) -> float:
    """Peak signal-to-noise ratio in dB — the number the literature reports."""
    import math

    import numpy as np

    a = PngCarrier.load(cover)
    b = PngCarrier.load(stego)
    if a.flat.shape != b.flat.shape:
        raise CarrierError("covers differ in shape")
    diff = a.flat.astype(np.int32) - b.flat.astype(np.int32)
    mse = float(np.mean(diff.astype(np.float64) ** 2))
    return 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse)


def chi_square_pvalue(path: str) -> float:
    """Westfeld chi-square attack score on the LSB plane.

    Pairs of values that differ only in the LSB are counted; if the LSB plane
    has been overwritten with random data the pair counts become equal and the
    chi-square statistic collapses, giving p -> 1. A near-zero p-value means the
    LSB plane still looks natural. Reported as a measured number, not a verdict.
    """
    import math

    import numpy as np

    values = np.frombuffer(bytes(PngCarrier.load(path).flat), dtype=np.uint8)
    pairs = values >> 1
    even = np.bincount(pairs[values % 2 == 0], minlength=128)
    odd = np.bincount(pairs[values % 2 == 1], minlength=128)
    expected = (even + odd) / 2.0
    keep = expected > 4
    if not keep.any():
        return 1.0
    chi = float(np.sum((even[keep] - expected[keep]) ** 2 / expected[keep]))
    dof = int(keep.sum())
    z = ((chi / dof) ** (1 / 3) - (1 - 2 / (9 * dof))) / (2 / (9 * dof)) ** 0.5
    return max(0.0, min(1.0, 0.5 * math.erfc(z / 2 ** 0.5)))
