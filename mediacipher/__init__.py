"""MediaCipher: hide encrypted messages in ordinary media files.

Every claim in ``docs/RESEARCH.md`` that can be measured on a laptop is measured
by ``mediacipher.experiments``; run ``python3 -m mediacipher bench``.
"""

from .cli import VERSION

__all__ = ["VERSION"]
