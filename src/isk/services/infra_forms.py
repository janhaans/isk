"""Formulieren en controles van de invoer van databases, clusters en loadbalancers (FR-024, AR-10).

Eén opbouw voor alle soorten: een formulier is een lijst `FormVeld`, die één sjabloon toont.
"""

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from isk.domain.codes import Omgeving, VeldStatusCode
from isk.domain.infra_state import Lijst, Onderdeel
from isk.domain.overrides import Veld
from isk.domain.validation.findings import Bevinding, fout
from isk.domain.validation.infra_findings import InfraCheck
from isk.persistence.repositories.vm import VmRefs
from isk.services.choices import Keuze, item_label

MAX_LENGTE = {
    "database_suffix": 20,
    **{f"database_naam_{omgeving}": 128 for omgeving in Omgeving},
    "lb_vip": 45,
    "ag_naam": 128,
    "ag_listener_naam": 128,
    "ag_listener_vip": 45,
    "ag_listener_poort": 5,
}
"""Vrije tekstvelden met hun kolomlengte (§6.3.6 t/m §6.3.8)."""
KLEINE_LETTERS = frozenset({"lb_vip"})
MAX_POORT = 65535
BIJ_RDBMS = frozenset({"rdbms_versie", "rdbms_licentie"})
"""FR-056: lijsten die alleen waarden van het gekozen RDBMS tonen."""


@dataclass(frozen=True)
class InfraInvoer:
    """Invoer van een formulier; een leeg afleidbaar veld betekent "automatisch".

    Attributes:
        waarden: Tekst of code per veld.
        lijsten: Aangevinkte waarden per lijstveld; ontbreekt een lijst, dan is zij automatisch.
    """

    waarden: Mapping[str, str | None] = field(default_factory=dict)
    lijsten: Mapping[str, Lijst] = field(default_factory=dict)

    def get(self, veld: str) -> str | None:
        """Geef de waarde van een tekst- of keuzeveld, in de schrijfwijze van de opslag.

        Args:
            veld: Het veld.

        Returns:
            De waarde, of None als het veld leeg is.
        """
        waarde = (self.waarden.get(veld) or "").strip()
        if veld in MAX_LENGTE:
            waarde = waarde.lower() if veld in KLEINE_LETTERS else waarde.upper()
        return waarde or None


@dataclass(frozen=True)
class FormVeld:
    """Eén veld van een formulier.

    Attributes:
        naam: Veldnaam in de invoer.
        label: v2-naam.
        soort: `tekst`, `keuze`, `radio` (één waarde, alle keuzes zichtbaar) of `lijst`.
        waarde: De ingevoerde of handmatige waarde; bij een lijst de aangevinkte waarden.
        keuzes: Waarden van een keuze- of lijstveld.
        automatisch: Wat geldt zolang de gebruiker niets anders kiest (FR-024).
        bijwerken: True als het formulier zich na een wijziging opnieuw opbouwt (FR-056).
        terugzetten: True als er een opgeslagen handmatige waarde is om los te laten (FR-027).
        max_lengte: Maximale lengte van een tekstveld.
        verplicht: True als een veld dat meestal leeg mag blijven, nu een waarde nodig heeft.
    """

    naam: str
    label: str
    soort: str
    waarde: str | Lijst | None = None
    keuzes: tuple[Keuze, ...] = ()
    automatisch: Keuze | None = None
    bijwerken: bool = False
    terugzetten: bool = False
    max_lengte: int = 0
    verplicht: bool = False


def manual_choice(veld: Veld[Any]) -> Any:
    """Geef de handmatige waarde van een veld, of None als de waarde automatisch is.

    Args:
        veld: Het veld.

    Returns:
        De overschreven waarde, of None.
    """
    return veld.waarde if veld.status is VeldStatusCode.OVERSCHREVEN else None


def changed_choices(oud: Onderdeel, nieuw: Onderdeel) -> set[tuple[str, str, str]]:
    """Bepaal welke velden de gebruiker zelf zette of terugzette, voor de audit trail (FR-136).

    Args:
        oud: Het opgeslagen object.
        nieuw: Het gewijzigde object.

    Returns:
        Soort, sleutel en veld per gewijzigde keuze.
    """

    def keuze(veld: Veld[Any]) -> tuple[bool, Any]:
        return veld.status is VeldStatusCode.OVERSCHREVEN, manual_choice(veld)

    return {
        (nieuw.soort, nieuw.sleutel, veld)
        for veld in nieuw.velden
        if keuze(getattr(oud, veld)) != keuze(getattr(nieuw, veld))
    }


