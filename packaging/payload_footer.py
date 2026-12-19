"""Append a zip to an installer executable and find it again.

The last 24 bytes are: zip offset (uint64 LE), zip length (uint64 LE), magic ADLIFE01.
"""

from __future__ import annotations

import struct
from pathlib import Path

MAGIC = b"ADLIFE01"
FOOTER = struct.Struct("<QQ8s")


def append_payload(installer: Path, payload_zip: Path, destination: Path) -> None:
    blob = installer.read_bytes()
    payload = payload_zip.read_bytes()
    offset = len(blob)
    destination.write_bytes(blob + payload + FOOTER.pack(offset, len(payload), MAGIC))


def read_footer(blob: bytes) -> tuple[int, int]:
    if len(blob) < FOOTER.size:
        raise ValueError("installer is too small to carry a payload")
    offset, length, magic = FOOTER.unpack_from(blob, len(blob) - FOOTER.size)
    if magic != MAGIC:
        raise ValueError("installer has no AdLife payload")
    end = offset + length
    if offset < 0 or length <= 0 or end > len(blob) - FOOTER.size:
        raise ValueError("installer payload footer is corrupt")
    if blob[offset : offset + 2] != b"PK":
        raise ValueError("installer payload is not a zip")
    return offset, length
