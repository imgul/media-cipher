"""Container-level hiding for video and any opaque file, plus honest probing.

Video (MP4/MOV/WebM/MKV) is a container around compressed streams. There are
four places a payload can go, in increasing order of effort and stealth:

1. **Appended trailer** — bytes after the last atom. Exact, trivially detected
   (``binwalk``, ``ffprobe -v trace``, a size comparison), survives copying.
2. **Free/skip atom** — same idea, inside a declared filler box. Exact, slightly
   tidier, still a structural anomaly any atom walker shows.
3. **Metadata atoms** (``udta`` / ``©cmt``) — visible to every tag reader.
4. **Coefficient / motion-vector domain** — modify quantized DCT residuals or
   MVs during encoding with distortion-drift compensation. This is the only
   class that survives re-encoding, and it needs a codec that exposes
   coefficients (not ffmpeg's CLI). Out of scope for this module and stated as
   such in the research doc.

This module implements 1–3 for real and 4 as an explicitly unsupported path.
"""

from __future__ import annotations

import struct

from .container import TRAILER_MAGIC, TailCarrier, tail_extract, tail_hide


# ------------------------------------------------------------------- probe ----
def walk_atoms(data: bytes, offset: int = 0, end: int | None = None,
               depth: int = 0, max_depth: int = 6) -> list[dict]:
    """Walk ISO-BMFF atoms. Returns every box with size, type and offset."""
    end = len(data) if end is None else end
    atoms, pos = [], offset
    CONTAINERS = {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"udta", b"meta", b"edts", b"dinf"}
    while pos + 8 <= end:
        size, kind = struct.unpack(">I4s", data[pos:pos + 8])
        header = 8
        if size == 1:
            if pos + 16 > end:
                break
            size = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
            header = 16
        elif size == 0:
            size = end - pos
        if size < header or pos + size > end:
            atoms.append({"type": kind.decode("latin-1"), "offset": pos,
                          "size": size, "malformed": True})
            break
        node = {"type": kind.decode("latin-1"), "offset": pos, "size": size, "depth": depth}
        atoms.append(node)
        if kind in CONTAINERS and depth < max_depth:
            child_start = pos + header + (4 if kind == b"meta" else 0)
            atoms.extend(walk_atoms(data, child_start, pos + size, depth + 1, max_depth))
        pos += size
    return atoms


def probe_media(path: str) -> dict:
    """Report the structural places a payload could hide in this file."""
    with open(path, "rb") as fh:
        data = fh.read()
    report: dict = {"path": path, "bytes": len(data), "findings": []}
    if data[4:8] == b"ftyp":
        atoms = walk_atoms(data)
        report["container"] = "ISO-BMFF (mp4/mov)"
        well_formed = [a for a in atoms if not a.get("malformed")]
        last_end = max((a["offset"] + a["size"] for a in well_formed), default=0)
        if last_end < len(data):
            report["findings"].append(
                f"{len(data) - last_end} bytes after the last atom (offset {last_end}) "
                "— the classic trailer hiding place")
        for atom in atoms:
            if atom.get("malformed"):
                report["findings"].append(
                    f"unparseable bytes at {atom['offset']} ({len(data) - atom['offset']} B) "
                    "— not a valid atom, so not part of the movie")
        frees = [a for a in atoms if a["type"] in ("free", "skip") and a["size"] > 8]
        for atom in frees:
            report["findings"].append(
                f"{atom['type']} atom of {atom['size']} B at {atom['offset']} — filler carries data")
        report["atoms"] = [a for a in well_formed if a["size"] > 16][:40]
    elif data[:4] == b"RIFF" and data[8:12] == b"AVI ":
        report["container"] = "RIFF/AVI"
        idx = data.find(b"idx1")
        report["findings"].append("RIFF index at " + str(idx) if idx >= 0 else "no RIFF index")
    elif data[:4] == b"\x1a\x45\xdf\xa3":
        report["container"] = "Matroska/WebM"
        report["findings"].append("EBML container — check Attachments, Tags and Chapters elements")
    else:
        report["container"] = "unknown"
    return report


