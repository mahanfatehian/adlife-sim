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


def presentation_port_message(port: int) -> str:
    """Tell the operator the exact command when the chosen port is already taken."""
    fallback = next_free_loopback_port(port)
    if fallback is None:
        return (
            f"port {port} is already in use, and the next {_FALLBACK_SPAN} ports are taken too. "
            "Pick another port with --port."
        )
    return (
        f"port {port} is already in use. "
        f"Start again with --port {fallback} and open {presentation_guide_url(fallback)}."
    )


def presentation_catalog_detail(towns: int, products: int, people: int, *, ready: bool) -> str:
    """The doctor line for the packaged presentation choices."""
    if not ready:
        return "packaged presentation choices are incomplete"
    return f"{towns} towns, {products} products, {people} people"


def require_free_presentation_port(port: int) -> None:
    """Refuse to start the guided app when the port is already taken."""
    if loopback_port_is_taken(port):
        raise CommandError(presentation_port_message(port), ExitCode.CONFLICT)
