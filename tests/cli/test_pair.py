"""``adlife pair`` reads verified saved runs and does not start a simulation."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from adlife.city.pair_sheet import DISCLOSURE_SENTENCES, PairRunFacts
from adlife.city.workbench_workspace import prepare_workbench_workspace
from adlife.cli.app import app
from adlife.cli.commands import pair as pair_command


def _workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    prepare_workbench_workspace(root)
    return root


def test_a_missing_run_exits_2(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        app,
        ["pair", "--workspace", str(_workspace(tmp_path)), "missing-run", "other-run"],
    )
    assert result.exit_code == 2
    assert "saved run was not found" in result.output


def test_an_unsafe_run_id_exits_2_without_echoing_it(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        app,
        ["pair", "--workspace", str(_workspace(tmp_path)), "../Not-A-Run", "left-rules"],
    )
    assert result.exit_code == 2
    assert "not portable" in result.output
    assert "Not-A-Run" not in result.output


def _facts(**overrides: object) -> PairRunFacts:
    values: dict[str, object] = {
        "run_id": "left-rules",
        "city_id": "fictional-grid-v2",
        "scenario_id": "guided-device",
        "seed": "7",
        "days": 3,
        "agent_count": 8,
        "run_schema_version": 10,
        "cognition_mode": "rules",
        "opportunity_count": 10,
        "impression_count": 8,
        "noticed_count": 4,
        "response_count": 2,
    }
    values.update(overrides)
    return PairRunFacts(**values)  # type: ignore[arg-type]


def test_a_refused_pair_exits_0_and_does_not_print_a_delta(
    tmp_path: Path, monkeypatch: object
) -> None:
    saved = {
        "left-rules": _facts(run_id="left-rules", cognition_mode="rules", opportunity_count=10),
        "right-local": _facts(
            run_id="right-local",
            cognition_mode="local",
            city_id="fictional-old-town-v2",
            opportunity_count=40,
        ),
    }
    monkeypatch.setattr(  # type: ignore[attr-defined]
        pair_command,
        "_facts",
        lambda repository, run_id: saved[run_id],
    )
    result = CliRunner().invoke(
        app,
        ["pair", "--workspace", str(_workspace(tmp_path)), "left-rules", "right-local"],
    )
    assert result.exit_code == 0
    assert "city" in result.output
    for sentence in DISCLOSURE_SENTENCES:
        assert sentence in result.output
    assert "right minus left" not in result.output
    assert "30" not in result.output
    machine = CliRunner().invoke(
        app,
        [
            "--format",
            "json",
            "pair",
            "--workspace",
            str(_workspace(tmp_path)),
            "left-rules",
            "right-local",
        ],
    )
    assert machine.exit_code == 0
    document = json.loads(machine.stdout)
    assert document["comparable"] is False
    assert document["deltas"] is None
    assert document["reasons"] == ["city"]
    assert "30" not in json.dumps(document["deltas"])


def test_a_comparable_pair_prints_right_minus_left(tmp_path: Path, monkeypatch: object) -> None:
    saved = {
        "left-rules": _facts(run_id="left-rules", cognition_mode="rules", noticed_count=4),
        "right-local": _facts(run_id="right-local", cognition_mode="local", noticed_count=9),
    }
    monkeypatch.setattr(  # type: ignore[attr-defined]
        pair_command,
        "_facts",
        lambda repository, run_id: saved[run_id],
    )
    result = CliRunner().invoke(
        app,
        ["pair", "--workspace", str(_workspace(tmp_path)), "left-rules", "right-local"],
    )
    assert result.exit_code == 0
    assert "Noticed count: 5" in result.output
    assert "This number is right minus left." in result.output
    assert "A higher notice count is not a better ad." in result.output
    for sentence in DISCLOSURE_SENTENCES:
        assert sentence in result.output


def test_the_card_prints_the_chosen_pair_and_does_not_start_a_server(
    tmp_path: Path, monkeypatch: object
) -> None:
    calls = {"listed": 0}

    def listed(repository: object) -> tuple[PairRunFacts, ...]:
        calls["listed"] += 1
        return (
            _facts(run_id="rules-card", cognition_mode="rules", noticed_count=4),
            _facts(run_id="local-card", cognition_mode="local", noticed_count=6),
        )

    monkeypatch.setattr(pair_command, "_verified_runs", listed)  # type: ignore[attr-defined]
    result = CliRunner().invoke(app, ["pair", "--workspace", str(_workspace(tmp_path)), "--card"])
    assert result.exit_code == 0
    assert calls["listed"] == 1
    assert "rules-card" in result.output
    assert "local-card" in result.output
    assert "Noticed count: 2" in result.output


def test_the_card_says_when_no_comparable_pair_is_saved(
    tmp_path: Path, monkeypatch: object
) -> None:
    monkeypatch.setattr(pair_command, "_verified_runs", lambda repository: ())  # type: ignore[attr-defined]
    result = CliRunner().invoke(app, ["pair", "--workspace", str(_workspace(tmp_path)), "--card"])
    assert result.exit_code == 0
    assert "No comparable pair is saved." in result.output
    for sentence in DISCLOSURE_SENTENCES:
        assert sentence in result.output
