"""Self-contained HTML for one presenter pair sheet.

Jinja autoescape is on. A scenario or run identifier that contains ``<script>`` is
escaped. The page has no remote URL and no inline event handler. Numeric deltas
are rendered only when the sheet is comparable.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files

from jinja2 import Environment, StrictUndefined

from adlife.city.pair_sheet import (
    COUNT_FIELDS,
    COUNT_LABELS,
    DELTA_DIRECTION_SENTENCE,
    DELTA_LIMIT_SENTENCE,
    DISCLOSURE_SENTENCES,
    PairRunFacts,
    PairSheet,
)

MAX_PAIR_HTML_BYTES = 65_536
_TEMPLATE_NAME = "pair.html.j2"


@dataclass(frozen=True, slots=True)
class RenderedPairSheet:
    content: bytes
    comparable: bool

    def text(self) -> str:
        return self.content.decode("utf-8")


def _template_source() -> str:
    resource = files("adlife.reporting").joinpath("templates", _TEMPLATE_NAME)
    try:
        data = resource.read_bytes()
    except OSError:
        raise RuntimeError("presenter pair template is unavailable") from None
    if data.startswith(b"\xef\xbb\xbf"):
        raise RuntimeError("presenter pair template must not start with a byte order mark")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise RuntimeError("presenter pair template is not valid UTF-8") from None
    lowered = text.lower()
    if "http://" in lowered or "https://" in lowered:
        raise RuntimeError("presenter pair template must not name a remote URL")
    if "onclick" in lowered or "onerror" in lowered or "onload" in lowered:
        raise RuntimeError("presenter pair template must not declare an event handler")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _environment() -> Environment:
    return Environment(
        autoescape=True,
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        newline_sequence="\n",
    )


def _identity_rows(facts_label: str, facts: PairRunFacts) -> tuple[dict[str, str], ...]:
    product = (
        "No fictional product was saved on this run."
        if facts.scenario_id is None
        else facts.scenario_id
    )
    mode = "unrecorded" if facts.cognition_mode is None else facts.cognition_mode
    return (
        {"label": "Side", "value": facts_label},
        {"label": "Saved run", "value": facts.run_id},
        {"label": "Fictional town", "value": facts.city_id},
        {"label": "Fictional product", "value": product},
        {"label": "Seed", "value": facts.seed},
        {"label": "Days", "value": str(facts.days)},
        {"label": "People", "value": str(facts.agent_count)},
        {"label": "Cognition", "value": mode},
        {"label": "Saved format", "value": str(facts.run_schema_version)},
    )


def _delta_rows(sheet: PairSheet) -> tuple[dict[str, str], ...]:
    if not sheet.comparable or sheet.deltas is None:
        return ()
    return tuple(
        {
            "label": COUNT_LABELS[name],
            "value": str(sheet.deltas.count(name)),
            "direction": DELTA_DIRECTION_SENTENCE,
            "limit": DELTA_LIMIT_SENTENCE,
        }
        for name in COUNT_FIELDS
    )


def _reason_rows(sheet: PairSheet) -> tuple[dict[str, str], ...]:
    if sheet.comparable:
        return ()
    return tuple(
        {"code": code, "sentence": sentence}
        for code, sentence in zip(sheet.reasons, sheet.reason_sentences, strict=True)
    )


def render_pair_html(sheet: PairSheet) -> RenderedPairSheet:
    """Render one sheet. A refusal contains reason codes and no delta numbers."""

    if not isinstance(sheet, PairSheet):
        raise TypeError("pair html needs a presenter pair sheet")
    delta_rows = _delta_rows(sheet)
    reason_rows = _reason_rows(sheet)
    if sheet.comparable and len(delta_rows) != len(COUNT_FIELDS):
        raise ValueError("a comparable pair must state all four deltas")
    if not sheet.comparable and delta_rows:
        raise ValueError("a refused pair must not state a delta")
    document = (
        _environment()
        .from_string(_template_source())
        .render(
            disclosures=DISCLOSURE_SENTENCES,
            comparable=sheet.comparable,
            left_rows=_identity_rows("Left", sheet.left),
            right_rows=_identity_rows("Right", sheet.right),
            delta_rows=delta_rows,
            reason_rows=reason_rows,
            direction_sentence=DELTA_DIRECTION_SENTENCE,
            limit_sentence=DELTA_LIMIT_SENTENCE,
        )
    )
    if not document.endswith("\n"):
        document += "\n"
    content = document.encode("utf-8")
    if len(content) > MAX_PAIR_HTML_BYTES:
        raise ValueError("the presenter pair sheet exceeds its size limit")
    rendered = RenderedPairSheet(content=content, comparable=sheet.comparable)
    _assert_rendered_contract(sheet, rendered.text())
    return rendered


def _assert_rendered_contract(sheet: PairSheet, document: str) -> None:
    lowered = document.lower()
    if "<script" in lowered:
        raise ValueError("presenter pair html must not contain a script element")
    if "http://" in lowered or "https://" in lowered:
        raise ValueError("presenter pair html must not name a remote URL")
    if "onclick=" in lowered or "onerror=" in lowered or "onload=" in lowered:
        raise ValueError("presenter pair html must not declare an event handler")
    for sentence in DISCLOSURE_SENTENCES:
        if sentence not in document:
            raise ValueError("presenter pair html is missing a disclosure")
    if sheet.comparable:
        if DELTA_DIRECTION_SENTENCE not in document or DELTA_LIMIT_SENTENCE not in document:
            raise ValueError("a comparable pair must say how to read a delta")
        return
    for name in COUNT_FIELDS:
        label = COUNT_LABELS[name]
        if label in document:
            raise ValueError("a refused pair printed a delta label")
    for code in sheet.reasons:
        if code not in document:
            raise ValueError("a refused pair omitted a reason code")


__all__ = [
    "MAX_PAIR_HTML_BYTES",
    "RenderedPairSheet",
    "render_pair_html",
]
