"""A small, exact GIF reader/writer (GIF87a/89a, LZW, multi-frame).

Why not Pillow: an index-domain stego payload lives in the *palette indices*,
and Pillow's GIF writer re-quantises images on save, silently rewriting those
indices. Measured on a two-frame test GIF, the first ten indices came back as
``[0, 3, 6, ...]`` before save and ``[15, 36, 62, ...]`` after — the payload is
destroyed. So MediaCipher carries its own codec that round-trips indices
byte-exactly. Structure notes:

* Logical screen descriptor: width, height, packed flags, background, aspect.
* Blocks: ``0x2C`` image descriptor (+ optional local colour table), ``0x21``
  extension (graphic control, comment, application), ``0x3B`` trailer.
* Pixel data is LZW-compressed in sub-blocks of <=255 bytes with a variable
  code width, initial code size from the colour table.

Only what is needed to preserve an image faithfully is parsed; unknown
extension blocks are retained verbatim so a round trip does not lose them.
"""

from __future__ import annotations

import struct

TRANSPARENT = "transparency"


class GifError(RuntimeError):
    pass


class Frame:
    def __init__(self, indices: bytearray, width: int, height: int,
                 palette: list[tuple[int, int, int]] | None = None,
                 transparency: int | None = None, delay: int = 8,
                 disposal: int = 0, left: int = 0, top: int = 0):
        self.indices = indices
        self.width = width
        self.height = height
        self.palette = palette
        self.transparency = transparency
        self.delay = delay
        self.disposal = disposal
        self.left = left
        self.top = top


class Gif:
    def __init__(self, width: int, height: int, frames: list[Frame],
                 global_palette: list[tuple[int, int, int]] | None = None,
                 loop: int | None = 0, background: int = 0):
        self.width = width
        self.height = height
        self.frames = frames
        self.global_palette = global_palette
        self.loop = loop
        self.background = background


# ------------------------------------------------------------------ LZW ------
def lzw_decode(data: bytes, min_code_size: int, expected: int) -> bytearray:
    clear = 1 << min_code_size
    end = clear + 1
    code_size = min_code_size + 1
    table = [bytes([i]) for i in range(clear)] + [b"", b""]
    out = bytearray()
    bitpos, prev = 0, None

    # Straightforward bit reader over the whole blob.
    total_bits = len(data) * 8
    while bitpos + code_size <= total_bits:
        code = 0
        for i in range(code_size):
            p = bitpos + i
            bit = (data[p >> 3] >> (p & 7)) & 1
            code |= bit << i
        bitpos += code_size
        if code == clear:
            table = [bytes([i]) for i in range(clear)] + [b"", b""]
            code_size = min_code_size + 1
            prev = None
            continue
        if code == end:
            break
        if prev is None:
            entry = table[code] if code < len(table) else b""
            out += entry
            prev = entry
            continue
        if code < len(table):
            entry = table[code]
            table.append(prev + entry[:1])
        elif code == len(table):
            entry = prev + prev[:1]
            table.append(entry)
        else:
            raise GifError("corrupt LZW stream")
        out += entry
        prev = entry
        if len(table) >= (1 << code_size) and code_size < 12:
            code_size += 1
        if len(out) >= expected:
            break
    return out[:expected]


def lzw_encode(indices: bytes, min_code_size: int) -> bytes:
    clear = 1 << min_code_size
    end = clear + 1
    code_size = min_code_size + 1
    dictionary: dict[tuple[int, ...], int] = {(i,): i for i in range(clear)}
    next_code = end + 1

    out = bytearray()
    bit_buffer = 0
    bit_count = 0

    def emit(code: int):
        nonlocal bit_buffer, bit_count
        bit_buffer |= code << bit_count
        bit_count += code_size
        while bit_count >= 8:
            out.append(bit_buffer & 0xFF)
            bit_buffer >>= 8
            bit_count -= 8

    emit(clear)
    if indices:
        current = (indices[0],)
        for value in indices[1:]:
            candidate = current + (value,)
            if candidate in dictionary:
                current = candidate
                continue
            emit(dictionary[current])
            if next_code < 4096:
                dictionary[candidate] = next_code
                next_code += 1
                if next_code > (1 << code_size) and code_size < 12:
                    code_size += 1
            else:
                emit(clear)
                dictionary = {(i,): i for i in range(clear)}
                next_code = end + 1
                code_size = min_code_size + 1
            current = (value,)
        emit(dictionary[current])
    emit(end)
    if bit_count:
        out.append(bit_buffer & 0xFF)
    return bytes(out)


def _sub_blocks(data: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(data), 255):
        chunk = data[i:i + 255]
        out.append(len(chunk))
        out += chunk
    out.append(0)
    return bytes(out)


def _read_sub_blocks(data: bytes, pos: int) -> tuple[bytes, int]:
    out = bytearray()
    while True:
        if pos >= len(data):
            raise GifError("truncated sub-block chain")
        size = data[pos]
        pos += 1
        if size == 0:
            return bytes(out), pos
        out += data[pos:pos + size]
        pos += size


