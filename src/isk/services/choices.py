"""Keuzelijsten voor formulieren (FR-056, FR-090)."""

from collections.abc import Iterable
from dataclasses import dataclass

from isk.persistence.repositories.vm import RefItem

GEDEACTIVEERD = " (gedeactiveerd)"


@dataclass(frozen=True)
class Keuze:
    """Een waarde in een keuzelijst."""

    code: str
    label: str


def item_label(item: RefItem) -> str:
    """Geef het label van een referentiewaarde, met vermelding als die gedeactiveerd is.

    Args:
        item: De waarde.

    Returns:
        Het label.
    """
    return item.label if item.actief else item.label + GEDEACTIVEERD


def to_choices(items: Iterable[RefItem], huidig: str | None) -> tuple[Keuze, ...]:
    """FR-090: de actieve waarden, plus de huidige waarde als die gedeactiveerd is.

    Args:
        items: De referentiewaarden.
        huidig: De nu gekozen code.

    Returns:
        De keuzes.
    """
    return tuple(Keuze(i.code, item_label(i)) for i in items if i.actief or i.code == huidig)
