"""Tests for MediaCipher. Run: python3 -m pytest -q  (or python3 tests/test_mediacipher.py)

These tests exist to keep the research doc honest. Every "exact" claim in
``docs/RESEARCH.md`` has a test here; the ones that are *supposed* to fail
(JPEG round trips, wrong passwords) assert the failure.
"""

from __future__ import annotations

import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mediacipher import crypto  # noqa: E402
from mediacipher.bitio import bit_error_rate, bits_to_bytes, bytes_to_bits  # noqa: E402
from mediacipher.experiments import (  # noqa: E402
    _synth_palette_gif, _synth_pdf, _synth_png, _synth_wav,
)


class Crypto(unittest.TestCase):
    def test_hkdf_matches_rfc5869_case1(self):
        ikm = bytes.fromhex("0b" * 22)
        salt = bytes.fromhex("000102030405060708090a0b0c")
        info = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9")
        okm = crypto.hkdf(ikm, info, 42, salt)
        self.assertEqual(okm.hex(), "3cb25f25faacd57a90434f64d0362f2a"
                                    "2d2d0a90cf1a5a4c5db02d56ecc4c5bf"
                                    "34007208d5b887185865")

    def test_magic_depends_on_password(self):
        salt = b"\x00" * 16
        a = crypto.Keys(crypto.derive_master("one", salt)).magic()
        b = crypto.Keys(crypto.derive_master("two", salt)).magic()
        self.assertNotEqual(a, b)
        self.assertEqual(len(a), 8)

    def test_roundtrip_both_backends(self):
        salt = os.urandom(16)
        keys = crypto.Keys(crypto.derive_master("pw", salt))
        msg = b"attack at dawn" * 10
        self.assertEqual(crypto.decrypt(keys, crypto.encrypt(keys, msg)), msg)

    def test_tamper_is_rejected(self):
        salt = os.urandom(16)
        keys = crypto.Keys(crypto.derive_master("pw", salt))
        blob = bytearray(crypto.encrypt(keys, b"hello"))
        blob[-5] ^= 0x01
        with self.assertRaises(Exception):
            crypto.decrypt(keys, bytes(blob))

    def test_frame_size_matches_reality(self):
        frame, _, _ = crypto.build_frame("pw", 1, "name.bin", b"x" * 100)
        self.assertEqual(len(frame), crypto.frame_size(100, len("name.bin")))


class Bits(unittest.TestCase):
    def test_bytes_bits_roundtrip(self):
        data = os.urandom(64)
        self.assertEqual(bits_to_bytes(bytes_to_bits(data)), data)

    def test_bit_error_rate_identity(self):
        data = os.urandom(32)
        self.assertEqual(bit_error_rate(data, data), 0.0)


