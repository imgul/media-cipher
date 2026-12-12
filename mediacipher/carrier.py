"""A single embedding protocol shared by every exact-extraction carrier.

The hard part of a keyed stego format is bootstrapping: the bit positions are
derived from the key, the key is derived from a salt, and the salt has to live
somewhere the extractor can find without already knowing the key.

The protocol fixes that with a **salt trailer**: the last ``SALT_SLOTS`` carrier
slots hold the 16 random salt bytes, written straight (raster order), and every
message bit is written into a keyed shuffle of the slots *before* the trailer.
Random 16 bytes in the least significant bits of a carrier are statistically
indistinguishable from the carrier's own noise, so the trailer is not a
signature — and it is useless without the password.

A carrier is anything that can report a slot count and read/write an integer per
slot. That is all PNG, WAV, GIF and raw byte blobs have in common.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

from .bitio import bits_to_bytes, bytes_to_bits, positions, repeat_decode, repeat_encode
from .crypto import FRAME_FIXED_OVERHEAD, HEADER_OVERHEAD, Keys, build_frame, decrypt, derive_master, frame_fixed_overhead

SALT_LEN = 16
SALT_SLOTS = SALT_LEN * 8  # one binary slot per salt bit
HEADER_SLOTS = HEADER_OVERHEAD * 8


class CarrierError(RuntimeError):
    pass


class SlotCarrier:
    """Minimal interface: ``n`` slots, each an int in ``[0, 2**bits)``."""

    bits = 1

    @property
    def n(self) -> int:
        raise NotImplementedError

    def get(self, index: int) -> int:
        raise NotImplementedError

    def set(self, index: int, value: int) -> None:
        raise NotImplementedError


@dataclass
class Capacity:
    slots: int
    bits: int = 1
    repeat: int = 1

    @property
    def usable_slots(self) -> int:
        return max(0, self.slots - SALT_SLOTS)

    @property
    def payload_bytes(self) -> int:
        """Largest plaintext that fits, after framing and repetition."""
        return max(0, self.usable_slots // self.repeat // 8 - frame_fixed_overhead())


def exact_size(carrier: SlotCarrier, payload: bytes, password: str, name: str,
               method: int, repeat: int = 1) -> int:
    """Slots a payload will occupy: salt trailer + repeated frame bits."""
    from .crypto import frame_size

    return SALT_SLOTS + 8 * frame_size(len(payload), len(name.encode())) * repeat


class SizedCarrier:
    """A carrier whose slot count is unknown until the payload is known.

    Container trailers grow with the file, so their size follows from the frame
    size, which follows from the payload. ``embed`` resizes once up front via
    ``set_size`` instead of guessing and rounding.
    """

    def set_size(self, slots: int) -> None:  # pragma: no cover - interface
        raise NotImplementedError


def embed(carrier: SlotCarrier, payload: bytes, password: str, name: str,
          method: int, repeat: int = 1) -> dict:
    if isinstance(carrier, SizedCarrier):
        carrier.set_size(exact_size(carrier, payload, password, name, method, repeat))
    frame, keys, salt = build_frame(password, method, name, payload)
    bits = repeat_encode(bytes_to_bits(frame), repeat)

    if len(bits) > carrier.n - SALT_SLOTS:
        raise CarrierError(
            f"need {len(bits)} slots + {SALT_SLOTS} salt slots; carrier has {carrier.n}. "
            "Use a bigger carrier or drop repetition."
        )
    order = positions(keys, salt, len(bits), carrier.n - SALT_SLOTS)
    for bit, slot in zip(bits, order):
        current = carrier.get(slot)
        if (current & 1) != bit:
            carrier.set(slot, current ^ 1)

    for i in range(SALT_SLOTS):
        bit = (salt[i // 8] >> (7 - (i % 8))) & 1
        slot = carrier.n - SALT_SLOTS + i
        current = carrier.get(slot)
        if (current & 1) != bit:
            carrier.set(slot, current ^ 1)

    return {
        "name": name,
        "frame_bytes": len(frame),
        "payload_bytes": len(payload),
        "slots_used": len(bits) + SALT_SLOTS,
        "slots_available": carrier.n,
        "fill": (len(bits) + SALT_SLOTS) / carrier.n,
        "repeat": repeat,
    }


def extract(carrier: SlotCarrier, password: str, repeat: int = 1) -> tuple[str, bytes]:
    if carrier.n < SALT_SLOTS + HEADER_SLOTS:
        raise CarrierError("carrier smaller than a frame header")

    salt_bits = [carrier.get(carrier.n - SALT_SLOTS + i) & 1 for i in range(SALT_SLOTS)]
    salt = bits_to_bytes(salt_bits)
    keys = Keys(derive_master(password, salt))

    span = carrier.n - SALT_SLOTS
    order = positions(keys, salt, HEADER_SLOTS * repeat, span)
    header_bits = [carrier.get(s) & 1 for s in order]
    if repeat > 1:
        header_bits = repeat_decode(header_bits, repeat)
    header = bits_to_bytes(header_bits)

    if header[:8] != keys.magic():
        raise CarrierError("no MediaCipher frame found with this password")
    sealed_len = struct.unpack(">I", header[26:30])[0]
    need = (HEADER_OVERHEAD + sealed_len) * 8 * repeat
    if need > span:
        raise CarrierError("frame length exceeds carrier — corrupt or foreign payload")

    order = positions(keys, salt, need, span)
    body_bits = [carrier.get(s) & 1 for s in order]
    if repeat > 1:
        body_bits = repeat_decode(body_bits, repeat)
    frame = bits_to_bytes(body_bits)
    plain = decrypt(keys, frame[HEADER_OVERHEAD:HEADER_OVERHEAD + sealed_len])
    name, _, data = plain.partition(b"\x00")
    return name.decode("utf-8", "replace"), data
