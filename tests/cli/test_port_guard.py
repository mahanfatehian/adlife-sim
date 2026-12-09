"""The presentation start must say which port to use when 8765 is taken."""

from __future__ import annotations

import socket

import pytest

from adlife.cli.errors import CommandError, ExitCode
from adlife.cli.port_guard import (
    loopback_port_is_taken,
    next_free_loopback_port,
    presentation_guide_url,
    presentation_port_message,
    require_free_presentation_port,
)


def _bound_port() -> socket.socket:
    held = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    held.bind(("127.0.0.1", 0))
    held.listen(1)
    return held


def test_a_free_ephemeral_port_is_not_taken() -> None:
    held = _bound_port()
    port = held.getsockname()[1]
    held.close()
    assert loopback_port_is_taken(port) is False


def test_a_listening_port_is_taken() -> None:
    held = _bound_port()
    try:
        assert loopback_port_is_taken(held.getsockname()[1]) is True
    finally:
        held.close()


def test_the_fallback_skips_a_taken_neighbor(monkeypatch: pytest.MonkeyPatch) -> None:
    taken = {8765, 8766}

    def probe(port: int) -> bool:
        return port in taken

    monkeypatch.setattr("adlife.cli.port_guard.loopback_port_is_taken", probe)
    assert next_free_loopback_port(8765) == 8767


def test_the_guide_url_stays_on_loopback() -> None:
    assert presentation_guide_url(8765) == "http://127.0.0.1:8765/guide"
    with pytest.raises(ValueError):
        presentation_guide_url(0)


def test_an_exhausted_span_does_not_invent_a_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("adlife.cli.port_guard.next_free_loopback_port", lambda port: None)
    message = presentation_port_message(8765)
    assert "next 20 ports are taken" in message
    assert "http://" not in message


def test_the_taken_port_message_names_a_free_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("adlife.cli.port_guard.next_free_loopback_port", lambda port: 9000)
    message = presentation_port_message(8765)
    assert "port 8765 is already in use" in message
    assert "--port 9000" in message
    assert "http://127.0.0.1:9000/guide" in message


def test_the_catalog_detail_names_the_packaged_counts() -> None:
    from adlife.cli.port_guard import presentation_catalog_detail

    assert presentation_catalog_detail(7, 10, 12, ready=True) == (
        "7 towns, 10 products, 12 people"
    )
    assert "incomplete" in presentation_catalog_detail(1, 1, 1, ready=False)


def test_require_free_presentation_port_is_a_conflict() -> None:
    held = _bound_port()
    try:
        with pytest.raises(CommandError) as captured:
            require_free_presentation_port(held.getsockname()[1])
        assert captured.value.exit_code == ExitCode.CONFLICT
    finally:
        held.close()