class Png(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.cover = _synth_png(os.path.join(self.dir, "c.png"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip_exact(self):
        from mediacipher.image import png_extract, png_hide

        payload = os.urandom(15_000)
        out = os.path.join(self.dir, "s.png")
        png_hide(self.cover, payload, "correct horse", out, "s.bin")
        name, back = png_extract(out, "correct horse")
        self.assertEqual(back, payload)
        self.assertEqual(name, "s.bin")

    def test_wrong_password_rejected(self):
        from mediacipher.carrier import CarrierError
        from mediacipher.image import png_extract, png_hide

        out = os.path.join(self.dir, "s.png")
        png_hide(self.cover, b"secret", "right", out, "s.bin")
        with self.assertRaises(CarrierError):
            png_extract(out, "wrong")

    def test_capacity_matches_arithmetic(self):
        from PIL import Image

        from mediacipher.image import PngCarrier

        carrier = PngCarrier.load(self.cover)
        w, h = Image.open(self.cover).size
        self.assertEqual(carrier.n, w * h * 3)

    def test_over_capacity_refused(self):
        from mediacipher.carrier import CarrierError
        from mediacipher.image import png_hide

        with self.assertRaises(CarrierError):
            png_hide(self.cover, os.urandom(200_000), "pw",
                     os.path.join(self.dir, "x.png"))

    def test_payload_dies_in_jpeg(self):
        """The headline limitation, asserted rather than claimed."""
        from PIL import Image

        from mediacipher.image import png_extract, png_hide

        out = os.path.join(self.dir, "s.png")
        png_hide(self.cover, os.urandom(2_000), "pw", out, "s.bin")
        jpg = os.path.join(self.dir, "s.jpg")
        Image.open(out).save(jpg, "JPEG", quality=95)
        png = os.path.join(self.dir, "s_back.png")
        Image.open(jpg).save(png, "PNG")
        with self.assertRaises(Exception):
            png_extract(png, "pw")

    def test_chi_square_sees_full_capacity(self):
        from mediacipher.image import chi_square_pvalue, png_capacity, png_hide

        cap = png_capacity(self.cover).payload_bytes
        out = os.path.join(self.dir, "full.png")
        png_hide(self.cover, os.urandom(cap - 100), "pw", out)
        self.assertGreater(chi_square_pvalue(out), 0.01)


class Audio(unittest.TestCase):
    def test_roundtrip_exact(self):
        from mediacipher.audio import wav_extract, wav_hide

        with tempfile.TemporaryDirectory() as d:
            cover = _synth_wav(os.path.join(d, "c.wav"))
            payload = os.urandom(8_000)
            out = os.path.join(d, "s.wav")
            wav_hide(cover, payload, "pw", out, "s.bin")
            self.assertEqual(wav_extract(out, "pw")[1], payload)


class Gif(unittest.TestCase):
    def test_custom_codec_preserves_indices_and_pillow_does_not(self):
        """The reason a custom GIF codec exists, asserted on real behaviour.

        Two separate facts: our writer round-trips indices exactly; Pillow
        re-quantises once the palette is disturbed (a remapped palette is the
        realistic case, and the one embedding produces).
        """
        from PIL import Image

        from mediacipher.gif import reorder_palette
        from mediacipher.gifcodec import parse, write

        with tempfile.TemporaryDirectory() as d:
            cover = _synth_palette_gif(os.path.join(d, "c.gif"))
            original = parse(open(cover, "rb").read())

            ours = os.path.join(d, "ours.gif")
            with open(ours, "wb") as fh:
                fh.write(write(original))
            reparsed = parse(open(ours, "rb").read())
            self.assertEqual([list(f.indices) for f in original.frames],
                             [list(f.indices) for f in reparsed.frames])

            reorder_palette(original)
            remapped = os.path.join(d, "remapped.gif")
            with open(remapped, "wb") as fh:
                fh.write(write(original))
            disturbed = parse(open(remapped, "rb").read())

            via_pillow = os.path.join(d, "pillow.gif")
            Image.open(remapped).save(via_pillow, "GIF", save_all=True)
            pillow = parse(open(via_pillow, "rb").read())
            self.assertNotEqual(list(disturbed.frames[0].indices[:10]),
                                list(pillow.frames[0].indices[:10]),
                                "Pillow is expected to re-quantise a remapped palette; "
                                "if this passes, re-check whether the codec is still needed")

    def test_roundtrip_exact(self):
        from mediacipher.gif import gif_extract, gif_hide

        with tempfile.TemporaryDirectory() as d:
            cover = _synth_palette_gif(os.path.join(d, "c.gif"))
            payload = os.urandom(2_500)
            out = os.path.join(d, "s.gif")
            gif_hide(cover, payload, "pw", out, "s.bin")
            self.assertEqual(gif_extract(out, "pw")[1], payload)

    def test_lzw_roundtrip(self):
        import random

        from mediacipher.gifcodec import lzw_decode, lzw_encode

        random.seed(7)
        for size in (0, 1, 300, 5_000):
            data = bytes(random.randrange(16) for _ in range(size))
            self.assertEqual(bytes(lzw_decode(lzw_encode(data, 4), 4, size)), data)


class Pdf(unittest.TestCase):
    def test_incremental_update_roundtrip(self):
        from mediacipher.crypto import build_frame
        from mediacipher.pdf import append_stream_payload, extract_stream_payload

        with tempfile.TemporaryDirectory() as d:
            cover = _synth_pdf(os.path.join(d, "c.pdf"))
            payload = b"contract addendum" * 20
            frame, _, _ = build_frame("pw", 5, "s.bin", payload)
            out = os.path.join(d, "s.pdf")
            append_stream_payload(cover, frame, out)
            self.assertEqual(extract_stream_payload(out, "pw")[1], payload)
            self.assertTrue(open(out, "rb").read().startswith(b"%PDF"))

    def test_info_field_roundtrip(self):
        from mediacipher.pdf import info_field_extract, info_field_hide

        with tempfile.TemporaryDirectory() as d:
            cover = _synth_pdf(os.path.join(d, "c.pdf"))
            out = os.path.join(d, "s.pdf")
            info_field_hide(cover, b"visible watermark", "pw", out)
            self.assertEqual(info_field_extract(out, "pw")[1], b"visible watermark")


class Container(unittest.TestCase):
    def test_tail_roundtrip_exact_growth(self):
        from mediacipher.container import TRAILER_MAGIC, tail_extract, tail_hide
        from mediacipher.crypto import frame_size

        with tempfile.TemporaryDirectory() as d:
            cover = os.path.join(d, "f.bin")
            with open(cover, "wb") as fh:
                fh.write(os.urandom(4096))
            payload = os.urandom(1_000)
            out = os.path.join(d, "s.bin")
            tail_hide(cover, payload, "pw", out, "s.bin")
            self.assertEqual(tail_extract(out, "pw")[1], payload)
            growth = os.path.getsize(out) - os.path.getsize(cover)
            # frame + salt trailer + locator (magic + u32)
            self.assertEqual(growth, frame_size(1000, len("s.bin"))
                             + crypto.SALT_LEN + len(TRAILER_MAGIC) + 4)

    def test_probe_finds_trailer(self):
        from mediacipher.container import TRAILER_MAGIC, tail_hide
        from mediacipher.video import probe_media

        with tempfile.TemporaryDirectory() as d:
            cover = os.path.join(d, "f.bin")
            with open(cover, "wb") as fh:
                fh.write(os.urandom(2048))
            out = os.path.join(d, "s.bin")
            tail_hide(cover, b"x" * 50, "pw", out)
            self.assertEqual(probe_media(out)["bytes"],
                             2048 + crypto.frame_size(50, 11) + crypto.SALT_LEN
                             + len(TRAILER_MAGIC) + 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)


# --- robust class: spread spectrum ------------------------------------------
# These pin the two claims the register makes about surviving re-encoding: the
# correlator works at a quiet-enough amplitude, and it degrades to chance (not
# to a wrong-but-confident answer) when the mark is too weak.

def _music(seconds=20, fs=44100, seed=3):
    import numpy as np

    n = int(fs * seconds)
    t = np.arange(n) / fs
    h = sum(a * np.sin(2 * np.pi * f * t + p)
            for a, f, p in [(0.3, 220, 0), (0.22, 330, 1), (0.15, 440, 2)])
    return h / max(abs(h)) / 1.25


def test_robust_survives_requantisation_at_adequate_amplitude():
    from mediacipher import robust

    fs, host, key = 44100, _music(), b"unit-test-key"
    payload = b"VX-7734!"
    y = robust.embed(host, payload, key, fs, alpha=0.12, rep=16)
    # 16-bit quantisation is the smallest version of "the file got re-encoded".
    round_trip = (y * 32767).astype("int16").astype(float) / 32767
    assert robust.extract(round_trip, len(payload), key, fs, rep=16) == payload


def test_robust_mark_is_small_but_measurable():
    import numpy as np

    from mediacipher import robust

    fs, host, key = 44100, _music(20), b"unit-test-key"
    y = robust.embed(host, b"VX-7734!", key, fs, alpha=0.12, rep=16)
    assert not np.allclose(y, host)                     # a mark was added
    mse = np.sum((y - host) ** 2)
    snr = 10 * np.log10(np.sum(host ** 2) / mse)
    assert 15 < snr < 32, f"SNR {snr:.1f} dB outside the measured band"


def test_robust_capacity_is_tiny_by_design():
    from mediacipher import robust

    # 60 s of 44.1 kHz audio is 2.6 M samples; capacity is single-digit bytes.
    assert robust.capacity_bytes(44100 * 60, 6000, 16) <= 8


def test_robust_wrong_key_fails():
    from mediacipher import robust

    fs, host = 44100, _music(20)
    payload = b"VX-7734!"
    y = robust.embed(host, payload, b"right-key", fs, alpha=0.12, rep=16)
    assert robust.extract(y, len(payload), b"wrong-key", fs, rep=16) != payload


def test_robust_too_large_payload_raises():
    import pytest

    from mediacipher import robust

    with pytest.raises(ValueError):
        robust.embed(_music(2), b"x" * 500, b"k", 44100, rep=16)


# --- DCT/QIM: the class that survives re-encoding ---------------------------
# These pin the two findings that matter: modulating the dequantised coefficient
# survives a re-encode, and resizing still destroys it. jpeglib is optional.

def _jpeg_cover(tmp, name="cover.jpg"):
    """A textured 256x256 cover — real photos have energy in mid frequencies."""
    import numpy as np
    from PIL import Image

    rng = np.random.default_rng(11)
    h = w = 256
    yy, xx = np.mgrid[0:h, 0:w]
    base = 0.5 + 0.25 * np.sin(xx / 9.0) + 0.2 * np.cos(yy / 13.0)
    img = (base + rng.normal(0, 0.04, (h, w))).clip(0, 1)
    path = str(tmp / name)
    Image.fromarray((np.stack([img, img, img], -1) * 255).astype("uint8")).save(
        path, "JPEG", quality=92
    )
    return path


def _dctqim():
    import pytest

    d = pytest.importorskip("mediacipher.dctqim")
    try:
        d.capacity_bytes
        import jpeglib  # noqa: F401
    except Exception:  # pragma: no cover
        pytest.skip("jpeglib not installed")
    return d


def test_dct_qim_round_trips_clean(tmp_path):
    from PIL import Image

    d = _dctqim()
    cover = _jpeg_cover(tmp_path)
    payload = b"VX-7734!"
    stego = str(tmp_path / "s.jpg")
    d.embed(cover, payload, stego, delta=60)
    assert d.extract(stego, len(payload), delta=60) == payload
    # blind extraction via the frame header
    assert d.extract(stego, None, delta=60) == payload
    assert 40 < d.psnr(cover, stego) < 60


def test_dct_qim_survives_re_encoding(tmp_path):
    """The claim the register makes, tested rather than assumed."""
    from PIL import Image

    d = _dctqim()
    cover = _jpeg_cover(tmp_path)
    payload = b"VX-7734!"
    stego = str(tmp_path / "s.jpg")
    d.embed(cover, payload, stego, delta=60)
    for q in (95, 90, 85, 75, 60):
        out = str(tmp_path / f"re{q}.jpg")
        Image.open(stego).convert("RGB").save(out, "JPEG", quality=q)
        got = d.extract(out, len(payload), delta=60)
        assert got == payload, f"payload lost at re-encode q{q}"
        assert d.stream_bit_accuracy(out, payload, delta=60) == 1.0


def test_dct_qim_dies_on_resize(tmp_path):
    """The negative result: geometry desynchronises, and strength does not help."""
    from PIL import Image

    d = _dctqim()
    cover = _jpeg_cover(tmp_path)
    payload = b"VX-7734!"
    stego = str(tmp_path / "s.jpg")
    d.embed(cover, payload, stego, delta=60)
    im = Image.open(stego).convert("RGB")
    w, h = im.size
    resized = str(tmp_path / "rs.jpg")
    im.resize((w // 2, h // 2), Image.LANCZOS).save(resized, "JPEG", quality=90)
    assert d.extract(resized, len(payload), delta=60) != payload
    # and it stays broken when the mark is made stronger
    strong = str(tmp_path / "strong.jpg")
    d.embed(cover, payload, strong, delta=120)
    im2 = Image.open(strong).convert("RGB")
    rs2 = str(tmp_path / "rs2.jpg")
    im2.resize((w // 2, h // 2), Image.LANCZOS).save(rs2, "JPEG", quality=90)
    assert d.extract(rs2, len(payload), delta=120) != payload


def test_dct_qim_survives_cropping(tmp_path):
    """Cropping keeps the 8x8 grid aligned, so it survives where resize does not."""
    from PIL import Image

    d = _dctqim()
    cover = _jpeg_cover(tmp_path)
    payload = b"VX-7734!"
    stego = str(tmp_path / "s.jpg")
    d.embed(cover, payload, stego, delta=60)
    im = Image.open(stego).convert("RGB")
    w, h = im.size
    cropped = str(tmp_path / "crop.jpg")
    im.crop((0, 0, int(w * 0.9), int(h * 0.9))).save(cropped, "JPEG", quality=90)
    assert d.extract(cropped, len(payload), delta=60) == payload


def test_stream_bit_accuracy_reveals_a_near_miss(tmp_path):
    """The measurement bug this repo made: `exact` hides a repairable error."""
    from PIL import Image

    d = _dctqim()
    cover = _jpeg_cover(tmp_path)
    payload = b"VX-7734!"
    stego = str(tmp_path / "s.jpg")
    d.embed(cover, payload, stego, delta=60)
    out = str(tmp_path / "re50.jpg")
    Image.open(stego).convert("RGB").save(out, "JPEG", quality=50)
    # extraction either succeeds or reports nothing; the stream is the real number
    assert d.stream_bit_accuracy(out, payload, delta=60) > 0.9
