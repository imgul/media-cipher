"""Reproducible measurements behind docs/RESEARCH.md.

Each experiment answers one question with a number:

``image_roundtrip``      Does a keyed-LSB PNG payload survive save/load exactly?
``image_capacity``       Bits per pixel achieved, and PSNR at several fill ratios.
``chisquare_detection``  Can Westfeld's chi-square attack see the payload, and at
                         what fill ratio does the verdict flip?
``jpeg_survival``        What happens to a PNG payload after one JPEG round trip?
``audio_roundtrip``      Exact WAV round trip, and PSNR/SNR cost.
``gif_roundtrip``        Palette GIF with transparency protection, exact?
``pdf_roundtrip``        Incremental-update PDF payload, exact?
``container_roundtrip``  Appended-trailer and free-atom payloads in a real MP4.
``repeat_ecc``           Does repetition survive a resave, and at what capacity?

Nothing here asserts a security property. It reports bit error rates and
detector scores so the prose can cite a measurement instead of a feeling.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import struct
import subprocess
import tempfile
import wave


# --------------------------------------------------------------- fixtures ----
def _synth_png(path: str, w: int = 640, h: int = 400, mode: str = "RGB") -> str:
    from PIL import Image

    img = Image.new(mode, (w, h))
    px = []
    for y in range(h):
        for x in range(w):
            r = int(120 + 60 * math.sin(x / 37) + 20 * math.sin(y / 11))
            g = int(110 + 50 * math.sin((x + y) / 53))
            b = int(130 + 40 * math.cos(x / 91) * math.sin(y / 29))
            n = ((x * 7 + y * 13) % 9) - 4  # deterministic fine texture
            px.append((max(0, min(255, r + n)), max(0, min(255, g - n)),
                       max(0, min(255, b + n))))
    img.putdata(px)
    img.save(path, "PNG")
    return path


def _synth_palette_gif(path: str, w: int = 320, h: int = 200, frames: int = 2) -> str:
    from PIL import Image

    imgs = []
    for f in range(frames):
        px = []
        for y in range(h):
            for x in range(w):
                idx = ((x * 3 + y * 5 + f * 17) % 200) + 10
                px.append(idx)
        im = Image.new("P", (w, h))
        palette = []
        for i in range(256):
            palette += [(i * 3) % 256, (i * 7) % 256, (i * 11) % 256]
        im.putpalette(palette)
        im.putdata(px)
        imgs.append(im)
    imgs[0].save(path, "GIF", save_all=True, append_images=imgs[1:], duration=120)
    return path


def _synth_wav(path: str, seconds: float = 3.0, rate: int = 44100) -> str:
    n = int(seconds * rate)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = bytearray()
        for i in range(n):
            v = int(9000 * math.sin(2 * math.pi * 440 * i / rate)
                    + 4000 * math.sin(2 * math.pi * 1337 * i / rate)
                    + ((i * 37) % 251) - 125)
            frames += struct.pack("<H", v & 0xFFFF)
        w.writeframes(bytes(frames))
    return path


def _synth_pdf(path: str) -> str:
    content = b"BT /F1 24 Tf 72 720 Td (MediaCipher test document) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    with open(path, "wb") as fh:
        fh.write(out)
    return path


def _ffmpeg() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _synth_mp4(path: str) -> str | None:
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        return None
    subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", "testsrc=size=320x240:rate=15:duration=2",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
         "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", path],
        check=True,
    )
    return path


# ------------------------------------------------------------ experiments ----
def exp_image_roundtrip(work: str) -> dict:
    from .image import png_extract, png_hide, png_psnr

    cover = _synth_png(os.path.join(work, "cover.png"))
    payload = os.urandom(20_000)
    stego = os.path.join(work, "stego.png")
    stats = png_hide(cover, payload, "correct horse battery staple", stego, "secret.bin")
    name, back = png_extract(stego, "correct horse battery staple")
    wrong = None
    try:
        png_extract(stego, "wrong password")
    except Exception:
        wrong = "rejected"
    return {
        "payload_bytes": len(payload),
        "exact": back == payload,
        "name_preserved": name == "secret.bin",
        "wrong_password": wrong or "ACCEPTED — BUG",
        "psnr_db": round(png_psnr(cover, stego), 2),
        "fill_ratio": round(stats["fill"], 4),
        "stego_bytes": os.path.getsize(stego),
        "cover_bytes": os.path.getsize(cover),
    }


def exp_image_capacity(work: str) -> dict:
    from .image import png_hide, png_psnr

    cover = _synth_png(os.path.join(work, "cap.png"))
    from PIL import Image

    w, h = Image.open(cover).size
    slots = w * h * 3
    rows = []
    for frac in (0.05, 0.10, 0.25, 0.50, 0.90):
        payload = os.urandom(int((slots * frac) / 8) - 60)
        out = os.path.join(work, f"cap_{frac}.png")
        png_hide(cover, payload, "pw", out)
        rows.append({
            "fill": frac,
            "bpp": round(len(payload) * 8 / (w * h), 4),
            "payload_kb": round(len(payload) / 1024, 1),
            "psnr_db": round(png_psnr(cover, out), 2),
        })
    return {"cover": f"{w}x{h}", "slots": slots, "max_kb": round((slots / 8 - 60) / 1024, 1), "rows": rows}


def exp_chisquare(work: str) -> dict:
    from .image import chi_square_pvalue, png_hide

    cover = _synth_png(os.path.join(work, "chi.png"))
    from PIL import Image

    w, h = Image.open(cover).size
    slots = w * h * 3
    rows = [{"fill": 0.0, "chi2_p": round(chi_square_pvalue(cover), 4)}]
    for frac in (0.10, 0.25, 0.50, 0.90):
        payload = os.urandom(int((slots * frac) / 8) - 60)
        out = os.path.join(work, f"chi_{frac}.png")
        png_hide(cover, payload, "pw", out)
        rows.append({"fill": frac, "chi2_p": round(chi_square_pvalue(out), 4)})
    return {
        "test": "Westfeld chi-square on the LSB plane; p->1 means 'LSB plane overwritten'",
        "rows": rows,
    }


def exp_jpeg_survival(work: str) -> dict:
    from PIL import Image

    from .image import png_extract, png_hide

    cover = _synth_png(os.path.join(work, "j.png"))
    payload = os.urandom(4_000)
    stego = os.path.join(work, "j_stego.png")
    png_hide(cover, payload, "pw", stego, "s.bin")
    rows = []
    for quality in (95, 85, 70, 50):
        resaved = os.path.join(work, f"j_q{quality}.jpg")
        Image.open(stego).convert("RGB").save(resaved, "JPEG", quality=quality)
        as_png = os.path.join(work, f"j_q{quality}.png")
        Image.open(resaved).save(as_png, "PNG")
        try:
            _, back = png_extract(as_png, "pw")
            survived = back[:len(payload)] == payload
        except Exception:
            survived = False
        rows.append({"jpeg_quality": quality, "payload_survived": survived})
    return {"payload_bytes": len(payload), "rows": rows}


def exp_audio_roundtrip(work: str) -> dict:
    from .audio import wav_extract, wav_hide, wav_snr

    cover = _synth_wav(os.path.join(work, "cover.wav"))
    payload = os.urandom(10_000)
    stego = os.path.join(work, "stego.wav")
    stats = wav_hide(cover, payload, "pw", stego, "s.bin")
    _, back = wav_extract(stego, "pw")
    return {
        "payload_bytes": len(payload),
        "exact": back == payload,
        "snr_db": round(wav_snr(cover, stego), 2),
        "fill_ratio": round(stats["fill"], 4),
        "capacity_kb": round((wave.open(cover).getnframes() / 8 - 54) / 1024, 1),
    }


def exp_gif_roundtrip(work: str) -> dict:
    from .gif import gif_extract, gif_hide

    cover = _synth_palette_gif(os.path.join(work, "cover.gif"))
    payload = os.urandom(3_000)
    stego = os.path.join(work, "stego.gif")
    stats = gif_hide(cover, payload, "pw", stego, "s.bin")
    _, back = gif_extract(stego, "pw")
    return {"payload_bytes": len(payload), "exact": back == payload,
            "fill_ratio": round(stats["fill"], 4), "reordered_palette": stats["reordered_palette"]}


def exp_pdf_roundtrip(work: str) -> dict:
    from .pdf import append_stream_payload, extract_stream_payload

    cover = _synth_pdf(os.path.join(work, "cover.pdf"))
    payload = b"the quick brown fox " * 40
    stego = os.path.join(work, "stego.pdf")
    from .crypto import build_frame

    frame, _, _ = build_frame("pw", 5, "s.bin", payload)
    stats = append_stream_payload(cover, frame, stego)
    name, back = extract_stream_payload(stego, "pw")
    wrong = None
    try:
        extract_stream_payload(stego, "wrong")
    except Exception:
        wrong = "rejected"
    return {"payload_bytes": len(payload), "exact": back == payload,
            "name_preserved": name == "s.bin", "wrong_password": wrong or "ACCEPTED — BUG",
            "added_bytes": stats["added_bytes"],
            "still_valid_pdf": open(stego, "rb").read().startswith(b"%PDF")}


def exp_container_roundtrip(work: str) -> dict:
    from .container import tail_extract, tail_hide
    from .video import media_hide, probe_media

    clip = _synth_mp4(os.path.join(work, "clip.mp4"))
    if clip is None:
        return {"skipped": "no ffmpeg available"}
    payload = os.urandom(2_000)
    out = os.path.join(work, "clip_stego.mp4")
    stats = media_hide(clip, payload, "pw", out, "s.bin", mode="trailer")
    name, back = tail_extract(out, "pw", cover_len=os.path.getsize(clip))
    free_out = os.path.join(work, "clip_free.mp4")
    stats_free = media_hide(clip, payload, "pw", free_out, "s.bin", mode="free")
    _, back_free = tail_extract(free_out, "pw", cover_len=os.path.getsize(clip))
    return {
        "container": probe_media(out)["container"],
        "trailer_exact": back == payload,
        "free_atom_exact": back_free == payload,
        "growth_bytes_trailer": os.path.getsize(out) - os.path.getsize(clip),
        "growth_bytes_free": os.path.getsize(free_out) - os.path.getsize(clip),
        "free_atom_bytes": stats_free["free_atom_bytes"],
    }


def exp_repeat_ecc(work: str) -> dict:
    from PIL import Image

    from .image import png_extract, png_hide

    cover = _synth_png(os.path.join(work, "ecc.png"))
    rows = []
    for repeat in (1, 3):
        payload = os.urandom(2_000)
        stego = os.path.join(work, f"ecc_r{repeat}.png")
        stats = png_hide(cover, payload, "pw", stego, "s.bin", repeat=repeat)
        jpg = os.path.join(work, f"ecc_r{repeat}.jpg")
        Image.open(stego).convert("RGB").save(jpg, "JPEG", quality=95)
        png = os.path.join(work, f"ecc_r{repeat}_back.png")
        Image.open(jpg).save(png, "PNG")
        survived = False
        try:
            _, back = png_extract(png, "pw", repeat=repeat)
            survived = back == payload
        except Exception:
            pass
        rows.append({"repeat": repeat, "fill": round(stats["fill"], 4),
                     "survived_jpeg95": survived})
    return {"rows": rows,
            "note": "repetition is a majority vote; it repairs light damage, not re-quantisation"}


def exp_spread_spectrum(work: str) -> dict:
    """The robust class: does a spread-spectrum mark survive real MP3 encoding?

    This is the experiment the whole "survives sharing" question reduces to. It is
    also the honest counter-example to the rest of this repo: the payload survives,
    and the reason it survives is a 23 dB watermark, which is audible.
    """
    import subprocess
    import wave

    import numpy as np

    from . import robust

    ff = _ffmpeg()
    if ff is None:
        return {"skipped": "no ffmpeg"}

    fs = 44100
    n = int(fs * 60)
    rng = np.random.default_rng(3)
    t = np.arange(n) / fs
    host = sum(
        a * np.sin(2 * np.pi * f * t + ph)
        for a, f, ph in [(0.30, 220, 0), (0.22, 330, 1), (0.15, 440, 2), (0.09, 660, 3)]
    )
    host = host + 0.02 * rng.standard_normal(n)
    host = host / np.max(np.abs(host)) * 0.8

    key = b"correct horse battery staple"
    payload = b"VX-7734!"          # 8 bytes: a codeword, not a document
    rep = 16

    def through_mp3(y: np.ndarray, bitrate: str) -> np.ndarray:
        wav = (np.clip(y, -1, 1) * 32767).astype(np.int16)
        src = os.path.join(work, "ss.wav")
        with wave.open(src, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(fs)
            w.writeframes(wav.tobytes())
        mp3 = os.path.join(work, "ss.mp3")
        subprocess.run(
            [ff, "-y", "-loglevel", "error", "-i", src, "-b:a", bitrate, mp3], check=True
        )
        out = os.path.join(work, "ss_out.wav")
        subprocess.run(
            [ff, "-y", "-loglevel", "error", "-i", mp3, "-ac", "1", "-ar", str(fs), out],
            check=True,
        )
        with wave.open(out, "rb") as w:
            return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(
                float
            ) / 32767

    rows = []
    for alpha in (0.03, 0.06, 0.12):
        y = robust.embed(host, payload, key, fs, alpha=alpha, rep=rep)
        snr = 10 * np.log10(np.sum(host**2) / np.sum((y - host) ** 2))
        row = {"alpha": alpha, "snr_db": round(float(snr), 1)}
        for bitrate in ("128k", "64k", "32k"):
            got = robust.extract(through_mp3(y, bitrate), len(payload), key, fs, rep=rep)
            row[bitrate] = {
                "exact": got == payload,
                "ber_pct": round(robust.ber(payload, got) * 100, 1),
            }
        rows.append(row)

    return {
        "payload_bytes": len(payload),
        "audio_seconds": 60,
        "repetitions": rep,
        "capacity_bytes_at_60s": robust.capacity_bytes(n, 6000, rep),
        "rows": rows,
        "note": (
            "survival requires ~23 dB SNR; 30 dB (alpha=0.03) leaves 3-4% BER and "
            "fails. 23 dB is audible on quiet material."
        ),
    }


def exp_dct_qim(work: str) -> dict:
    """Does DCT/QIM actually survive JPEG re-encoding? The register claimed it did.

    Four things are measured, because the claim as usually stated is too coarse:
    re-encode at descending quality, cropping (grid preserved), resizing (grid
    broken), and a WhatsApp-shaped chain of resize-then-re-encode.
    """
    import numpy as np
    from PIL import Image

    from . import dctqim

    rng = np.random.default_rng(11)
    h = w = 512
    yy, xx = np.mgrid[0:h, 0:w]
    base = (
        0.5
        + 0.25 * np.sin(xx / 9.0)
        + 0.2 * np.cos(yy / 13.0)
        + 0.15 * np.sin((xx + yy) / 21.0)
    )
    img = (base + rng.normal(0, 0.04, (h, w))).clip(0, 1)
    arr = np.stack([img, img * 0.97, img * 0.93], axis=-1)
    cover = os.path.join(work, "q_cover.jpg")
    Image.fromarray((arr * 255).astype(np.uint8)).save(cover, quality=92)

    payload = b"VX-7734!"
    stego = os.path.join(work, "q_stego.jpg")
    try:
        dctqim.embed(cover, payload, stego, delta=60)
    except RuntimeError as exc:                      # jpeglib missing
        return {"skipped": str(exc)}

    def attempt(path: str) -> dict:
        got = dctqim.extract(path, len(payload), delta=60)
        return {
            "exact": got == payload,
            # the honest gradient: `exact` is all-or-nothing and would report a
            # 2-bit error as a total loss
            "stream_bit_accuracy_pct": round(
                dctqim.stream_bit_accuracy(path, payload, delta=60) * 100, 1
            ),
        }

    rows = []
    for q in (95, 90, 85, 75, 60, 50, 40):
        out = os.path.join(work, f"q_re{q}.jpg")
        Image.open(stego).convert("RGB").save(out, quality=q)
        rows.append({"attack": f"re-encode q{q}", **attempt(out)})

    im = Image.open(stego).convert("RGB")
    W, H = im.size

    crop = os.path.join(work, "q_crop.jpg")
    im.crop((0, 0, int(W * 0.9), int(H * 0.9))).save(crop, quality=90)
    rows.append({"attack": "crop 90% (grid preserved)", **attempt(crop)})

    for scale in (0.5, 0.8):
        rs = os.path.join(work, f"q_rs{int(scale*100)}.jpg")
        im.resize((int(W * scale), int(H * scale)), Image.LANCZOS).save(rs, quality=90)
        rows.append({"attack": f"resize x{scale} (grid broken)", **attempt(rs)})

    wa = os.path.join(work, "q_whatsapp.jpg")
    im.resize((1600, int(H * 1600 / W)), Image.LANCZOS).save(wa, quality=70)
    rows.append({"attack": "whatsapp-shaped: 1600px + q70", **attempt(wa)})

    # A stronger mark for the low-quality tail: the only lever that helps is
    # amplitude, and it costs PSNR.
    strong = os.path.join(work, "q_stego90.jpg")
    dctqim.embed(cover, payload, strong, delta=90)
    for q in (50, 40):
        out = os.path.join(work, f"q_s90_re{q}.jpg")
        Image.open(strong).convert("RGB").save(out, quality=q)
        rows.append({"attack": f"delta=90, re-encode q{q}", **attempt(out)})

    return {
        "payload_bytes": len(payload),
        "delta": 60,
        "psnr_db": round(dctqim.psnr(cover, stego), 2),
        "psnr_db_delta90": round(dctqim.psnr(cover, strong), 2),
        "capacity_bytes_512px": dctqim.capacity_bytes(cover),
        "rows": rows,
        "note": (
            "re-encode survives at every quality; cropping survives because the 8x8 "
            "grid stays aligned; resizing destroys it at every amplitude tried, and "
            "raising delta does not help - the payload is desynchronised, not damaged."
        ),
    }

EXPERIMENTS = {
    "image_roundtrip": exp_image_roundtrip,
    "image_capacity": exp_image_capacity,
    "chisquare_detection": exp_chisquare,
    "jpeg_survival": exp_jpeg_survival,
    "audio_roundtrip": exp_audio_roundtrip,
    "gif_roundtrip": exp_gif_roundtrip,
    "pdf_roundtrip": exp_pdf_roundtrip,
    "container_roundtrip": exp_container_roundtrip,
    "repeat_ecc": exp_repeat_ecc,
    "spread_spectrum": exp_spread_spectrum,
    "dct_qim": exp_dct_qim,
}



def run_all(out_dir: str = "reports") -> dict:
    os.makedirs(out_dir, exist_ok=True)
    results = {}
    with tempfile.TemporaryDirectory() as work:
        for name, fn in EXPERIMENTS.items():
            try:
                results[name] = fn(work)
            except Exception as exc:  # a failing experiment is a result, not a crash
                results[name] = {"error": f"{type(exc).__name__}: {exc}"}
    with open(os.path.join(out_dir, "bench.json"), "w") as fh:
        json.dump(results, fh, indent=2)
    return results
