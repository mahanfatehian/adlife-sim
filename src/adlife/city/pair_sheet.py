"""A read-only presenter sheet for two already saved runs.

The sheet reads public counts from a verified summary. It does not open an event
log, does not re-run a simulation, and does not call a provider. People, towns,
and products stay fictional. A difference is not a cause, not sales, and not a
launch.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

PAIR_SCHEMA_VERSION: Final = 10
PAIR_SHEET_SCHEMA_VERSION: Final = 1
COUNT_FIELDS: Final = (
    "opportunity_count",
    "impression_count",
    "noticed_count",
    "response_count",
)
REASON_CODES: Final = (
    "schema",
    "city",
    "scenario",
    "seed",
    "days",
    "people",
    "same-run",
    "same-mode",
)
DISCLOSURE_SENTENCES: Final = (
    "This is a fictional simulator. It is not a launch.",
    "Counts are not sales and not observed behavior.",
    "A difference is not a cause.",
)
COUNT_LABELS: Final = {
    "opportunity_count": "Opportunity count",
    "impression_count": "Impression count",
    "noticed_count": "Noticed count",
    "response_count": "Response count",
}
REASON_SENTENCES: Final[Mapping[str, str]] = {
    "schema": (
        "These saved runs do not both use the current saved format, so their counts "
        "are not subtracted."
    ),
    "city": (
        "These saved runs used different fictional towns, so their counts are not subtracted."
    ),
    "scenario": (
        "These saved runs used different fictional products, so their counts are not subtracted."
    ),
    "seed": "These saved runs used different seeds, so their counts are not subtracted.",
    "days": (
        "These saved runs lasted a different number of days, so their counts are not subtracted."
    ),
    "people": (
        "These saved runs used a different number of fictional people, so their counts "
        "are not subtracted."
    ),
    "same-run": "These names are the same saved run, so there is nothing to subtract.",
    "same-mode": (
        "These saved runs used the same cognition mode, so a presenter pair is not shown."
    ),
}
DELTA_LIMIT_SENTENCE: Final = "A higher notice count is not a better ad."
DELTA_DIRECTION_SENTENCE: Final = "This number is right minus left."
PRACTICE_MODES: Final = frozenset({"rules", "mock"})
PROVIDER_MODES: Final = frozenset({"local", "remote"})
MAX_SKIPPED_PAIRS: Final = 12
NO_PRESENTATION_PAIR: Final = "No comparable pair is saved."
_RUN_ID: Final = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
_CITY_ID: Final = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
_SEED: Final = re.compile(r"^(?:0|[1-9][0-9]{0,18})$")
_MODES: Final = frozenset({"rules", "mock", "local", "remote"})
_MAX_COUNT: Final = 520_800


def _exact_text(value: object, *, label: str) -> str:
    if type(value) is not str or not value:
        raise ValueError(f"{label} must be text")
    return value


def _exact_int(value: object, *, label: str, lower: int, upper: int) -> int:
    if type(value) is not int or isinstance(value, bool) or not lower <= value <= upper:
        raise ValueError(f"{label} is outside the presenter pair range")
    return value


@dataclass(frozen=True, slots=True)
class PairRunFacts:
    """Public facts copied from one verified run summary.

    Counts are simulator bookkeeping. They are not sales and not observed behavior.
    """

    run_id: str
    city_id: str
    scenario_id: str | None
    seed: str
    days: int
    agent_count: int
    run_schema_version: int
    cognition_mode: str | None
    opportunity_count: int
    impression_count: int
    noticed_count: int
    response_count: int

    def __post_init__(self) -> None:
        run_id = _exact_text(self.run_id, label="run_id")
        city_id = _exact_text(self.city_id, label="city_id")
        if _RUN_ID.fullmatch(run_id) is None or _CITY_ID.fullmatch(city_id) is None:
            raise ValueError("run or city identifier is not portable")
        if self.scenario_id is not None:
            scenario_id = _exact_text(self.scenario_id, label="scenario_id")
            if _CITY_ID.fullmatch(scenario_id) is None:
                raise ValueError("scenario identifier is not portable")
            object.__setattr__(self, "scenario_id", scenario_id)
        seed = _exact_text(self.seed, label="seed")
        if _SEED.fullmatch(seed) is None:
            raise ValueError("seed is not a presenter-pair seed")
        if self.cognition_mode is not None and self.cognition_mode not in _MODES:
            raise ValueError("cognition mode is not a presenter-pair mode")
        object.__setattr__(self, "run_id", run_id)
        object.__setattr__(self, "city_id", city_id)
        object.__setattr__(self, "seed", seed)
        object.__setattr__(
            self,
            "days",
            _exact_int(self.days, label="days", lower=1, upper=7),
        )
        object.__setattr__(
            self,
            "agent_count",
            _exact_int(self.agent_count, label="agent_count", lower=1, upper=30),
        )
        object.__setattr__(
            self,
            "run_schema_version",
            _exact_int(self.run_schema_version, label="run_schema_version", lower=1, upper=10),
        )
        for name in COUNT_FIELDS:
            object.__setattr__(
                self,
                name,
                _exact_int(getattr(self, name), label=name, lower=0, upper=_MAX_COUNT),
            )

    def count(self, name: str) -> int:
        if name not in COUNT_FIELDS:
            raise ValueError("unknown presenter-pair count")
        value = getattr(self, name)
        if type(value) is not int:
            raise ValueError("presenter-pair count is not an integer")
        return value

    def as_document(self) -> dict[str, object]:
        return {
            "run_id": self.run_id,
            "city_id": self.city_id,
            "scenario_id": self.scenario_id,
            "seed": self.seed,
            "days": self.days,
            "agent_count": self.agent_count,
            "run_schema_version": self.run_schema_version,
            "cognition_mode": self.cognition_mode,
            "opportunity_count": self.opportunity_count,
            "impression_count": self.impression_count,
            "noticed_count": self.noticed_count,
            "response_count": self.response_count,
        }


@dataclass(frozen=True, slots=True)
class PairDeltas:
    """Right minus left for the four public counts. Each value is an int."""

    opportunity_count: int
    impression_count: int
    noticed_count: int
    response_count: int

    def __post_init__(self) -> None:
        for name in COUNT_FIELDS:
            object.__setattr__(
                self,
                name,
                _exact_int(getattr(self, name), label=name, lower=-_MAX_COUNT, upper=_MAX_COUNT),
            )

    def as_pairs(self) -> tuple[tuple[str, int], ...]:
        return tuple((name, self.count(name)) for name in COUNT_FIELDS)

    def count(self, name: str) -> int:
        if name not in COUNT_FIELDS:
            raise ValueError("unknown presenter-pair delta")
        value = getattr(self, name)
        if type(value) is not int:
            raise ValueError("presenter-pair delta is not an integer")
        return value

    def as_document(self) -> dict[str, int]:
        return {name: self.count(name) for name in COUNT_FIELDS}


@dataclass(frozen=True, slots=True)
class PairSheet:
    """One presenter sheet. ``deltas`` is None unless the pair is comparable."""

    left: PairRunFacts
    right: PairRunFacts
    comparable: bool
    deltas: PairDeltas | None
    reasons: tuple[str, ...]
    disclosures: tuple[str, ...] = DISCLOSURE_SENTENCES

    def __post_init__(self) -> None:
        if not isinstance(self.left, PairRunFacts) or not isinstance(self.right, PairRunFacts):
            raise TypeError("a presenter pair needs two saved-run fact records")
        if self.disclosures != DISCLOSURE_SENTENCES:
            raise ValueError("presenter pair disclosures are fixed")
        if self.comparable:
            if self.reasons or not isinstance(self.deltas, PairDeltas):
                raise ValueError("a comparable pair has deltas and no refusal reasons")
            return
        if self.deltas is not None or not self.reasons:
            raise ValueError("a refused pair has reasons and no deltas")
        if self.reasons != tuple(code for code in REASON_CODES if code in self.reasons):
            raise ValueError("refusal reasons must use the stable code order")
        unknown = [code for code in self.reasons if code not in REASON_CODES]
        if unknown:
            raise ValueError("refusal reason is not a presenter-pair code")

    @property
    def reason_sentences(self) -> tuple[str, ...]:
        return tuple(REASON_SENTENCES[code] for code in self.reasons)


def _read(summary: object, name: str) -> object:
    if isinstance(summary, Mapping):
        if name not in summary:
            raise ValueError(f"saved run summary is missing {name}")
        return summary[name]
    if not hasattr(summary, name):
        raise ValueError(f"saved run summary is missing {name}")
    return getattr(summary, name)


def facts_from_summary(summary: object) -> PairRunFacts:
    """Copy one ``WorkbenchRunSummary`` into presenter facts.

    The summary is already the public, path-free view. This function does not
    open ``events.jsonl`` and does not re-verify the artifact.
    """

    if summary is None or type(summary) is type:
        raise TypeError("saved run summary is required")
    scenario_id = _read(summary, "scenario_id")
    mode = _read(summary, "cognition_mode")
    return PairRunFacts(
        run_id=str(_read(summary, "run_id")),
        city_id=str(_read(summary, "city_id")),
        scenario_id=None if scenario_id is None else str(scenario_id),
        seed=str(_read(summary, "seed")),
        days=int(_read(summary, "days")),
        agent_count=int(_read(summary, "agent_count")),
        run_schema_version=int(_read(summary, "run_schema_version")),
        cognition_mode=None if mode is None else str(mode),
        opportunity_count=int(_read(summary, "opportunity_count")),
        impression_count=int(_read(summary, "impression_count")),
        noticed_count=int(_read(summary, "noticed_count")),
        response_count=int(_read(summary, "response_count")),
    )


def refusal_reasons(left: PairRunFacts, right: PairRunFacts) -> tuple[str, ...]:
    """Stable reason codes for a pair that must not print a numeric delta."""

    if not isinstance(left, PairRunFacts) or not isinstance(right, PairRunFacts):
        raise TypeError("refusal checks need two saved-run fact records")
    reasons: list[str] = []
    if (
        left.run_schema_version != PAIR_SCHEMA_VERSION
        or right.run_schema_version != PAIR_SCHEMA_VERSION
    ):
        reasons.append("schema")
    if left.city_id != right.city_id:
        reasons.append("city")
    if left.scenario_id != right.scenario_id:
        reasons.append("scenario")
    if left.seed != right.seed:
        reasons.append("seed")
    if left.days != right.days:
        reasons.append("days")
    if left.agent_count != right.agent_count:
        reasons.append("people")
    if left.run_id == right.run_id:
        reasons.append("same-run")
    if left.cognition_mode == right.cognition_mode:
        reasons.append("same-mode")
    return tuple(reasons)


def _deltas(left: PairRunFacts, right: PairRunFacts) -> PairDeltas:
    return PairDeltas(
        opportunity_count=right.opportunity_count - left.opportunity_count,
        impression_count=right.impression_count - left.impression_count,
        noticed_count=right.noticed_count - left.noticed_count,
        response_count=right.response_count - left.response_count,
    )


def pair_sheet(left: PairRunFacts, right: PairRunFacts) -> PairSheet:
    """Build one sheet. A refused pair stores no numeric deltas."""

    reasons = refusal_reasons(left, right)
    if reasons:
        return PairSheet(
            left=left,
            right=right,
            comparable=False,
            deltas=None,
            reasons=reasons,
        )
    return PairSheet(
        left=left,
        right=right,
        comparable=True,
        deltas=_deltas(left, right),
        reasons=(),
    )


@dataclass(frozen=True, slots=True)
class SkippedPair:
    """One candidate the chooser did not show, with the same refusal codes."""

    left_run_id: str
    right_run_id: str
    reasons: tuple[str, ...]
    sentences: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            _RUN_ID.fullmatch(self.left_run_id) is None
            or _RUN_ID.fullmatch(self.right_run_id) is None
        ):
            raise ValueError("a skipped pair needs portable run identifiers")
        if self.reasons != tuple(code for code in REASON_CODES if code in self.reasons):
            raise ValueError("skipped reasons must use the stable code order")
        if self.sentences != tuple(REASON_SENTENCES[code] for code in self.reasons):
            raise ValueError("skipped sentences must match their reason codes")


@dataclass(frozen=True, slots=True)
class PairChoice:
    """At most one presenter pair, plus a capped explanation of the rest."""

    choice: PairSheet | None
    skipped: tuple[SkippedPair, ...]
    omitted_count: int

    def __post_init__(self) -> None:
        if self.choice is not None and not isinstance(self.choice, PairSheet):
            raise TypeError("presentation choice must be a pair sheet")
        if self.choice is not None and not self.choice.comparable:
            raise ValueError("a presentation choice must be comparable")
        if not isinstance(self.skipped, tuple) or any(
            not isinstance(item, SkippedPair) for item in self.skipped
        ):
            raise TypeError("skipped pairs must be a tuple of explanations")
        if len(self.skipped) > MAX_SKIPPED_PAIRS:
            raise ValueError("skipped pair list exceeds its cap")
        if type(self.omitted_count) is not int or self.omitted_count < 0:
            raise ValueError("omitted pair count must be a non-negative integer")


def _presentation_orientation(left: PairRunFacts, right: PairRunFacts) -> bool:
    return left.cognition_mode in PRACTICE_MODES and right.cognition_mode in PROVIDER_MODES


def choose_presentation_pair(runs: tuple[PairRunFacts, ...]) -> PairChoice:
    """Pick at most one practice-left, model-right pair. This function does no I/O.

    Several matches keep the lexicographically smallest ``(left.run_id, right.run_id)``.
    Refused candidates are explained with the same reason codes, capped at 12 so a
    large workspace cannot explode the page.
    """

    if type(runs) is not tuple or any(not isinstance(item, PairRunFacts) for item in runs):
        raise TypeError("presentation choice needs a tuple of saved-run facts")
    preferred: list[tuple[str, str, PairSheet]] = []
    rejected: list[SkippedPair] = []
    for left_index, left in enumerate(runs):
        for right_index, right in enumerate(runs):
            if left_index == right_index:
                continue
            sheet = pair_sheet(left, right)
            if sheet.comparable and _presentation_orientation(left, right):
                preferred.append((left.run_id, right.run_id, sheet))
                continue
            if not sheet.reasons:
                continue
            rejected.append(
                SkippedPair(
                    left_run_id=left.run_id,
                    right_run_id=right.run_id,
                    reasons=sheet.reasons,
                    sentences=sheet.reason_sentences,
                )
            )
    preferred.sort(key=lambda item: (item[0], item[1]))
    rejected.sort(key=lambda item: (item.left_run_id, item.right_run_id, item.reasons))
    shown = rejected[:MAX_SKIPPED_PAIRS]
    return PairChoice(
        choice=None if not preferred else preferred[0][2],
        skipped=tuple(shown),
        omitted_count=len(rejected) - len(shown),
    )


def choice_lines(choice: PairChoice) -> tuple[str, ...]:
    """Human lines for the workspace card. No server is started."""

    if not isinstance(choice, PairChoice):
        raise TypeError("choice lines need a presentation choice")
    lines = ["Presentation pair", *DISCLOSURE_SENTENCES]
    if choice.choice is None:
        lines.append(NO_PRESENTATION_PAIR)
    else:
        lines.extend(sheet_lines(choice.choice))
    if choice.skipped:
        lines.append("Refused pairs:")
        for item in choice.skipped:
            lines.append(f"{item.left_run_id} {item.right_run_id}: {', '.join(item.reasons)}")
            lines.extend(item.sentences)
    if choice.omitted_count:
        lines.append(f"{choice.omitted_count} other refused pairs are not listed.")
    return tuple(lines)


def choice_document(choice: PairChoice) -> dict[str, object]:
    if not isinstance(choice, PairChoice):
        raise TypeError("choice document needs a presentation choice")
    selected = None if choice.choice is None else sheet_document(choice.choice)
    return {
        "schema_version": PAIR_SHEET_SCHEMA_VERSION,
        "kind": "presentation-choice",
        "choice": selected,
        "skipped": [
            {
                "left_run_id": item.left_run_id,
                "right_run_id": item.right_run_id,
                "reasons": list(item.reasons),
                "sentences": list(item.sentences),
            }
            for item in choice.skipped
        ],
        "omitted_count": choice.omitted_count,
        "disclosures": list(DISCLOSURE_SENTENCES),
    }


def sheet_lines(sheet: PairSheet) -> tuple[str, ...]:
    """Human lines. A refusal lists reason codes and never a subtracted count."""

    if not isinstance(sheet, PairSheet):
        raise TypeError("sheet lines need a presenter pair sheet")
    lines = [
        "Presenter pair sheet",
        f"Left run: {sheet.left.run_id}",
        f"Right run: {sheet.right.run_id}",
        f"Left mode: {sheet.left.cognition_mode or 'unrecorded'}",
        f"Right mode: {sheet.right.cognition_mode or 'unrecorded'}",
        *sheet.disclosures,
    ]
    if sheet.comparable and sheet.deltas is not None:
        lines.append(DELTA_DIRECTION_SENTENCE)
        lines.append(DELTA_LIMIT_SENTENCE)
        for name, value in sheet.deltas.as_pairs():
            lines.append(
                f"{COUNT_LABELS[name]}: {value}. {DELTA_DIRECTION_SENTENCE} "
                f"{DELTA_LIMIT_SENTENCE}"
            )
        return tuple(lines)
    lines.append("This pair is refused. No count is subtracted.")
    for code, sentence in zip(sheet.reasons, sheet.reason_sentences, strict=True):
        lines.append(f"{code}: {sentence}")
    rendered = tuple(lines)
    _refuse_numeric_deltas(sheet, rendered)
    return rendered


def _refuse_numeric_deltas(sheet: PairSheet, lines: tuple[str, ...]) -> None:
    """A refused sheet must not carry the subtraction it declined to make."""

    if sheet.comparable or sheet.deltas is not None:
        return
    for line in lines:
        if any(line.startswith(label) for label in COUNT_LABELS.values()):
            raise ValueError("a refused pair printed a numeric delta")
        if DELTA_DIRECTION_SENTENCE in line and any(character.isdigit() for character in line):
            raise ValueError("a refused pair printed a numeric delta")


def sheet_document(sheet: PairSheet) -> dict[str, object]:
    """JSON object for one sheet. A refusal has ``deltas`` set to null."""

    if not isinstance(sheet, PairSheet):
        raise TypeError("sheet document needs a presenter pair sheet")
    deltas = None if sheet.deltas is None else sheet.deltas.as_document()
    return {
        "schema_version": PAIR_SHEET_SCHEMA_VERSION,
        "kind": "presenter-pair",
        "comparable": sheet.comparable,
        "left": sheet.left.as_document(),
        "right": sheet.right.as_document(),
        "deltas": deltas,
        "reasons": list(sheet.reasons),
        "reason_sentences": list(sheet.reason_sentences),
        "disclosures": list(sheet.disclosures),
    }


__all__ = [
    "COUNT_FIELDS",
    "COUNT_LABELS",
    "DELTA_DIRECTION_SENTENCE",
    "DELTA_LIMIT_SENTENCE",
    "DISCLOSURE_SENTENCES",
    "MAX_SKIPPED_PAIRS",
    "NO_PRESENTATION_PAIR",
    "PAIR_SCHEMA_VERSION",
    "PAIR_SHEET_SCHEMA_VERSION",
    "PRACTICE_MODES",
    "PROVIDER_MODES",
    "REASON_CODES",
    "REASON_SENTENCES",
    "PairChoice",
    "PairDeltas",
    "PairRunFacts",
    "PairSheet",
    "SkippedPair",
    "choice_document",
    "choice_lines",
    "choose_presentation_pair",
    "facts_from_summary",
    "pair_sheet",
    "refusal_reasons",
    "sheet_document",
    "sheet_lines",
]
