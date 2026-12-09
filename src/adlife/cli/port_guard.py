"""Loopback port checks for the presentation start."""

from __future__ import annotations

import socket

from adlife.cli.errors import CommandError, ExitCode

_PROBE_TIMEOUT_SECONDS = 0.2
_FALLBACK_SPAN = 20


def loopback_port_is_taken(port: int) -> bool:
    """True when something on this computer already accepts connections on the port."""
    if port < 1 or port > 65535:
        raise ValueError("port must be between 1 and 65535")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(_PROBE_TIMEOUT_SECONDS)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def next_free_loopback_port(start: int) -> int | None:
    """The next free loopback port after start, within a short span."""
    for offset in range(1, _FALLBACK_SPAN + 1):
        candidate = start + offset
        if candidate > 65535:
            return None
        if not loopback_port_is_taken(candidate):
            return candidate
    return None


def presentation_guide_url(port: int) -> str:
    """The guided-page address for one loopback port."""
    if port < 1 or port > 65535:
        raise ValueError("port must be between 1 and 65535")
    return f"http://127.0.0.1:{port}/guide"

