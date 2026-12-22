"""Veldstatus-logica: afleiden, overschrijven, voorstel vastleggen en terugzetten (AR-1 t/m AR-6).

Een `Veld` is de effectieve waarde van een afleidbaar veld samen met zijn veldstatus (§6.4).
Waarden zijn willekeurig van type (tekst, code of lijst); vergelijking gebeurt met `==`.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace

from isk.domain.codes import VeldStatusCode
from isk.domain.validation.findings import Bevinding, waarschuwing


@dataclass(frozen=True)
class Veld[T]:
    """Effectieve waarde van een afleidbaar veld plus veldstatus (FR-025).

    Attributes:
        waarde: De effectieve waarde (de kolom van het veld zelf, ADR-006).
        status: `automatisch`, `overschreven` of `voorstel_overgenomen`.
        afgeleide_waarde: Laatst berekende afgeleide waarde, ook bij een overschrijving actueel.
        afgeleide_waarde_bij_overschrijving: Afgeleide waarde op het moment van overschrijven.
    """

    waarde: T | None = None
    status: VeldStatusCode = VeldStatusCode.AUTOMATISCH
    afgeleide_waarde: T | None = None
    afgeleide_waarde_bij_overschrijving: T | None = None


def apply_derivation[T](veld: Veld[T], afgeleid: T | None) -> Veld[T]:
    """AR-1 stap 4 en AR-6: verwerk een nieuw berekende afgeleide waarde.

    Een `automatisch` veld krijgt de afgeleide waarde (ook None als invoer ontbreekt); een
    overschreven of overgenomen veld blijft staan en alleen `afgeleide_waarde` wordt bijgewerkt
    (FR-026).

    Args:
        veld: Het huidige veld.
        afgeleid: De nieuwe afgeleide waarde, of None.

    Returns:
        Het bijgewerkte veld.
    """
    if veld.status is VeldStatusCode.AUTOMATISCH:
        return replace(veld, waarde=afgeleid, afgeleide_waarde=afgeleid)
    return replace(veld, afgeleide_waarde=afgeleid)


def override[T](veld: Veld[T], waarde: T | None) -> Veld[T]:
    """AR-3: overschrijf een afgeleid veld handmatig.

    De status wordt altijd `overschreven`, ook als de waarde toevallig gelijk is aan de
    afgeleide waarde (bewuste keuze; terugzetten is een aparte actie).

    Args:
        veld: Het huidige veld.
        waarde: De handmatige waarde.

    Returns:
        Het overschreven veld.
    """
    return replace(
        veld,
        waarde=waarde,
        status=VeldStatusCode.OVERSCHREVEN,
        afgeleide_waarde_bij_overschrijving=veld.afgeleide_waarde,
    )


def accept_proposal[T](veld: Veld[T], voorstel: T) -> Veld[T]:
    """FR-023: leg een automatisch ingevuld voorstel vast (Server_naam, Database_server).

    Args:
        veld: Het huidige veld.
        voorstel: Het voorstel.

    Returns:
        Het veld met status `voorstel_overgenomen`.
    """
    return replace(
        veld,
        waarde=voorstel,
        status=VeldStatusCode.VOORSTEL_OVERGENOMEN,
        afgeleide_waarde=voorstel,
        afgeleide_waarde_bij_overschrijving=None,
    )


def revert[T](veld: Veld[T]) -> Veld[T]:
    """AR-4: zet een veld terug naar de actuele afgeleide waarde.

    Args:
        veld: Het huidige veld.

    Returns:
        Het veld met status `automatisch` en de actuele afgeleide waarde.
    """
    return Veld(
        waarde=veld.afgeleide_waarde,
        status=VeldStatusCode.AUTOMATISCH,
        afgeleide_waarde=veld.afgeleide_waarde,
    )


def apply_choice[T](veld: Veld[T], keuze: T | None) -> Veld[T]:
    """AR-3, AR-4: verwerk de keuze "automatisch" of een handmatige waarde uit een formulier.

    Een ongewijzigde handmatige waarde is geen nieuwe overschrijving: de afgeleide waarde van
    het moment van overschrijven blijft de basis voor VR-015.

    Args:
        veld: Het veld met de actuele afgeleide waarde.
        keuze: De handmatige waarde, of None voor automatisch.

    Returns:
        Het nieuwe veld.
    """
    if keuze is None:
        return veld if veld.status is VeldStatusCode.AUTOMATISCH else revert(veld)
    if veld.status is VeldStatusCode.OVERSCHREVEN and veld.waarde == keuze:
        return veld
    return override(veld, keuze)


def _format(waarde: object, formatter: Callable[[object], str]) -> str:
    return "(leeg)" if waarde is None else formatter(waarde)


def check_override_drift[T](
    veld: Veld[T], formatter: Callable[[object], str] = str
) -> Bevinding | None:
    """VR-015 (AR-5): de afgeleide waarde is veranderd sinds het overschrijven (FR-026).

    Args:
        veld: Het veld.
        formatter: Zet een waarde om naar tekst voor de melding (bijv. een lijst samenvoegen).

    Returns:
        Een waarschuwing, of None.
    """
    if veld.status is not VeldStatusCode.OVERSCHREVEN:
        return None
    if veld.afgeleide_waarde == veld.afgeleide_waarde_bij_overschrijving:
        return None
    return waarschuwing(
        "VR-015",
        f"De afgeleide waarde zou nu {_format(veld.afgeleide_waarde, formatter)} zijn "
        f"(overschreven waarde: {_format(veld.waarde, formatter)}).",
    )