def reference_choices(
    refs: VmRefs, veld: str, huidig: str | None, rdbms: str | None = None
) -> tuple[Keuze, ...]:
    """FR-056, FR-090: de keuzes van een referentielijst.

    Args:
        refs: Referentiewaarden.
        veld: Het veld.
        huidig: De nu gekozen code; die blijft zichtbaar als zij gedeactiveerd is.
        rdbms: Het gekozen RDBMS voor versies en licenties; None toont alles met zijn RDBMS.

    Returns:
        De keuzes.
    """
    keuzes = []
    for item in refs.items(veld):
        if not (item.actief or item.code == huidig):
            continue
        if veld in BIJ_RDBMS and rdbms is None:
            ouder = refs.find("rdbms", item.ouder)
            label = f"{item_label(item)} ({ouder.label if ouder else item.ouder})"
            keuzes.append(Keuze(item.code, label))
        elif veld not in BIJ_RDBMS or item.ouder == rdbms:
            keuzes.append(Keuze(item.code, item_label(item)))
    return tuple(keuzes)


def fit_to_rdbms(refs: VmRefs, invoer: InfraInvoer) -> InfraInvoer:
    """FR-056: een versie of licentie die niet bij het gekozen RDBMS hoort, vervalt.

    Args:
        refs: Referentiewaarden.
        invoer: De invoer.

    Returns:
        De invoer zonder waarden van een ander RDBMS.
    """
    rdbms = invoer.get("rdbms")
    waarden = dict(invoer.waarden)
    for veld in BIJ_RDBMS:
        item = refs.find(veld, invoer.get(veld), rdbms)
        if rdbms and (item is None or item.ouder != rdbms):
            waarden[veld] = None
    return InfraInvoer(waarden, invoer.lijsten)


def _stored_code(oud: Onderdeel | None, veld: str) -> object:
    waarde = getattr(oud, veld, None)
    return waarde.waarde if isinstance(waarde, Veld) else waarde


def fixed_values(obj: Onderdeel, check: InfraCheck) -> tuple[tuple[str, str], ...]:
    """FR-047, FR-048: de gegevens die vastliggen, als tekst.

    Args:
        obj: Het opgeslagen object.
        check: De controle van het product, voor de leesbare waarden.

    Returns:
        Per vast veld de v2-naam en de waarde.
    """
    labels = {**obj.invoervelden, **obj.velden}
    return tuple((labels[veld], check.text(veld, _stored_code(obj, veld))) for veld in obj.vast)


def choice_errors(
    refs: VmRefs, labels: Mapping[str, str], invoer: InfraInvoer, oud: Onderdeel | None
) -> list[Bevinding]:
    """AR-10: een gekozen waarde bestaat en is actief, of was al gekozen.

    Args:
        refs: Referentiewaarden.
        labels: De velden van het formulier met hun v2-naam.
        invoer: De invoer.
        oud: Het opgeslagen object, of None bij toevoegen.

    Returns:
        Een Fout per ongeldige keuze.
    """
    fouten = []
    for veld, label in labels.items():
        code = invoer.get(veld)
        if code is None or not refs.items(veld):
            continue
        ouder = invoer.get("rdbms") if veld in BIJ_RDBMS else None
        item = refs.find(veld, code, ouder)
        if item is None or not (item.actief or code == _stored_code(oud, veld)):
            melding = f"{label} {code} bestaat niet of is gedeactiveerd."
            fouten.append(fout("AR-10", melding, veld))
    return fouten


def text_errors(labels: Mapping[str, str], invoer: InfraInvoer) -> list[Bevinding]:
    """AR-10: tekst past in de kolom en een poort is een geldig nummer.

    Args:
        labels: De velden van het formulier met hun v2-naam.
        invoer: De invoer.

    Returns:
        Een Fout per ongeldige tekst.
    """
    fouten = []
    for veld, label in labels.items():
        waarde = invoer.get(veld) or ""
        if veld == "ag_listener_poort" and waarde:
            if not (waarde.isascii() and waarde.isdigit() and 1 <= int(waarde) <= MAX_POORT):
                melding = f"{label} is een getal van 1 tot en met {MAX_POORT}."
                fouten.append(fout("AR-10", melding, veld))
        elif len(waarde) > MAX_LENGTE.get(veld, len(waarde)):
            melding = f"{label} is langer dan {MAX_LENGTE[veld]} tekens."
            fouten.append(fout("AR-10", melding, veld))
    return fouten


def list_choice(veld: Veld[Lijst], gekozen: Lijst) -> Lijst | None:
    """FR-024: een ongewijzigde automatische lijst blijft automatisch; anders is zij handmatig.

    Args:
        veld: Het lijstveld met de afgeleide waarde.
        gekozen: De aangevinkte waarden.

    Returns:
        De handmatige waarde, of None voor automatisch.
    """
    gesorteerd = tuple(sorted(set(gekozen)))
    if veld.status is VeldStatusCode.AUTOMATISCH and gesorteerd == (veld.waarde or ()):
        return None
    return gesorteerd


def list_choices(passend: Collection[str], overig: Iterable[str]) -> tuple[Keuze, ...]:
    """FR-056: de VM's die passen, plus al gekozen VM's die niet (meer) passen.

    Args:
        passend: Server_namen die passen.
        overig: De al gekozen Server_namen.

    Returns:
        De keuzes.
    """
    rest = sorted(set(overig) - set(passend))
    return (
        *(Keuze(naam, naam) for naam in sorted(passend)),
        *(Keuze(naam, f"{naam} (past niet)") for naam in rest),
    )
