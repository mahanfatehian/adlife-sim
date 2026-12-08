"""The blank-machine card and the packaged counts a presentation depends on."""

from __future__ import annotations

from dataclasses import dataclass

PRESENTATION_URL = "http://127.0.0.1:8765/guide"
CLONE_URL = "https://github.com/mahanfatehian/adlife-sim.git"

PRESENTATION_CARD = (
    "Presentation card",
    "1. Install Git and uv if this computer does not have them.",
    f"2. git clone {CLONE_URL}",
    "3. cd adlife-sim",
    "4. uv sync",
    "5. uv run adlife present",
    f"6. Open {PRESENTATION_URL} if a browser does not open.",
    "7. Click New simulation, keep Practice answers, then click Run simulation.",
    "Practice answers need no API key. The first uv sync needs a network.",
)


@dataclass(frozen=True, slots=True)
class PresentationCatalog:
    """The packaged choices a guided demonstration can combine."""

    towns: tuple[str, ...]
    products: tuple[str, ...]
    people: tuple[str, ...]

    @property
    def ready(self) -> bool:
        return (
            len(self.towns) >= 7
            and len(self.products) >= 10
            and len(self.people) >= 12
            and "fictional-market-square-v2" in self.towns
            and "fictional-campus-ring-v2" in self.towns
            and "fictional-lantern-tea-v1" in self.products
            and "fictional-night-tram-v1" in self.products
            and "persona-011" in self.people
            and "persona-012" in self.people
        )


def load_presentation_catalog() -> PresentationCatalog:
    """Read the packaged towns, products, and people without starting the server."""
    from adlife.city.catalog import load_city_catalog
    from adlife.city.workbench_creatives import load_creative_template_catalog
    from adlife.city.workbench_personas import load_persona_template_catalog

    return PresentationCatalog(
        towns=tuple(entry.city_id for entry in load_city_catalog().entries),
        products=tuple(
            template.template_id for template in load_creative_template_catalog().templates
        ),
        people=tuple(
            template.persona_id for template in load_persona_template_catalog().templates
        ),
    )


def card_lines() -> tuple[str, ...]:
    """The card, plus one line that names the packaged counts when they are ready."""
    catalog = load_presentation_catalog()
    if not catalog.ready:
        return (*PRESENTATION_CARD, "The packaged catalog is missing a presentation choice.")
    return (
        *PRESENTATION_CARD,
        (
            f"Packaged choices: {len(catalog.towns)} towns, "
            f"{len(catalog.products)} products, {len(catalog.people)} people."
        ),
    )
