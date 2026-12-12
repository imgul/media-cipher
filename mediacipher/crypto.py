"""Key derivation, authenticated encryption and keyed framing.

Design rules (these are deliberate, see docs/RESEARCH.md §Crypto layer):

* The payload is always encrypted *before* it is embedded. Steganography hides
  the existence of a message; encryption hides its content. Neither substitutes
  for the other. A keyless extractor should recover noise, not plaintext.
* The on-disk marker is *keyed* (``HMAC(k_frame, "mediacipher-v1")``). A public
  magic such as ``b"MCIP"`` is itself a detection signature, so the frame does
  not carry one.
* Keys come from a password via PBKDF2-HMAC-SHA256 (600k iterations) and are
  then split per use with HKDF-SHA256. A raw password is never used as a key.
* AEAD: AES-256-GCM when ``cryptography`` is installed, otherwise a
  stdlib-only encrypt-then-MAC construction (HMAC-SHA256 counter keystream +
  HMAC-SHA256 tag). Both give confidentiality + integrity; the stdlib one is
  slower but has no dependency and no install script.

This module has no third-party imports.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import struct

MAGIC_LABEL = b"mediacipher-v1"
PBKDF2_ITERATIONS = 600_000
SALT_LEN = 16
NONCE_LEN = 16
TAG_LEN = 32
HEADER_OVERHEAD = 8 + 1 + 1 + SALT_LEN + 4  # magic + version + method + salt + sealed_len
AESGCM_TAG_LEN = 16

# The frame size depends on which AEAD backend is in use, so it is computed,
# never assumed: AES-GCM carries a 16-byte tag, the stdlib construction a 32-byte
# HMAC tag. Sizing a buffer from the wrong constant silently truncates a frame.
def _aesgcm():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        return AESGCM
    except Exception:
        return None


def tag_len() -> int:
    return AESGCM_TAG_LEN if _aesgcm() is not None else TAG_LEN


def frame_fixed_overhead() -> int:
    """Header + name separator + nonce + scheme byte + tag."""
    return HEADER_OVERHEAD + 1 + NONCE_LEN + 1 + tag_len()


FRAME_FIXED_OVERHEAD = HEADER_OVERHEAD + 1 + NONCE_LEN + 1 + TAG_LEN  # conservative upper bound


def _hmac(key: bytes, msg: bytes) -> bytes:
    return hmac.new(key, msg, hashlib.sha256).digest()


def keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    """HMAC-SHA256 in counter mode. Deterministic given (key, nonce)."""
    out = bytearray()
    counter = 0
    while len(out) < length:
        out += _hmac(key, nonce + struct.pack(">I", counter))
        counter += 1
    return bytes(out[:length])


def hkdf(secret: bytes, info: bytes, length: int = 32, salt: bytes = b"") -> bytes:
    """HKDF-SHA256 (RFC 5869), extract then expand."""
    prk = _hmac(salt or b"\x00" * 32, secret)
    out, block = b"", b""
    counter = 1
    while len(out) < length:
        block = _hmac(prk, block + info + bytes([counter]))
        out += block
        counter += 1
    return out[:length]


def derive_master(password: str | bytes, salt: bytes) -> bytes:
    if isinstance(password, str):
        password = password.encode("utf-8")
    return hashlib.pbkdf2_hmac("sha256", password, salt, PBKDF2_ITERATIONS, dklen=32)


class Keys:
    """Per-message key material, split from one master secret."""

    def __init__(self, master: bytes):
        self._master = master
        self.frame = hkdf(master, b"frame-id")
        self.cipher = hkdf(master, b"content-cipher")
        self.mac = hkdf(master, b"content-mac")
        self.prng = hkdf(master, b"embedding-position")

    def magic(self) -> bytes:
        """Keyed 8-byte marker. Unforgeable without the password."""
        return _hmac(self.frame, MAGIC_LABEL)[:8]

    def prng_stream(self, nonce: bytes, length: int) -> bytes:
        """Keyed keystream, used to derive embedding positions and permutations."""
        return keystream(self.prng, nonce, length)


def _stream_xor(key: bytes, nonce: bytes, data: bytes) -> bytes:
    ks = keystream(key, nonce, len(data))
    return bytes(a ^ b for a, b in zip(data, ks))


def _stdlib_aead_encrypt(key: bytes, mac_key: bytes, nonce: bytes, plaintext: bytes) -> bytes:
    ct = _stream_xor(key, nonce, plaintext)
    return ct + _hmac(mac_key, nonce + ct)


def _stdlib_aead_decrypt(key: bytes, mac_key: bytes, nonce: bytes, blob: bytes) -> bytes:
    if len(blob) < TAG_LEN:
        raise ValueError("ciphertext too short")
    ct, tag = blob[:-TAG_LEN], blob[-TAG_LEN:]
    expected = _hmac(mac_key, nonce + ct)
    if not hmac.compare_digest(tag, expected):
        raise ValueError("authentication tag mismatch — wrong password or corrupted payload")
    return _stream_xor(key, nonce, ct)


def encrypt(keys: Keys, plaintext: bytes) -> bytes:
    nonce = os.urandom(NONCE_LEN)
    aes = _aesgcm()
    if aes is not None:
        ct = aes(keys.cipher).encrypt(nonce, plaintext, b"mediacipher")
        return nonce + b"\x01" + ct
    return nonce + b"\x00" + _stdlib_aead_encrypt(keys.cipher, keys.mac, nonce, plaintext)


def decrypt(keys: Keys, blob: bytes) -> bytes:
    if len(blob) < NONCE_LEN + 1:
        raise ValueError("sealed payload too short")
    nonce, scheme, body = blob[:NONCE_LEN], blob[NONCE_LEN], blob[NONCE_LEN + 1:]
    if scheme == 1:
        aes = _aesgcm()
        if aes is None:
            raise ValueError("payload was encrypted with AES-GCM but cryptography is not installed")
        return aes(keys.cipher).decrypt(nonce, body, b"mediacipher")
    return _stdlib_aead_decrypt(keys.cipher, keys.mac, nonce, body)


# ---------------------------------------------------------------- framing ----
#
# frame := magic(8) | method(1) | flags(1) | salt(16) | sealed_len(4) | sealed
#
# `magic` depends on the password, so a frame is invisible to an adversary who
# does not have it: the bytes they would scan for do not exist as a constant.

FRAME_VERSION = 1


def build_frame(password: str | bytes, method: int, payload_name: str, data: bytes,
                salt: bytes | None = None) -> tuple[bytes, Keys, bytes]:
    salt = salt or os.urandom(SALT_LEN)
    keys = Keys(derive_master(password, salt))
    sealed = encrypt(keys, payload_name.encode("utf-8") + b"\x00" + data)
    frame = (
        keys.magic()
        + bytes([FRAME_VERSION, method])
        + salt
        + struct.pack(">I", len(sealed))
        + sealed
    )
    return frame, keys, salt


def frame_size(payload_len: int, name_len: int = 8) -> int:
    """Exact total frame bytes for this backend, payload length and name length."""
    return frame_fixed_overhead() + name_len + payload_len
