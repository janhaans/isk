"""Rijen van een tabblad verdelen over een tabel per Tier (S-03, besluit 1.30)."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from isk.domain.codes import TierCode


@dataclass(frozen=True)
class TierTable[Rij]:
    """De rijen met dezelfde Tier, met de titel van hun tabel."""

    titel: str
    rijen: tuple[Rij, ...]


def tables_per_tier[Rij](
    rijen: Iterable[Rij], tier: Callable[[Rij], tuple[str | None, str]]
) -> tuple[TierTable[Rij], ...]:
    """Verdeel rijen over een tabel per Tier; een Tier zonder rijen krijgt geen tabel.

    Args:
        rijen: De rijen, in de volgorde van het scherm.
        tier: Geeft van een rij de code (None als de Tier onbekend is) en het label van de Tier.

    Returns:
        De tabellen in de volgorde FE, BE, DB, Reporting, Batch; rijen zonder Tier achteraan.
    """
    per_tier: dict[str, list[Rij]] = {}
    titels: dict[str, str] = {}
    for rij in rijen:
        code, label = tier(rij)
        per_tier.setdefault(code or "", []).append(rij)
        titels[code or ""] = f"Tier {label}" if code else "Zonder Tier"
    volgorde = [t.value for t in TierCode]
    codes = sorted(per_tier, key=lambda c: volgorde.index(c) if c in volgorde else len(volgorde))
    return tuple(TierTable(titels[c], tuple(per_tier[c])) for c in codes)
