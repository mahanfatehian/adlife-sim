from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging"))

from launchers import unix_launcher, windows_launcher
from payload_footer import MAGIC, append_payload, read_footer


def test_windows_launcher_uses_the_bundled_interpreter() -> None:
    text = windows_launcher()
    assert "python\\python.exe" in text
    assert "site-packages" in text
    assert "adlife.cli.app" in text
    assert "sys.argv[0] = 'adlife'" in text


def test_unix_launcher_uses_the_bundled_interpreter() -> None:
    text = unix_launcher()
    assert "python/bin/python3" in text
    assert text.startswith("#!/bin/sh\n")


def test_payload_footer_round_trip(tmp_path: Path) -> None:
    installer = tmp_path / "setup.exe"
    payload = tmp_path / "payload.zip"
    installer.write_bytes(b"MZ-fake-installer")
    payload.write_bytes(b"PK\x03\x04fake-zip")
    destination = tmp_path / "AdLife-Setup.exe"
    append_payload(installer, payload, destination)
    blob = destination.read_bytes()
    offset, length = read_footer(blob)
    assert blob[offset : offset + length] == payload.read_bytes()
    assert blob.endswith(MAGIC)