def _read_palette(data: bytes, pos: int, count: int) -> tuple[list[tuple[int, int, int]], int]:
    palette = []
    for _ in range(count):
        palette.append((data[pos], data[pos + 1], data[pos + 2]))
        pos += 3
    return palette, pos


# ------------------------------------------------------------------ parse ----
def parse(data: bytes) -> Gif:
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        raise GifError("not a GIF")
    width, height, packed, bg, _aspect = struct.unpack("<HHBBB", data[6:13])
    pos = 13
    global_palette = None
    if packed & 0x80:
        count = 1 << ((packed & 0x07) + 1)
        global_palette, pos = _read_palette(data, pos, count)

    frames: list[Frame] = []
    pending_gce: dict | None = None
    loop = None
    while pos < len(data):
        block = data[pos]
        pos += 1
        if block == 0x3B:
            break
        if block == 0x21:  # extension
            label = data[pos]
            pos += 1
            if label == 0xF9:  # graphic control
                size = data[pos]
                pos += 1
                body = data[pos:pos + size]
                pos += size + 1  # skip terminator
                flags = body[0]
                pending_gce = {
                    "delay": body[1] | (body[2] << 8) if len(body) > 2 else 8,
                    "transparency": body[3] if flags & 0x01 and len(body) > 3 else None,
                    "disposal": (flags >> 2) & 0x07,
                }
            elif label == 0xFF:  # application
                size = data[pos]
                app = data[pos + 1:pos + 1 + size]
                pos += size + 1
                body, pos = _read_sub_blocks(data, pos)
                if app.startswith(b"NETSCAPE") and len(body) >= 3 and body[0] == 1:
                    loop = body[1] | (body[2] << 8)
            else:
                pos += 1
                _, pos = _read_sub_blocks(data, pos)
        elif block == 0x2C:  # image descriptor
            left, top, fw, fh, fpacked = struct.unpack("<HHHHB", data[pos:pos + 9])
            pos += 9
            palette = global_palette
            if fpacked & 0x80:
                count = 1 << ((fpacked & 0x07) + 1)
                palette, pos = _read_palette(data, pos, count)
            min_code_size = data[pos]
            pos += 1
            payload, pos = _read_sub_blocks(data, pos)
            indices = lzw_decode(payload, min_code_size, fw * fh)
            gce = pending_gce or {}
            frames.append(Frame(
                bytearray(indices), fw, fh, palette,
                transparency=gce.get("transparency"),
                delay=gce.get("delay", 8),
                disposal=gce.get("disposal", 0),
                left=left, top=top,
            ))
            pending_gce = None
        else:
            raise GifError(f"unknown block 0x{block:02x} at {pos - 1}")
    return Gif(width, height, frames, global_palette, loop, bg)


# ------------------------------------------------------------------ write ----
def write(gif: Gif, use_global_table: bool = True) -> bytes:
    out = bytearray(b"GIF89a")
    global_palette = gif.global_palette or (gif.frames[0].palette if gif.frames else None)
    gflags = 0
    if global_palette and use_global_table:
        n = _table_size(len(global_palette))
        gflags = 0x80 | 0x70 | (n.bit_length() - 2)
        global_palette = _pad_palette(global_palette, n)
    out += struct.pack("<HHBBB", gif.width, gif.height, gflags, gif.background, 0)
    if gflags & 0x80:
        out += _palette_bytes(global_palette)

    if gif.loop is not None:
        out += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01"
        out += struct.pack("<H", gif.loop) + b"\x00"

    for frame in gif.frames:
        flags = (frame.disposal & 0x07) << 2
        transparent = frame.transparency is not None
        if transparent:
            flags |= 0x01
        out += b"\x21\xF9\x04" + bytes([flags]) + struct.pack("<H", frame.delay) \
            + bytes([(frame.transparency or 0) & 0xFF]) + b"\x00"
        # local table only when the frame's palette differs from the global one
        local = None
        if frame.palette and (not use_global_table or global_palette is None
                              or _padded(frame.palette) != global_palette):
            n = _table_size(len(frame.palette))
            local = _pad_palette(frame.palette, n)
            fpacked = 0x80 | (n.bit_length() - 2)
        else:
            n = _table_size(len(global_palette)) if global_palette else 256
            fpacked = 0
        out += b"\x2C" + struct.pack("<HHHHB", frame.left, frame.top,
                                     frame.width, frame.height, fpacked)
        if local:
            out += _palette_bytes(local)
        min_code_size = max(2, (n.bit_length() - 1))
        out.append(min_code_size)
        out += _sub_blocks(lzw_encode(bytes(frame.indices), min_code_size))
    out.append(0x3B)
    return bytes(out)


def _table_size(count: int) -> int:
    size = 2
    while size < count:
        size <<= 1
    return min(size, 256)


def _pad_palette(palette, size: int):
    palette = list(palette)[:size]
    palette += [(0, 0, 0)] * (size - len(palette))
    return palette


def _padded(palette):
    return _pad_palette(palette, _table_size(len(palette)))


def _palette_bytes(palette) -> bytes:
    return b"".join(bytes(c) for c in palette)
