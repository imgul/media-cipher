"""WAV carrier: per-sample LSB in 16-bit PCM.

Capacity: one slot per sample frame, so a 44.1 kHz stereo file gives 88,200
slots per second — about 11 kB of plaintext per second of audio at one bit per
sample. It is exact on round trip and dies on the first lossy encode, which is
the whole point of the comparison table in the research doc.
"""

from __future__ import annotations

import struct

from .carrier import Capacity, SlotCarrier, embed, extract


class WavCarrier(SlotCarrier):
    bits = 1
    method_id = 2

    def __init__(self, raw: bytearray, channels: int, rate: int):
        self.raw = raw
        self.channels = channels
        self.rate = rate

    @property
    def n(self) -> int:
        return len(self.raw) // 2

    def get(self, index: int) -> int:
        return self.raw[index * 2] | (self.raw[index * 2 + 1] << 8)

    def set(self, index: int, value: int) -> None:
        self.raw[index * 2] = value & 0xFF
        self.raw[index * 2 + 1] = (value >> 8) & 0xFF

    @classmethod
    def load(cls, path: str):
        import wave

        with wave.open(path, "rb") as w:
            if w.getsampwidth() != 2:
                raise ValueError(
                    f"{path}: need 16-bit PCM (got {w.getsampwidth() * 8}-bit). "
                    "Convert: ffmpeg -i in -c:a pcm_s16le out.wav"
                )
            return cls(bytearray(w.readframes(w.getnframes())), w.getnchannels(), w.getframerate())

    def save(self, path: str) -> None:
        import wave

        with wave.open(path, "wb") as w:
            w.setnchannels(self.channels)
            w.setsampwidth(2)
            w.setframerate(self.rate)
            w.writeframes(bytes(self.raw))


def wav_capacity(path: str) -> Capacity:
    carrier = WavCarrier.load(path)
    return Capacity(slots=carrier.n, bits=1, repeat=1)


def wav_hide(cover: str, payload: bytes, password: str, out: str,
             name: str = "payload.bin", repeat: int = 1) -> dict:
    carrier = WavCarrier.load(cover)
    stats = embed(carrier, payload, password, name, WavCarrier.method_id, repeat)
    carrier.save(out)
    stats["method"] = "wav-lsb"
    return stats


def wav_extract(stego: str, password: str, repeat: int = 1) -> tuple[str, bytes]:
    return extract(WavCarrier.load(stego), password, repeat)


def wav_snr(cover: str, stego: str) -> float:
    import math

    a, b = WavCarrier.load(cover), WavCarrier.load(stego)
    signal = sum((v - 32768) ** 2 for v in (a.get(i) for i in range(a.n)))
    noise = sum((a.get(i) - b.get(i)) ** 2 for i in range(a.n))
    if noise == 0:
        return 99.0
    return 10 * math.log10(signal / noise)
