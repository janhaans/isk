"""NC-01: servernaamconventie en de beheerbare validatieregel (FR-086, VR-004, VR-020).

Het sjabloon (`{platform}-{alias}{omgeving}-{kavel_letter}{volgnummer}`) komt uit de regelset.
Een naam wordt op twee manieren ontleed: ruim (om ook afwijkende namen zoals `MS-WEBOTA-S01`
te herkennen) en strikt (de conventie zelf, of een uitzondering uit de validatieregel).
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from isk.domain.codes import Omgeving
from isk.domain.conventions.convention import Convention
from isk.domain.conventions.template import to_regex
from isk.domain.validation.findings import Bevinding, waarschuwing

# Ruime ontleding: herkent elk deel, ook als het afwijkt (bijv. omgevingsdeel OTA of X).
# De drieletterige alias volgt uit het standaardpatroon van VR-004.
_LENIENT_PATTERNS = {
    "platform": "[A-Z0-9]+",
    "alias": "[A-Z]{3}",
    "omgeving": "[A-Z]+",
    "kavel_letter": "[A-Z]",
    "volgnummer": "[0-9]+",
}
_ALIAS_PATTERN = "[A-Z]{3}"
_KAVEL_LETTER_PATTERN = "[A-Z]"


@dataclass(frozen=True)
class GeweigerdeWaarde:
    """Geweigerd omgevingsdeel met melding (VR-020), bijv. `B` of `OTA`."""

    waarde: str
    melding: str


@dataclass(frozen=True)
class GeweigerdPatroon:
    """Geweigerd naampatroon met melding (VR-020), bijv. DEVO (Q-14)."""

    naam: str
    patroon: str
    melding: str


@dataclass(frozen=True)
class Uitzondering:
    """Uitzondering op de servernaamconventie (FR-086): een naam die als conform geldt."""

    naam: str
    patroon: str
    toelichting: str


@dataclass(frozen=True)
class ServerNameRule:
    """NC-01: conventie plus validatieregel, samen geversioneerd (FR-086).

    Attributes:
        convention: Sjabloon, omgevingswaarden en hoofdletters.
        platforms: Toegestane platformcodes.
        geweigerde_omgevingen: Omgevingsdelen buiten de ISK; geven waarschuwing VR-020.
        geweigerde_patronen: Naampatronen buiten de ISK; geven waarschuwing VR-020.
        volgnummer_cijfers: Aantal cijfers van het volgnummer.
        uitzonderingen: Namen die als conform gelden.
    """

    convention: Convention
    platforms: frozenset[str]
    geweigerde_omgevingen: tuple[GeweigerdeWaarde, ...]
    geweigerde_patronen: tuple[GeweigerdPatroon, ...]
    volgnummer_cijfers: int
    uitzonderingen: tuple[Uitzondering, ...] = ()

    @property
    def sjabloon(self) -> str:
        """Het sjabloon van de (enige) algemene variant."""
        return self.convention.varianten[0].sjabloon

    def strict_regex(self) -> re.Pattern[str]:
        """Geef de reguliere expressie van de conventie zelf (VR-004).

        Returns:
            Expressie met benoemde groepen per placeholder.
        """
        patterns = {
            "platform": _alternatives(self.platforms),
            "alias": _ALIAS_PATTERN,
            "omgeving": _alternatives(self.convention.omgevingswaarden.values()),
            "kavel_letter": _KAVEL_LETTER_PATTERN,
            "volgnummer": f"[0-9]{{{self.volgnummer_cijfers}}}",
        }
        return to_regex(self.sjabloon, patterns, self.convention.hoofdletters)


@dataclass(frozen=True)
class ServerNameParts:
    """De delen van een (ruim) ontlede servernaam."""

    platform: str
    alias: str
    omgeving_deel: str
    kavel_letter: str
    volgnummer: str


def _alternatives(values: Iterable[str]) -> str:
    # Langste eerst, zodat een langere waarde niet door een kortere wordt afgekapt.
    items = sorted(set(values), key=lambda v: (-len(v), v))
    return "(?:" + "|".join(re.escape(v) for v in items) + ")"


def normalize_server_name(naam: str) -> str:
    """A-04: normaliseer een servernaam (spaties weg, hoofdletters).

    Args:
        naam: De ingevoerde naam.

    Returns:
        De genormaliseerde naam.
    """
    return naam.strip().upper()


def parse_server_name(naam: str, rule: ServerNameRule) -> ServerNameParts | None:
    """NC-01: ontleed een servernaam ruim volgens het sjabloon uit de regelset.

    Args:
        naam: De (genormaliseerde) servernaam.
        rule: De NC-01-regel uit de regelset van het product.

    Returns:
        De delen, of None als de naam niet ontleedbaar is.
    """
    regex = to_regex(rule.sjabloon, _LENIENT_PATTERNS, rule.convention.hoofdletters)
    match = regex.match(normalize_server_name(naam))
    if match is None:
        return None
    return ServerNameParts(
        platform=match["platform"],
        alias=match["alias"],
        omgeving_deel=match["omgeving"],
        kavel_letter=match["kavel_letter"],
        volgnummer=match["volgnummer"],
    )


def is_conform(naam: str, rule: ServerNameRule) -> bool:
    """VR-004: voldoet de naam aan het standaardpatroon of aan een uitzondering?

    Args:
        naam: De servernaam.
        rule: De NC-01-regel.

    Returns:
        True als de naam conform is.
    """
    normaal = normalize_server_name(naam)
    if rule.strict_regex().match(normaal):
        return True
    return any(re.search(u.patroon, normaal) for u in rule.uitzonderingen)


def check_outside_isk(naam: str, rule: ServerNameRule) -> Bevinding | None:
    """VR-020: waarschuw voor servers buiten de ISK (DEVO, omgevingsdeel `B` of `OTA`; AR-10).

    Args:
        naam: De servernaam.
        rule: De NC-01-regel uit de regelset.

    Returns:
        Een waarschuwing, of None.
    """
    normaal = normalize_server_name(naam)
    for patroon in rule.geweigerde_patronen:
        if re.search(patroon.patroon, normaal):
            return waarschuwing("VR-020", patroon.melding, "server_naam")
    parts = parse_server_name(normaal, rule)
    if parts is None:
        return None
    for geweigerd in rule.geweigerde_omgevingen:
        if parts.omgeving_deel == geweigerd.waarde:
            return waarschuwing("VR-020", geweigerd.melding, "server_naam")
    return None


def check_server_name(
    naam: str, omgeving: Omgeving | None, rule: ServerNameRule
) -> tuple[Bevinding, ...]:
    """VR-004 en VR-020: controleer een servernaam tegen NC-01 en de gekozen omgeving.

    Args:
        naam: De servernaam.
        omgeving: De (effectieve) omgeving van de VM, of None.
        rule: De NC-01-regel uit de regelset.

    Returns:
        De waarschuwing VR-020, of nul of meer waarschuwingen VR-004.
    """
    buiten_isk = check_outside_isk(naam, rule)
    if buiten_isk is not None:
        return (buiten_isk,)
    normaal = normalize_server_name(naam)
    bevindingen: list[Bevinding] = []
    if not is_conform(normaal, rule):
        bevindingen.append(
            waarschuwing(
                "VR-004",
                f"Server_naam {normaal} wijkt af van de servernaamconventie (bijv. MS-APPP-A01).",
                "server_naam",
            )
        )
    parts = parse_server_name(normaal, rule)
    uit_naam = rule.convention.omgeving_for_value(parts.omgeving_deel) if parts else None
    if parts is not None and uit_naam is not None and omgeving is not None and uit_naam != omgeving:
        bevindingen.append(
            waarschuwing(
                "VR-004",
                f"Omgevingsletter {parts.omgeving_deel} in de naam past niet bij omgeving "
                f"{omgeving}.",
                "omgeving",
            )
        )
    return tuple(bevindingen)
