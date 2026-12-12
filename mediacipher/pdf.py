"""PDF carrier: object-stream / metadata field, using only the standard library.

A PDF is a graph of indirect objects with a cross-reference table. Two places
in that graph are easy to write to and invisible when the file is rendered:

* an **incremental update** — a new revision appended after the last ``%%EOF``
  with a new xref section whose ``/Prev`` points at the old one. Conforming
  readers show the newest revision; earlier bytes stay in the file. This is the
  technique examiners recover by walking the ``/Prev`` chain, so it is honest
  steganography, not obscurity.
* a **document-information field** (``/Info`` dictionary). Every ``pdfinfo``,
  ``exiftool`` and PDF triage tool prints it. Use it to carry a watermark that
  must survive, not to hide one.

There is no third-party PDF dependency here on purpose: writing a correct
incremental update for a *known-good* PDF is a string operation if the file is
unencrypted and uses classic xref tables or xref streams.
"""

from __future__ import annotations

import re
import struct
import zlib

EOF = b"%%EOF"


class PdfError(RuntimeError):
    pass


def _last_startxref(data: bytes) -> tuple[int, int]:
    """Return (offset of last startxref keyword, xref offset it names)."""
    idx = data.rfind(b"startxref")
    if idx < 0:
        raise PdfError("not a PDF: no startxref")
    m = re.match(rb"startxref\s+(\d+)", data[idx:])
    if not m:
        raise PdfError("malformed startxref")
    return idx, int(m.group(1))


def _max_object_number(data: bytes) -> int:
    numbers = [int(m.group(1)) for m in re.finditer(rb"(?m)^\s*(\d+)\s+\d+\s+obj\b", data)]
    numbers += [int(m.group(1)) for m in re.finditer(rb"(\d+)\s+\d+\s+obj", data)]
    return max(numbers) if numbers else 0


def append_stream_payload(path_in: str, payload: bytes, path_out: str,
                          key: str = "MediaCipher") -> dict:
    """Append an incremental update carrying the payload in a compressed stream.

    The added object is never referenced by any page, so it does not render and
    is not reachable by navigation. It stays readable to any tool that walks the
    object graph — again, deliberately.
    """
    with open(path_in, "rb") as fh:
        data = fh.read()
    if not data.startswith(b"%PDF"):
        raise PdfError("not a PDF")
    if b"/Encrypt" in data:
        raise PdfError("encrypted PDFs: decrypt first (qpdf --decrypt)")

    _, xref_offset = _last_startxref(data)
    next_obj = _max_object_number(data) + 1
    next_xref = len(data) + (0 if data.endswith(b"\n") else 1)

    stream = zlib.compress(payload)
    body = (
        f"\n{next_obj} 0 obj\n<< /Type /Metadata /Subtype /XML /Length {len(stream)} "
        f"/Filter /FlateDecode /{key} true >>\nstream\n".encode()
        + stream
        + b"\nendstream\nendobj\n"
    )
    new_xref_pos = len(data) + (0 if data.endswith(b"\n") else 1) + len(body.lstrip(b"\n"))
    xref = (
        b"xref\n"
        + f"{next_obj} 1\n".encode()
        + f"{new_xref_pos:010d} 00000 n \n".encode()
        + f"trailer\n<< /Size {next_obj + 1} /Prev {xref_offset} >>\n".encode()
        + b"startxref\n"
        + str(new_xref_pos).encode()
        + b"\n%%EOF\n"
    )
    with open(path_out, "wb") as fh:
        fh.write(data.rstrip(b"\n") + b"\n" + body.lstrip(b"\n") + xref)
    return {"method": "pdf-incremental-update", "object": next_obj,
            "added_bytes": len(body) + len(xref), "payload_bytes": len(payload)}


def read_stream_payloads(data: bytes) -> list[bytes]:
    """Every FlateDecode stream in the raw bytes, inflation tolerant."""
    out = []
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        chunk = data[start:end].rstrip(b"\r\n")
        try:
            out.append(zlib.decompress(chunk))
        except zlib.error:
            continue
    return out


def extract_stream_payload(path: str, password: str) -> tuple[str, bytes]:
    from .crypto import Keys, decrypt, derive_master

    with open(path, "rb") as fh:
        data = fh.read()
    for plain in read_stream_payloads(data):
        if len(plain) < 34:
            continue
        salt = plain[10:26]
        keys = Keys(derive_master(password, salt))
        if plain[:8] != keys.magic():
            continue
        sealed_len = struct.unpack(">I", plain[26:30])[0]
        msg = decrypt(keys, plain[30:30 + sealed_len])
        name, _, payload = msg.partition(b"\x00")
        return name.decode("utf-8", "replace"), payload
    raise PdfError("no MediaCipher payload found in any stream")


def info_field_hide(cover: str, payload: bytes, password: str, out: str,
                    name: str = "payload.bin", field: str = "Subject") -> dict:
    """Store the frame (hex) in a document-information string field."""
    from .crypto import build_frame

    with open(cover, "rb") as fh:
        data = fh.read()
    frame, _, _ = build_frame(password, 8, name, payload)
    escaped = frame.hex().encode()
    inserted = data.replace(b"trailer", b"trailer", 1)  # keep bytes intact
    # Append an incremental update that defines a new Info dictionary.
    _, xref_offset = _last_startxref(data)
    next_obj = _max_object_number(data) + 1
    body = (f"\n{next_obj} 0 obj\n<< /{field} ({escaped.decode()}) >>\nendobj\n").encode()
    pos = len(data) + (0 if data.endswith(b"\n") else 1) + 1
    xref = (b"xref\n" + f"{next_obj} 1\n".encode() + f"{pos:010d} 00000 n \n".encode()
            + f"trailer\n<< /Size {next_obj + 1} /Prev {xref_offset} /Info {next_obj} 0 R >>\n".encode()
            + b"startxref\n" + str(pos).encode() + b"\n%%EOF\n")
    with open(out, "wb") as fh:
        fh.write(data.rstrip(b"\n") + b"\n" + body + xref)
    return {"method": "pdf-info-field", "field": field, "frame_bytes": len(frame)}


def info_field_extract(path: str, password: str, field: str = "Subject") -> tuple[str, bytes]:
    from .crypto import Keys, decrypt, derive_master

    with open(path, "rb") as fh:
        data = fh.read()
    for m in re.finditer(rb"/" + field.encode() + rb"\s*\(([0-9a-fA-F]+)\)", data):
        try:
            frame = bytes.fromhex(m.group(1).decode())
        except ValueError:
            continue
        if len(frame) < 34:
            continue
        keys = Keys(derive_master(password, frame[10:26]))
        if frame[:8] != keys.magic():
            continue
        sealed_len = struct.unpack(">I", frame[26:30])[0]
        msg = decrypt(keys, frame[30:30 + sealed_len])
        name, _, payload = msg.partition(b"\x00")
        return name.decode("utf-8", "replace"), payload
    raise PdfError(f"no MediaCipher frame in /{field}")
