"""The presentation card names the clone and the packaged choices."""

from __future__ import annotations

from adlife.cli.presentation import card_lines, load_presentation_catalog


def test_the_packaged_catalog_can_present_the_new_choices() -> None:
    catalog = load_presentation_catalog()

    assert catalog.ready
    assert catalog.towns.index("fictional-campus-ring-v2") < catalog.towns.index(
        "fictional-grid-v2"
    )
    assert "fictional-market-square-v2" in catalog.towns
    assert catalog.products.index("fictional-lantern-tea-v1") < catalog.products.index(
        "fictional-music-stream-v1"
    )
    assert catalog.people[-2:] == ("persona-011", "persona-012")


def test_the_card_names_the_counts_only_when_the_catalog_is_ready() -> None:
    lines = card_lines()

    assert any("7 towns, 10 products, 12 people." in line for line in lines)
    assert all("missing a presentation choice" not in line for line in lines)
