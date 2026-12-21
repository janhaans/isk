"""FR-030: afgeleide objecten aanmaken en verwijderen op basis van hun afleidingssleutel (AR-9)."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class ObjectPlan:
    """Wat de herberekening met afgeleide objecten van één soort moet doen.

    Attributes:
        aanmaken: Sleutels waarvoor een object ontbreekt.
        verwijderen: Sleutels van objecten zonder aanmaakvoorwaarde en zonder handmatige gegevens.
        behouden: Sleutels van objecten zonder aanmaakvoorwaarde mét handmatige gegevens (VR-018).
    """

    aanmaken: tuple[str, ...]
    verwijderen: tuple[str, ...]
    behouden: tuple[str, ...]


def plan_derived_objects(gewenst: Iterable[str], bestaand: Mapping[str, bool]) -> ObjectPlan:
    """FR-030: vergelijk de gewenste met de bestaande afgeleide objecten op afleidingssleutel.

    Args:
        gewenst: Sleutels waarvoor de aanmaakvoorwaarde nu geldt.
        bestaand: Per bestaande sleutel of het object handmatige gegevens bevat
            (een Live-veld, een overschrijving of een handmatig veld).

    Returns:
        Het plan, met gesorteerde sleutels.
    """
    gewenste = set(gewenst)
    vervallen = set(bestaand) - gewenste
    return ObjectPlan(
        aanmaken=tuple(sorted(gewenste - set(bestaand))),
        verwijderen=tuple(sorted(k for k in vervallen if not bestaand[k])),
        behouden=tuple(sorted(k for k in vervallen if bestaand[k])),
    )
