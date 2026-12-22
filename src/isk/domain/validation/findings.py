"""Bevindingen en hun niveaus (FR-060, FR-074)."""

from collections.abc import Iterable
from dataclasses import dataclass

from isk.domain.codes import Niveau


@dataclass(frozen=True)
class Bevinding:
    """Eén bevinding van een validatie- of afleidingsregel.

    Attributes:
        regel: ID van de regel, bijv. `VR-004` of `DR-009`.
        niveau: Fout, Onvolledig of Waarschuwing.
        melding: Nederlandse meldingstekst zoals in PRD §7.3.
        veld: Technische veldnaam waar de bevinding bij hoort, indien van toepassing.
        onderdeel: Leesbare naam van het object (bijv. een Server_naam); None voor het product.
    """

    regel: str
    niveau: Niveau
    melding: str
    veld: str | None = None
    onderdeel: str | None = None


def fout(regel: str, melding: str, veld: str | None = None) -> Bevinding:
    """Maak een bevinding van niveau Fout.

    Args:
        regel: ID van de regel.
        melding: Meldingstekst.
        veld: Betrokken veld.

    Returns:
        De bevinding.
    """
    return Bevinding(regel, Niveau.FOUT, melding, veld)


def onvolledig(regel: str, melding: str, veld: str | None = None) -> Bevinding:
    """Maak een bevinding van niveau Onvolledig.

    Args:
        regel: ID van de regel.
        melding: Meldingstekst.
        veld: Betrokken veld.

    Returns:
        De bevinding.
    """
    return Bevinding(regel, Niveau.ONVOLLEDIG, melding, veld)


def waarschuwing(regel: str, melding: str, veld: str | None = None) -> Bevinding:
    """Maak een bevinding van niveau Waarschuwing.

    Args:
        regel: ID van de regel.
        melding: Meldingstekst.
        veld: Betrokken veld.

    Returns:
        De bevinding.
    """
    return Bevinding(regel, Niveau.WAARSCHUWING, melding, veld)


def count_by_level(bevindingen: Iterable[Bevinding], niveau: Niveau) -> int:
    """Tel de bevindingen van één niveau.

    Args:
        bevindingen: De bevindingen.
        niveau: Het niveau om te tellen.

    Returns:
        Het aantal bevindingen met dat niveau.
    """
    return sum(1 for b in bevindingen if b.niveau is niveau)


def can_save(bevindingen: Iterable[Bevinding]) -> bool:
    """FR-060: opslaan mag alleen zonder bevindingen van niveau Fout.

    Args:
        bevindingen: De bevindingen van de wijziging.

    Returns:
        True als opslaan is toegestaan.
    """
    return count_by_level(bevindingen, Niveau.FOUT) == 0


def can_publish_definitief(
    bevindingen: Iterable[Bevinding], bevestigde_waarschuwingen: int
) -> bool:
    """FR-074: definitief publiceren zonder Fout/Onvolledig en met bevestigde waarschuwingen.

    Args:
        bevindingen: Alle bevindingen van de werkversie.
        bevestigde_waarschuwingen: Het aantal waarschuwingen dat de gebruiker bevestigde.

    Returns:
        True als definitief publiceren is toegestaan.
    """
    lijst = list(bevindingen)
    blokkerend = count_by_level(lijst, Niveau.FOUT) + count_by_level(lijst, Niveau.ONVOLLEDIG)
    return blokkerend == 0 and bevestigde_waarschuwingen == count_by_level(
        lijst, Niveau.WAARSCHUWING
    )
