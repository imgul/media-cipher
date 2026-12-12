"""GIF carrier: palette-index LSB over a codec that keeps indices exact.

GIF pixels are indices into a <=256-entry colour table, so flipping an index's
LSB does not nudge a colour by 1/255 — it jumps to whichever colour sits in the
neighbouring slot. Two consequences, both handled here and measured in
``tests/``:

* **Palette order decides visibility.** ``reorder_palette()`` sorts entries by
  luminance and remaps indices, so neighbouring slots are perceptually close
  (the EzStego trick). Without it, ordinary GIFs show colour banding.
* **Transparency is a trap.** If a frame marks index *k* transparent, flipping
  the LSB of *k* makes those pixels opaque. ``transparent_slots()`` excludes
  them from the free list before the keyed shuffle.

Pillow is deliberately not used for writing: its GIF encoder re-quantises and
rewrites indices (measured: first ten indices changed on save), which destroys
an index-domain payload. :mod:`mediacipher.gifcodec` round-trips exactly.
"""

from __future__ import annotations

from .carrier import CarrierError, Capacity, SlotCarrier, embed, extract
from .gifcodec import Frame, Gif, parse, write


class GifCarrier(SlotCarrier):
    bits = 1
    method_id = 3

    def __init__(self, gif: Gif, usable: list[int] | None = None):
        self.gif = gif
        self._flat = bytearray()
        for frame in gif.frames:
            if len(frame.indices) != frame.width * frame.height:
                raise CarrierError("frame index count does not match its dimensions")
            self._flat += frame.indices
        self.usable = usable if usable is not None else list(range(len(self._flat)))

    # -- flat index domain over every frame --------------------------------
    @property
    def n(self) -> int:
        return len(self._flat)

    def get(self, index: int) -> int:
        return self._flat[self.usable[index]]

    def set(self, index: int, value: int) -> None:
        self._flat[self.usable[index]] = value & 0xFF

    def sync_to_frames(self) -> None:
        pos = 0
        for frame in self.gif.frames:
            count = frame.width * frame.height
            frame.indices = bytearray(self._flat[pos:pos + count])
            pos += count

    @classmethod
    def load(cls, path: str):
        with open(path, "rb") as fh:
            return cls(parse(fh.read()))

    def save(self, path: str) -> None:
        self.sync_to_frames()
        with open(path, "wb") as fh:
            fh.write(write(self.gif))


def transparent_slots(carrier: GifCarrier) -> GifCarrier:
    """Return a view whose free list excludes pixels using a transparent index."""
    usable, base = [], 0
    for frame in carrier.gif.frames:
        count = frame.width * frame.height
        if frame.transparency is None:
            usable.extend(range(base, base + count))
        else:
            usable.extend(base + i for i in range(count)
                          if carrier._flat[base + i] != frame.transparency)
        base += count
    return _view(carrier, usable)


def _view(carrier: GifCarrier, usable: list[int]) -> GifCarrier:
    clone = GifCarrier.__new__(GifCarrier)
    clone.gif = carrier.gif
    clone._flat = carrier._flat
    clone.usable = usable
    return clone


def _luma(colour) -> float:
    return 0.299 * colour[0] + 0.587 * colour[1] + 0.114 * colour[2]


def reorder_palette(gif: Gif, per_frame: bool = False) -> None:
    """Sort palette entries by luminance and remap indices to match.

    The visual result is identical (each pixel keeps its colour); what changes is
    that adjacent palette slots now hold similar colours, so an index LSB flip
    costs a small colour step instead of an arbitrary jump.
    """
    targets = [(f, f.palette) for f in gif.frames if f.palette] if per_frame else \
        ([(f, gif.global_palette or f.palette) for f in gif.frames] if gif.frames else [])
    if not per_frame and gif.global_palette:
        order = sorted(range(len(gif.global_palette)), key=lambda i: _luma(gif.global_palette[i]))
        remap = {old: new for new, old in enumerate(order)}
        gif.global_palette = [gif.global_palette[i] for i in order]
        for frame in gif.frames:
            frame.indices = bytearray(remap.get(v, v) for v in frame.indices)
            if frame.transparency is not None:
                frame.transparency = remap.get(frame.transparency, frame.transparency)
        return
    for frame, palette in targets:
        order = sorted(range(len(palette)), key=lambda i: _luma(palette[i]))
        remap = {old: new for new, old in enumerate(order)}
        frame.palette = [palette[i] for i in order]
        frame.indices = bytearray(remap.get(v, v) for v in frame.indices)
        if frame.transparency is not None:
            frame.transparency = remap.get(frame.transparency, frame.transparency)


def gif_capacity(path: str, protect_alpha: bool = True) -> Capacity:
    carrier = GifCarrier.load(path)
    if protect_alpha:
        carrier = transparent_slots(carrier)
    return Capacity(slots=carrier.n)


def gif_hide(cover: str, payload: bytes, password: str, out: str,
             name: str = "payload.bin", repeat: int = 1,
             reorder: bool = True, protect_alpha: bool = True) -> dict:
    carrier = GifCarrier.load(cover)
    if reorder:
        reorder_palette(carrier.gif)
        carrier = GifCarrier(carrier.gif)
    if protect_alpha:
        carrier = transparent_slots(carrier)
    stats = embed(carrier, payload, password, name, GifCarrier.method_id, repeat)
    carrier.save(out)
    stats["method"] = "gif-index-lsb"
    stats["reordered_palette"] = reorder
    return stats


def gif_extract(stego: str, password: str, repeat: int = 1,
                protect_alpha: bool = True) -> tuple[str, bytes]:
    carrier = GifCarrier.load(stego)
    if protect_alpha:
        carrier = transparent_slots(carrier)
    return extract(carrier, password, repeat)
