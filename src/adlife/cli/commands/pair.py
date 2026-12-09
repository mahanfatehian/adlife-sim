"""Read two saved runs and print a presenter pair sheet. No simulation is started."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from adlife.city.pair_sheet import (
    DISCLOSURE_SENTENCES,
    PairRunFacts,
    choice_document,
    choice_lines,
    choose_presentation_pair,
    facts_from_summary,
    pair_sheet,
    sheet_document,
    sheet_lines,
)
from adlife.city.workbench_runs import (
    MAX_RUN_PAGE_LIMIT,
    WorkbenchRunRepository,
    WorkbenchRunSummary,
)
from adlife.city.workbench_workspace import (
    UnsafeWorkbenchWorkspace,
    prepare_workbench_workspace,
    verify_workbench_workspace,
)
from adlife.cli.errors import CommandError, ExitCode, command_boundary
from adlife.cli.output import emit_result
from adlife.core.ports.run_store import RunNotFound, UnsafeRunLocation, validate_run_id


def _repository(workspace: Path) -> WorkbenchRunRepository:
    if not isinstance(workspace, Path):
        raise CommandError("workspace path is invalid", ExitCode.INPUT_ERROR)
    if not workspace.exists() or not workspace.is_dir():
        raise CommandError("workbench workspace was not found", ExitCode.INPUT_ERROR)
    try:
        pinned = prepare_workbench_workspace(workspace)
        verify_workbench_workspace(pinned)
    except UnsafeWorkbenchWorkspace:
        raise CommandError(
            "workbench workspace is unsafe or unavailable",
            ExitCode.INPUT_ERROR,
        ) from None
    return WorkbenchRunRepository(pinned)


def _portable(run_id: str) -> str:
    try:
        return validate_run_id(run_id)
    except UnsafeRunLocation:
        raise CommandError("run identifier is not portable", ExitCode.INPUT_ERROR) from None


def _summary(repository: WorkbenchRunRepository, run_id: str) -> WorkbenchRunSummary:
    portable = _portable(run_id)
    try:
        return repository.verified_summary(portable)
    except RunNotFound:
        raise CommandError("saved run was not found", ExitCode.INPUT_ERROR) from None
    except UnsafeRunLocation:
        raise CommandError("run identifier is not portable", ExitCode.INPUT_ERROR) from None


def _facts(repository: WorkbenchRunRepository, run_id: str) -> PairRunFacts:
    try:
        return facts_from_summary(_summary(repository, run_id))
    except (TypeError, ValueError):
        raise CommandError(
            "saved run cannot be read as a presenter pair",
            ExitCode.INPUT_ERROR,
        ) from None


def _verified_runs(repository: WorkbenchRunRepository) -> tuple[PairRunFacts, ...]:
    collected: list[PairRunFacts] = []
    offset = 0
    while True:
        page = repository.list_runs(offset=offset, limit=MAX_RUN_PAGE_LIMIT)
        for summary in page.runs:
            try:
                collected.append(facts_from_summary(summary))
            except (TypeError, ValueError):
                continue
        if page.returned_count < page.limit or offset + page.returned_count >= page.verified_total:
            break
        offset += page.limit
    return tuple(collected)


def _emit(document: dict[str, object], lines: tuple[str, ...]) -> None:
    payload = dict(document)
    payload["_lines"] = list(lines)
    emit_result(payload)


def _require_pair_arguments(left: str | None, right: str | None, *, card: bool) -> None:
    if card and (left is not None or right is not None):
        raise CommandError(
            "the presentation card does not take run identifiers",
            ExitCode.INPUT_ERROR,
        )
    if not card and (left is None or right is None):
        raise CommandError(
            "name two saved runs, or pass --card",
            ExitCode.INPUT_ERROR,
        )


@command_boundary
def command(
    workspace: Annotated[
        Path,
        typer.Option("--workspace", help="Dedicated local directory of verified saved runs."),
    ],
    left: Annotated[
        str | None,
        typer.Argument(help="Left saved run. Practice answers need no API key."),
    ] = None,
    right: Annotated[
        str | None,
        typer.Argument(help="Right saved run. A difference is not a cause."),
    ] = None,
    card: Annotated[
        bool,
        typer.Option(
            "--card",
            help="Print the chosen presentation pair from saved runs. Does not start the server.",
        ),
    ] = False,
) -> None:
    """Show a read-only pair sheet for two saved runs, or the one card pair.

    The command loads verified summaries through the workbench run repository. It
    does not start a simulation, does not write a new run, and does not call an AI
    provider. A refused pair still exits 0 and prints the disclosures plus the
    reason codes. It does not print a subtracted count.
    """

    _require_pair_arguments(left, right, card=card)
    repository = _repository(workspace)
    if card:
        choice = choose_presentation_pair(_verified_runs(repository))
        _emit(choice_document(choice), choice_lines(choice))
        return
    assert left is not None and right is not None
    sheet = pair_sheet(_facts(repository, left), _facts(repository, right))
    lines = sheet_lines(sheet)
    for sentence in DISCLOSURE_SENTENCES:
        if sentence not in lines:
            raise CommandError("presenter pair disclosures were not printed", ExitCode.UNEXPECTED)
    _emit(sheet_document(sheet), lines)


__all__ = ["command"]
