"""Presenter pair sheet: comparable deltas, refusals, the chooser, and escaped HTML."""

from __future__ import annotations

from pathlib import Path

import pytest

from adlife.city.pair_sheet import (
    DISCLOSURE_SENTENCES,
    MAX_SKIPPED_PAIRS,
    PAIR_SCHEMA_VERSION,
    REASON_CODES,
    REASON_SENTENCES,
    PairRunFacts,
    choose_presentation_pair,
    facts_from_summary,
    pair_sheet,
    sheet_document,
    sheet_lines,
)
from adlife.reporting.pair_html import render_pair_html

PACKAGE = Path(__file__).resolve().parents[3] / "src" / "adlife"


def facts(**overrides: object) -> PairRunFacts:
    values: dict[str, object] = {
        "run_id": "left-rules",
        "city_id": "fictional-grid-v2",
        "scenario_id": "guided-device",
        "seed": "7",
        "days": 3,
        "agent_count": 8,
        "run_schema_version": PAIR_SCHEMA_VERSION,
        "cognition_mode": "rules",
        "opportunity_count": 10,
        "impression_count": 8,
        "noticed_count": 4,
        "response_count": 2,
    }
    values.update(overrides)
    return PairRunFacts(**values)  # type: ignore[arg-type]


def right(**overrides: object) -> PairRunFacts:
    values: dict[str, object] = {
        "run_id": "right-local",
        "cognition_mode": "local",
        "opportunity_count": 15,
        "impression_count": 9,
        "noticed_count": 6,
        "response_count": 1,
    }
    values.update(overrides)
    return facts(**values)


def test_rules_versus_local_stores_right_minus_left() -> None:
    sheet = pair_sheet(facts(), right())
    assert sheet.comparable is True
    assert sheet.reasons == ()
    assert sheet.deltas is not None
    assert sheet.deltas.opportunity_count == 5
    assert sheet.deltas.impression_count == 1
    assert sheet.deltas.noticed_count == 2
    assert sheet.deltas.response_count == -1
    assert all(type(value) is int for _name, value in sheet.deltas.as_pairs())


def test_disclosures_are_present_on_a_comparable_sheet_and_a_refusal() -> None:
    comparable = pair_sheet(facts(), right())
    refused = pair_sheet(facts(), right(city_id="fictional-old-town-v2"))
    for sheet in (comparable, refused):
        assert sheet.disclosures == DISCLOSURE_SENTENCES
        rendered = "\n".join(sheet_lines(sheet))
        for sentence in DISCLOSURE_SENTENCES:
            assert sentence in rendered


def test_a_mismatched_city_has_no_delta_numbers() -> None:
    sheet = pair_sheet(facts(), right(city_id="fictional-old-town-v2"))
    assert sheet.comparable is False
    assert sheet.deltas is None
    assert sheet.reasons == ("city",)
    rendered = "\n".join(sheet_lines(sheet))
    assert "Opportunity count" not in rendered
    assert "right minus left" not in rendered
    assert "city" in rendered
    assert REASON_SENTENCES["city"] in rendered
    assert sheet_document(sheet)["deltas"] is None


def test_the_same_run_is_refused() -> None:
    sheet = pair_sheet(facts(), facts(cognition_mode="local"))
    assert sheet.deltas is None
    assert "same-run" in sheet.reasons
    assert "same-run" in "\n".join(sheet_lines(sheet))


def test_the_same_mode_is_refused() -> None:
    sheet = pair_sheet(facts(), right(cognition_mode="rules"))
    assert sheet.deltas is None
    assert sheet.reasons == ("same-mode",)
    assert "same-mode" in "\n".join(sheet_lines(sheet))
    assert "5" not in "\n".join(sheet_lines(sheet))


@pytest.mark.parametrize(
    ("overrides", "code"),
    [
        ({"run_schema_version": 9}, "schema"),
        ({"city_id": "fictional-harbor-loop-v2"}, "city"),
        ({"scenario_id": "guided-tea"}, "scenario"),
        ({"scenario_id": None}, "scenario"),
        ({"seed": "8"}, "seed"),
        ({"days": 4}, "days"),
        ({"agent_count": 9}, "people"),
        ({"run_id": "left-rules"}, "same-run"),
        ({"cognition_mode": "rules"}, "same-mode"),
    ],
)
def test_each_refusal_code_suppresses_deltas(overrides: dict[str, object], code: str) -> None:
    sheet = pair_sheet(facts(), right(**overrides))
    assert sheet.deltas is None
    assert code in sheet.reasons
    assert sheet.reasons == tuple(item for item in REASON_CODES if item in sheet.reasons)
    assert code in "\n".join(sheet_lines(sheet))
    assert REASON_SENTENCES[code] in "\n".join(sheet_lines(sheet))
    document = sheet_document(sheet)
    assert document["deltas"] is None
    assert code in document["reasons"]


