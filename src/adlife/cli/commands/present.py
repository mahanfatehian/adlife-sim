"""``adlife present``: print the blank-machine card, then start the guided app."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from adlife.cli.commands.guided_app import command as start_app
from adlife.cli.errors import command_boundary
from adlife.cli.output import info
from adlife.cli.port_guard import require_free_presentation_port
from adlife.cli.presentation import card_lines


@command_boundary
def command(
    workspace: Annotated[
        Path,
        typer.Option("--workspace", help="Local directory for saved runs and settings."),
    ] = Path("adlife-workspace"),
    port: Annotated[int, typer.Option("--port", min=1, max=65535)] = 8765,
    open_browser: Annotated[bool, typer.Option("--open/--no-open")] = True,
    card_only: Annotated[
        bool,
        typer.Option(
            "--card-only",
            help="Print the presentation card and do not start the server.",
        ),
    ] = False,
) -> None:
    """Print the blank-machine card, then start the app on Practice-answer defaults."""
    for line in card_lines():
        info(line)
    if card_only:
        return
    require_free_presentation_port(port)
    start_app(workspace=workspace, port=port, open_browser=open_browser)