# ------------------------------------------------------- hide / extract ----
def media_hide(cover: str, payload: bytes, password: str, out: str,
               name: str = "payload.bin", mode: str = "trailer") -> dict:
    """Hide in a free atom (ISO-BMFF) or an appended trailer."""
    if mode in ("trailer", "auto", None):
        stats = tail_hide(cover, payload, password, out, name)
        stats["method"] = "mp4-trailer" if _is_mp4(cover) else "file-trailer"
        return stats
    if mode == "free":
        return _free_atom_hide(cover, payload, password, out, name)
    raise ValueError("mode must be 'trailer' or 'free'")


def _is_mp4(path: str) -> bool:
    with open(path, "rb") as fh:
        return fh.read(8)[4:8] == b"ftyp"


def _free_atom_hide(cover: str, payload: bytes, password: str, out: str,
                    name: str = "payload.bin") -> dict:
    from .carrier import embed

    with open(cover, "rb") as fh:
        data = fh.read()
    if data[4:8] != b"ftyp":
        raise ValueError("free-atom mode needs an ISO-BMFF file")
    atoms = walk_atoms(data)
    last_end = max(a["offset"] + a["size"] for a in atoms)
    carrier = TailCarrier(data[:last_end])
    stats = embed(carrier, payload, password, name, 6)
    blob = TRAILER_MAGIC + __import__("struct").pack(">I", len(carrier.blob)) + bytes(carrier.blob)
    box = struct.pack(">I4s", len(blob) + 8, b"free") + blob
    with open(out, "wb") as fh:
        fh.write(data[:last_end] + box + data[last_end:])
    stats["method"] = "mp4-free-atom"
    stats["free_atom_bytes"] = len(box)
    return stats


def media_extract(stego: str, password: str) -> tuple[str, bytes]:
    return tail_extract(stego, password)


def reserve_trailer_experiment(cover: str, payload: bytes, password: str, out: str,
                               name: str = "payload.bin", mode: str = "free") -> dict:
    """Convenience alias kept for the experiment harness."""
    return media_hide(cover, payload, password, out, name, mode)


def udta_comment_hide(cover: str, payload: bytes, password: str, out: str,
                      name: str = "payload.bin") -> dict:
    """Store the frame as a hex string in a udta ©cmt atom (requires ffmpeg)."""
    import shutil
    import subprocess
    import tempfile

    from .crypto import build_frame

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("udta mode needs ffmpeg on PATH")
    frame, _, _ = build_frame(password, 9, name, payload)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as meta:
        meta.write(";FFMETADATA1\ncomment=" + frame.hex() + "\n")
        meta_path = meta.name
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", cover,
                    "-i", meta_path, "-map_metadata", "1", "-codec", "copy", out], check=True)
    return {"method": "mp4-udta-comment", "frame_bytes": len(frame)}


def udta_comment_extract(stego: str, password: str) -> tuple[str, bytes]:
    import json
    import shutil
    import subprocess

    from .crypto import Keys, decrypt, derive_master

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("udta extraction needs ffprobe on PATH")
    raw = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format_tags=comment",
                          "-of", "json", stego], capture_output=True, text=True, check=True).stdout
    comment = json.loads(raw).get("format", {}).get("tags", {}).get("comment", "")
    frame = bytes.fromhex(comment)
    keys = Keys(derive_master(password, frame[10:26]))
    if frame[:8] != keys.magic():
        raise ValueError("no MediaCipher frame in udta comment")
    sealed_len = struct.unpack(">I", frame[26:30])[0]
    msg = decrypt(keys, frame[30:30 + sealed_len])
    name, _, data = msg.partition(b"\x00")
    return name.decode("utf-8", "replace"), data