def test_several_mismatches_keep_the_stable_code_order() -> None:
    sheet = pair_sheet(
        facts(),
        facts(
            city_id="fictional-campus-ring-v2",
            seed="3",
            days=1,
            run_schema_version=8,
        ),
    )
    assert sheet.reasons == ("schema", "city", "seed", "days", "same-run", "same-mode")
    assert sheet.deltas is None


def test_facts_from_summary_reads_the_public_counts() -> None:
    summary = {
        "run_id": "saved-mock",
        "city_id": "fictional-market-square-v2",
        "scenario_id": "guided-tram",
        "seed": "11",
        "days": 2,
        "agent_count": 6,
        "run_schema_version": 10,
        "cognition_mode": "mock",
        "opportunity_count": 3,
        "impression_count": 2,
        "noticed_count": 1,
        "response_count": 0,
        "events": "must-not-be-required",
    }
    copied = facts_from_summary(summary)
    assert copied.run_id == "saved-mock"
    assert copied.scenario_id == "guided-tram"
    assert copied.response_count == 0
    assert copied.cognition_mode == "mock"


def test_chooser_prefers_rules_on_the_left_and_local_on_the_right() -> None:
    swapped = (
        facts(run_id="local-first", cognition_mode="local"),
        facts(run_id="rules-second", cognition_mode="rules"),
    )
    choice = choose_presentation_pair(swapped)
    assert choice.choice is not None
    assert choice.choice.left.run_id == "rules-second"
    assert choice.choice.right.run_id == "local-first"
    assert choice.choice.deltas is not None


def test_chooser_breaks_ties_by_run_identifier() -> None:
    runs = (
        facts(run_id="rules-b", cognition_mode="rules"),
        facts(run_id="local-b", cognition_mode="local"),
        facts(run_id="rules-a", cognition_mode="mock"),
        facts(run_id="local-a", cognition_mode="remote"),
    )
    choice = choose_presentation_pair(runs)
    assert choice.choice is not None
    assert (choice.choice.left.run_id, choice.choice.right.run_id) == ("rules-a", "local-a")


def test_chooser_returns_none_when_no_practice_model_pair_matches() -> None:
    choice = choose_presentation_pair(
        (
            facts(run_id="rules-one", cognition_mode="rules"),
            facts(run_id="rules-two", cognition_mode="mock"),
        )
    )
    assert choice.choice is None
    assert choice.skipped == ()


def test_chooser_caps_the_skipped_list_at_twelve_pairs() -> None:
    runs = tuple(
        facts(run_id=f"older-{index:02d}", run_schema_version=9, cognition_mode="rules")
        for index in range(5)
    )
    choice = choose_presentation_pair(runs)
    assert choice.choice is None
    assert len(choice.skipped) == MAX_SKIPPED_PAIRS
    assert choice.omitted_count == (5 * 4) - MAX_SKIPPED_PAIRS
    assert all("schema" in item.reasons for item in choice.skipped)
    assert [item.left_run_id for item in choice.skipped] == sorted(
        item.left_run_id for item in choice.skipped
    )


def test_html_escapes_a_script_marker_and_states_deltas_only_when_comparable() -> None:
    sheet = pair_sheet(facts(), right())
    object.__setattr__(sheet.left, "scenario_id", "guided-<script>")
    object.__setattr__(sheet.left, "run_id", "run-<script>")
    document = render_pair_html(sheet).text()
    assert "<script>" not in document
    assert "&lt;script&gt;" in document
    assert "http://" not in document and "https://" not in document
    assert "onclick=" not in document and "onerror=" not in document
    assert "Opportunity count: 5" in document
    assert "This number is right minus left." in document
    assert "A higher notice count is not a better ad." in document
    for sentence in DISCLOSURE_SENTENCES:
        assert sentence in document

    refused_sheet = pair_sheet(facts(), right(city_id="fictional-river-junction-v2"))
    refused = render_pair_html(refused_sheet).text()
    assert "Opportunity count" not in refused
    assert "<code>city</code>" in refused
    assert "Opportunity count: 5" not in refused
    for sentence in DISCLOSURE_SENTENCES:
        assert sentence in refused


def test_the_start_page_script_names_tea_and_tram() -> None:
    source = (PACKAGE / "city" / "static" / "guide" / "guide-start.js").read_text(encoding="utf-8")
    assert "tea" in source and "tram" in source
    assert "fictional-lantern-tea-v1" in source
    assert "fictional-night-tram-v1" in source
    assert "guided-(device|coffee|meal|delivery|bike|books|fitness|music|tea|tram)" in source
