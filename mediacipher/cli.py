"""MediaCipher — hide encrypted messages inside ordinary media files.

    python3 -m mediacipher hide photo.png -m secret.txt -p "pass phrase" -o out.png
    python3 -m mediacipher show out.png -p "pass phrase" -o recovered.txt
    python3 -m mediacipher capacity photo.png
    python3 -m mediacipher probe clip.mp4

Supported carriers and what each is actually good for are documented in
``docs/RESEARCH.md``. The tool is deliberately loud about the fact that
keyed-LSB in a PNG is survivable against *casual* inspection and nothing more.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from .crypto import FRAME_FIXED_OVERHEAD

from .carrier import CarrierError

VERSION = "0.1.0"

CARRIERS = {
    ".png": "png", ".wav": "wav", ".gif": "gif", ".pdf": "pdf",
    ".mp4": "media", ".mov": "media", ".m4v": "media", ".webm": "media",
    ".mkv": "media", ".avi": "media",
}


def _carrier_for(path: str, override: str | None) -> str:
    if override:
        return override
    ext = os.path.splitext(path)[1].lower()
    if ext not in CARRIERS:
        raise SystemExit(f"unknown carrier {ext!r} — pass --carrier {{{','.join(sorted(set(CARRIERS.values())))}}}")
    return CARRIERS[ext]


def _capacity(path: str, carrier: str, repeat: int) -> dict:
    from .audio import wav_capacity
    from .container import TailCarrier
    from .gif import gif_capacity
    from .image import PngCarrier

    if carrier == "png":
        c = PngCarrier.load(path)
        return {"slots": c.n, "payload_bytes": max(0, (c.n - 208) // repeat // 8 - FRAME_FIXED_OVERHEAD)}
    if carrier == "gif":
        c = gif_capacity(path)
        return {"slots": c.slots, "payload_bytes": max(0, (c.slots - 208) // repeat // 8 - FRAME_FIXED_OVERHEAD)}
    if carrier == "wav":
        c = wav_capacity(path)
        return {"slots": c.slots, "payload_bytes": max(0, (c.slots - 208) // repeat // 8 - FRAME_FIXED_OVERHEAD)}
    if carrier == "media":
        from . import video
        return {"note": "container trailer grows with the file", "probe": video.probe_media(path)}
    if carrier == "pdf":
        return {"note": "incremental update is unbounded; the PDF only grows"}
    return {"error": "unknown carrier"}


def _hide(args) -> dict:
    from . import audio, container, gif, image, pdf, video

    carrier = _carrier_for(args.cover, args.carrier)
    with open(args.message, "rb") as fh:
        payload = fh.read()
    name = os.path.basename(args.message)
    out = args.out or _default_out(args.cover)

    if carrier == "png":
        if args.mode == "text":
            return container.png_comment_hide(args.cover, payload, args.password, out, name)
        return image.png_hide(args.cover, payload, args.password, out, name, args.repeat)
    if carrier == "wav":
        return audio.wav_hide(args.cover, payload, args.password, out, name, args.repeat)
    if carrier == "gif":
        return gif.gif_hide(args.cover, payload, args.password, out, name, args.repeat)
    if carrier == "pdf":
        if args.mode == "info":
            return pdf.info_field_hide(args.cover, payload, args.password, out, name)
        stats = pdf.append_stream_payload(args.cover, _frame_bytes(payload, args.password, name), out)
        stats["payload_bytes"] = len(payload)
        return stats
    if carrier == "media":
        if args.mode == "udta":
            return video.udta_comment_hide(args.cover, payload, args.password, out, name)
        return video.media_hide(args.cover, payload, args.password, out, name, args.mode)
    raise SystemExit("unsupported carrier")


def _frame_bytes(payload: bytes, password: str, name: str) -> bytes:
    from .crypto import build_frame

    frame, _, _ = build_frame(password, 5, name, payload)
    return frame


def _default_out(cover: str) -> str:
    stem, ext = os.path.splitext(cover)
    return f"{stem}.stego{ext}"


def _show(args) -> tuple[str, bytes]:
    from . import audio, container, gif, image, pdf, video

    carrier = _carrier_for(args.stego, args.carrier)
    if carrier == "png":
        if args.mode == "text":
            return container.png_comment_extract(args.stego, args.password)
        return image.png_extract(args.stego, args.password, args.repeat)
    if carrier == "wav":
        return audio.wav_extract(args.stego, args.password, args.repeat)
    if carrier == "gif":
        return gif.gif_extract(args.stego, args.password, args.repeat)
    if carrier == "pdf":
        try:
            return pdf.extract_stream_payload(args.stego, args.password)
        except pdf.PdfError:
            return pdf.info_field_extract(args.stego, args.password)
    if carrier == "media":
        if args.mode == "udta":
            return video.udta_comment_extract(args.stego, args.password)
        return video.media_extract(args.stego, args.password)
    raise SystemExit("unsupported carrier")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mediacipher", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)

    h = sub.add_parser("hide", help="embed an encrypted payload in a media file")
    h.add_argument("cover")
    h.add_argument("-m", "--message", required=True)
    h.add_argument("-p", "--password", required=True)
    h.add_argument("-o", "--out")
    h.add_argument("--carrier", choices=sorted(set(CARRIERS.values())))
    h.add_argument("--mode", default="auto",
                   help="png: lsb|text · pdf: stream|info · video: trailer|free|udta")
    h.add_argument("--repeat", type=int, default=1, help="repetition ECC factor (costs capacity)")

    s = sub.add_parser("show", help="extract and decrypt a payload")
    s.add_argument("stego")
    s.add_argument("-p", "--password", required=True)
    s.add_argument("-o", "--out")
    s.add_argument("--carrier", choices=sorted(set(CARRIERS.values())))
    s.add_argument("--mode", default="auto")
    s.add_argument("--repeat", type=int, default=1)

    c = sub.add_parser("capacity", help="how much fits in this file")
    c.add_argument("file")
    c.add_argument("--carrier")
    c.add_argument("--repeat", type=int, default=1)
    c.add_argument("--json", action="store_true")

    pr = sub.add_parser("probe", help="find structural hiding places in a container")
    pr.add_argument("file")
    pr.add_argument("--json", action="store_true")

    b = sub.add_parser("bench", help="reproduce the measurements in docs/RESEARCH.md")
    b.add_argument("--out", default="reports")

    wm = sub.add_parser(
        "watermark",
        help="spread-spectrum mark that survives lossy re-encoding (small payload, audible)",
    )
    wmg = wm.add_mutually_exclusive_group(required=True)
    wmg.add_argument("--hide", nargs=2, metavar=("COVER_WAV", "OUT_WAV"))
    wmg.add_argument("--show", metavar="WAV")
    wm.add_argument("-m", "--message", help="payload for --hide (keep it under ~16 bytes/min)")
    wm.add_argument("-p", "--password", required=True)
    wm.add_argument("--len", type=int, help="payload length in bytes; required for --show")
    wm.add_argument("--alpha", type=float, default=None,
                    help="mark amplitude vs peak; 0.12 survives 32k MP3, 0.03 does not")
    wm.add_argument("--rep", type=int, default=16, help="repetitions per bit")

    jq = sub.add_parser(
        "dctqim",
        help="QIM in JPEG DCT coefficients: survives re-encoding, not resizing",
    )
    jqg = jq.add_mutually_exclusive_group(required=True)
    jqg.add_argument("--hide", nargs=2, metavar=("COVER_JPG", "OUT_JPG"))
    jqg.add_argument("--show", metavar="JPG")
    jq.add_argument("-m", "--message", help="payload for --hide")
    jq.add_argument("--len", type=int, help="payload length in bytes (optional for --show)")
    jq.add_argument("--delta", type=float, default=60.0,
                    help="dequantised step; larger survives harder, lowers PSNR")
    jq.add_argument("--capacity", action="store_true", help="report capacity and exit")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "hide":
            stats = _hide(args)
            print(json.dumps(stats, indent=2))
            return 0
        if args.cmd == "show":
            name, data = _show(args)
            if args.out:
                with open(args.out, "wb") as fh:
                    fh.write(data)
                print(f"recovered {len(data)} B ({name}) -> {args.out}", file=sys.stderr)
            else:
                sys.stdout.buffer.write(data)
            return 0
        if args.cmd == "capacity":
            carrier = _carrier_for(args.file, args.carrier)
            info = _capacity(args.file, carrier, args.repeat)
            print(json.dumps(info, indent=2) if args.json else info)
            return 0
        if args.cmd == "probe":
            from .video import probe_media

            info = probe_media(args.file)
            print(json.dumps(info, indent=2))
            return 0
        if args.cmd == "watermark":
            import wave

            import numpy as np

            from . import robust

            pw = args.password.encode()
            if args.hide:
                cover, out = args.hide
                if args.message is None:
                    raise SystemExit("--hide needs -m/--message")
                with wave.open(cover, "rb") as w:
                    fs, ch = w.getframerate(), w.getnchannels()
                    raw = w.readframes(w.getnframes())
                x = np.frombuffer(raw, dtype=np.int16).astype(float) / 32767
                if ch > 1:
                    x = x.reshape(-1, ch).mean(axis=1)
                payload = args.message.encode()
                alpha = args.alpha if args.alpha is not None else 0.12
                y = robust.embed(x, payload, pw, fs, alpha=alpha, rep=args.rep)
                pcm = (np.clip(y, -1, 1) * 32767).astype(np.int16)
                with wave.open(out, "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(fs)
                    w.writeframes(pcm.tobytes())
                snr = 10 * np.log10(np.sum(x**2) / np.sum((y - x) ** 2))
                print(json.dumps({
                    "out": out, "payload_bytes": len(payload), "alpha": alpha,
                    "rep": args.rep, "snr_db": round(float(snr), 1),
                    "warning": "SNR below ~25 dB is audible on quiet passages",
                }, indent=2))
                return 0
            if args.len is None:
                raise SystemExit("--show needs --len (bytes of the original payload)")
            with wave.open(args.show, "rb") as w:
                fs, ch = w.getframerate(), w.getnchannels()
                raw = w.readframes(w.getnframes())
            x = np.frombuffer(raw, dtype=np.int16).astype(float) / 32767
            if ch > 1:
                x = x.reshape(-1, ch).mean(axis=1)
            data = robust.extract(x, args.len, pw, fs, rep=args.rep)
            sys.stdout.buffer.write(data)
            return 0
        if args.cmd == "dctqim":
            from . import dctqim

            if args.capacity:
                target = args.hide[0] if args.hide else args.show
                print(json.dumps({"capacity_bytes": dctqim.capacity_bytes(target)}, indent=2))
                return 0
            if args.hide:
                cover, out = args.hide
                if args.message is None:
                    raise SystemExit("--hide needs -m/--message")
                info = dctqim.embed(cover, args.message.encode(), out, delta=args.delta)
                info["psnr_db"] = round(dctqim.psnr(cover, out), 2)
                info["note"] = (
                    "survives re-encoding and cropping; a resize move_the grid and it "
                    "is lost - see docs/RESEARCH.md 1.3"
                )
                print(json.dumps(info, indent=2))
                return 0
            data = dctqim.extract(args.show, args.len, delta=args.delta)
            if data is None:
                print("no payload found (wrong delta, or the image was resized)", file=sys.stderr)
                return 1
            sys.stdout.buffer.write(data)
            return 0
        if args.cmd == "bench":
            from .experiments import run_all

            result = run_all(args.out)
            print(json.dumps(result, indent=2))
            return 0
    except (CarrierError, ValueError, RuntimeError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
