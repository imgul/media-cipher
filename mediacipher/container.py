"""File-level carriers: places in a *container* that playback software skips.

These do not touch pixels or samples at all, which makes them exact and
format-agnostic, and which is also why they are the first thing a forensic
examiner checks. The research doc says this plainly; the code does not pretend
otherwise.

* :class:`TailCarrier` — bytes appended after the logical end of any file
  (after the last MP4 atom, after ``%%EOF`` in a PDF, after IEND in a PNG).
* ``png_comment_hide`` — PNG ``tEXt`` chunk with a private keyword. Survives
  copying, is dropped by almost every image re-saver, and shows up in
  ``exiftool`` output — an *interoperability* tool, not a covert one.
"""

from __future__ import annotations

import struct

from .carrier import SizedCarrier, SlotCarrier, embed, extract

TRAILER_MAGIC = b"mcip\x01"  # keyless locator: tells the extractor where the trailer starts


class TailCarrier(SlotCarrier, SizedCarrier):
    """The payload is stored as bytes appended after the end of the file.

    Layout: ``base | TRAILER_MAGIC | u32 frame_len | frame``. The frame itself is
    keyed and encrypted; the locator is not, because a trailer whose start
    cannot be found is not a usable channel. Anyone who runs ``binwalk`` sees
    the trailer immediately — that is the honest trade for a channel that
    survives copying.

    The buffer is sized from :func:`crypto.frame_size` before any bit is
    written, so the file grows by exactly ``frame + 16 salt bytes + 9 locator
    bytes`` — not by a rounded-up block. A test asserts that arithmetic.
    """

    bits = 1  # one bit per slot: slot i is bit i of the appended blob
    method_id = 6

    def __init__(self, base: bytes = b"", blob: bytearray | None = None,
                 total_bytes: int | None = None):
        self.base = base
        if blob is not None:
            self.blob = bytearray(blob)
        else:
            self.blob = bytearray(total_bytes or 0)

    def set_size(self, slots: int) -> None:
        self.blob = bytearray(-(-slots // 8))

    @property
    def n(self) -> int:
        return len(self.blob) * 8

    def get(self, index: int) -> int:
        return (self.blob[index >> 3] >> (7 - (index & 7))) & 1

    def set(self, index: int, value: int) -> None:
        mask = 1 << (7 - (index & 7))
        if value & 1:
            self.blob[index >> 3] |= mask
        else:
            self.blob[index >> 3] &= ~mask & 0xFF

    def dumps(self) -> bytes:
        return self.base + TRAILER_MAGIC + struct.pack(">I", len(self.blob)) + bytes(self.blob)

    def save(self, path: str) -> None:
        with open(path, "wb") as fh:
            fh.write(self.dumps())


def tail_hide(cover: str, payload: bytes, password: str, out: str,
              name: str = "payload.bin") -> dict:
    with open(cover, "rb") as fh:
        base = fh.read()
    carrier = TailCarrier(base)
    stats = embed(carrier, payload, password, name, TailCarrier.method_id, repeat=1)
    carrier.save(out)
    stats["method"] = "appended-trailer"
    stats["added_bytes"] = len(carrier.blob) + len(TRAILER_MAGIC) + 4
    return stats


def tail_extract(stego: str, password: str, cover_len: int | None = None) -> tuple[str, bytes]:
    """Read the trailer locator, then extract. O(1) once the locator is found."""
    with open(stego, "rb") as fh:
        data = fh.read()
    start = 0 if cover_len is None else max(0, cover_len)
    idx = data.rfind(TRAILER_MAGIC, start)
    if idx < 0:
        # The trailer may also be a 'free' atom payload; search its body.
        idx = data.rfind(TRAILER_MAGIC)
    if idx < 0:
        raise ValueError("no appended MediaCipher trailer found")
    frame_len = struct.unpack(">I", data[idx + len(TRAILER_MAGIC): idx + len(TRAILER_MAGIC) + 4])[0]
    body = data[idx + len(TRAILER_MAGIC) + 4: idx + len(TRAILER_MAGIC) + 4 + frame_len]
    carrier = TailCarrier(b"", bytearray(body))
    return extract(carrier, password)


def png_comment_hide(cover: str, payload: bytes, password: str, out: str,
                     name: str = "payload.bin", keyword: str = "Comment") -> dict:
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo

    from .crypto import build_frame

    frame, _, _ = build_frame(password, 7, name, payload)
    img = Image.open(cover)
    info = PngInfo()
    info.add_text(keyword, frame.hex(), zip=False)
    img.save(out, "PNG", pnginfo=info)
    return {"method": "png-text-chunk", "frame_bytes": len(frame), "keyword": keyword}


def png_comment_extract(stego: str, password: str, keyword: str = "Comment") -> tuple[str, bytes]:
    from PIL import Image

    from .crypto import HEADER_OVERHEAD, Keys, decrypt, derive_master

    text = Image.open(stego).text.get(keyword)
    if not text:
        raise ValueError(f"no {keyword!r} text chunk in {stego}")
    frame = bytes.fromhex(text)
    keys = Keys(derive_master(password, frame[10:26]))
    if frame[:8] != keys.magic():
        raise ValueError("no MediaCipher frame found with this password")
    sealed_len = struct.unpack(">I", frame[26:30])[0]
    plain = decrypt(keys, frame[HEADER_OVERHEAD:HEADER_OVERHEAD + sealed_len])
    name, _, data = plain.partition(b"\x00")
    return name.decode("utf-8", "replace"), data
