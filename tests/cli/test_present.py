"""``adlife present`` prints the blank-machine card before it starts the app."""

from __future__ import annotations

from pathlib import Path

from click.utils import strip_ansi
from typer.testing import CliRunner

from adlife.cli.app import app
from adlife.cli.presentation import PRESENTATION_URL


def test_present_card_names_the_clone_and_the_two_clicks() -> None:
    result = CliRunner().invoke(app, ["present", "--card-only"])
    output = strip_ansi(result.output)

    assert result.exit_code == 0
    assert "git clone https://github.com/mahanfatehian/adlife-sim.git" in output
    assert "uv sync" in output
    assert "uv run adlife present" in output
    assert PRESENTATION_URL in output
    assert "Practice answers" in output
    assert "Run simulation" in output


def test_present_starts_the_same_app_when_the_card_is_not_enough(
    tmp_path: Path, monkeypatch
) -> None:
    started: list[tuple[Path, int, bool]] = []

    def fake_start(*, workspace: Path, port: int, open_browser: bool) -> None:
        started.append((workspace, port, open_browser))

    monkeypatch.setattr("adlife.cli.commands.present.start_app", fake_start)
    result = CliRunner().invoke(
        app,
        ["present", "--no-open", "--port", "9000", "--workspace", str(tmp_path)],
    )

    assert result.exit_code == 0
    assert started == [(tmp_path, 9000, False)]
