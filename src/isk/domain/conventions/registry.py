"""Placeholdercatalogus, controle en inlezen van conventie- en KT-definities (§8.3, FR-082).

Een definitie is de inhoud van `naamgevingsregel_versie.definitie_json` (PRD §6.3.3), al
ingelezen als Python-structuur. Dit module zet die om naar domeinobjecten en controleert dat
elk sjabloon alleen toegestane placeholders gebruikt, de accolades in balans zijn en elke
verplichte variant aanwezig is.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import product

from isk.domain.codes import DatabaseRol, Hoofdletters, Omgeving, RegelCode, TierCode
from isk.domain.conventions.convention import Convention, Variant
from isk.domain.conventions.regelset import DomeinTabel, Koppeltabel, Regelset
from isk.domain.conventions.server_name import (
    GeweigerdeWaarde,
    GeweigerdPatroon,
    ServerNameRule,
    Uitzondering,
)
from isk.domain.conventions.template import placeholders
from isk.domain.errors import ConventionError

type Definitie = Mapping[str, object]


@dataclass(frozen=True)
class ConventionSpec:
    """Wat een conventie mag en moet (placeholdercatalogus §8.3.2).

    Attributes:
        placeholders: Toegestane placeholders.
        omgevingen: Omgevingen waarvoor een variant verplicht is.
        suffix: Of varianten met én zonder suffix verplicht zijn.
        per_rol: Of een variant voor één Database_rol mag gelden.
        tiers: Tier-codes waarvoor een tierwaarde verplicht is.
    """

    placeholders: frozenset[str]
    omgevingen: frozenset[Omgeving]
    suffix: bool = False
    per_rol: bool = False
    tiers: frozenset[str] = frozenset()


_OTAP = frozenset(Omgeving)
_AP = frozenset({Omgeving.A, Omgeving.P})

SPECS: Mapping[RegelCode, ConventionSpec] = {
    RegelCode.NC_01: ConventionSpec(
        frozenset({"platform", "alias", "omgeving", "kavel_letter", "volgnummer"}), _OTAP
    ),
    RegelCode.NC_02: ConventionSpec(frozenset({"product_code", "context", "domein"}), _OTAP),
    RegelCode.NC_03: ConventionSpec(frozenset({"product_code", "context", "domein"}), _OTAP),
    RegelCode.NC_04: ConventionSpec(
        frozenset({"product_code", "omgeving", "tier"}),
        _AP,
        tiers=frozenset({TierCode.FE, TierCode.BE}),
    ),
    RegelCode.NC_05: ConventionSpec(
        frozenset({"product_code", "omgeving", "suffix"}), _OTAP, suffix=True, per_rol=True
    ),
    RegelCode.NC_06: ConventionSpec(frozenset({"product_code", "suffix"}), _AP, suffix=True),
    RegelCode.NC_07: ConventionSpec(
        frozenset({"product_code", "omgeving", "suffix"}), _AP, suffix=True
    ),
    RegelCode.NC_08: ConventionSpec(frozenset({"product_code", "context", "omgeving"}), _OTAP),
    RegelCode.NC_09: ConventionSpec(frozenset({"product_code", "omgeving"}), _OTAP),
}
"""§8.3.2: toegestane placeholders en verplichte varianten per conventie."""


def _variant_problems(code: RegelCode, variant: Variant, spec: ConventionSpec) -> list[str]:
    problems: list[str] = []
    try:
        names = set(placeholders(variant.sjabloon))
    except ConventionError as exc:
        return [str(exc)]
    onbekend = sorted(names - spec.placeholders)
    if onbekend:
        lijst = ", ".join(f"{{{n}}}" for n in onbekend)
        problems.append(f"{code}: onbekende placeholder(s) {lijst} in '{variant.sjabloon}'.")
    if "suffix" in names and variant.suffix is not True:
        problems.append(f"{code}: '{variant.sjabloon}' gebruikt {{suffix}} zonder suffixvariant.")
    if variant.database_rol is not None and not spec.per_rol:
        problems.append(f"{code}: '{variant.sjabloon}' mag niet per Database_rol gelden.")
    return problems


def _coverage_problems(convention: Convention, spec: ConventionSpec) -> list[str]:
    problems: list[str] = []
    suffixen: tuple[bool | None, ...] = (False, True) if spec.suffix else (None,)
    rollen: tuple[DatabaseRol | None, ...] = tuple(DatabaseRol) if spec.per_rol else (None,)
    for omgeving, met_suffix, rol in product(sorted(spec.omgevingen), suffixen, rollen):
        variant = convention.select(omgeving, None, met_suffix, rol)
        soort = "" if met_suffix is None else (" met suffix" if met_suffix else " zonder suffix")
        soort += f" bij {rol}" if rol else ""
        if variant is None:
            problems.append(f"{convention.code}: geen variant voor {omgeving}{soort}.")
        elif "omgeving" in placeholders(variant.sjabloon) and (
            omgeving not in convention.omgevingswaarden
        ):
            problems.append(f"{convention.code}: geen omgevingswaarde voor {omgeving}.")
    for tier in sorted(spec.tiers):
        if tier not in convention.tierwaarden:
            problems.append(f"{convention.code}: geen tierwaarde voor {tier}.")
    return problems


def validate_convention(convention: Convention) -> None:
    """FR-082: controleer placeholders, accolades en verplichte varianten van een conventie.

    Args:
        convention: De conventie.

    Raises:
        ConventionError: met alle gevonden problemen in één melding.
    """
    spec = SPECS[convention.code]
    problems: list[str] = []
    if not convention.varianten:
        problems.append(f"{convention.code}: geen varianten.")
    for variant in convention.varianten:
        problems.extend(_variant_problems(convention.code, variant, spec))
    if not problems:
        problems.extend(_coverage_problems(convention, spec))
    if problems:
        raise ConventionError(" ".join(problems))


def _field(data: Definitie, key: str) -> object:
    if key not in data:
        raise ConventionError(f"Veld '{key}' ontbreekt in de definitie.")
    return data[key]


def _str(data: Definitie, key: str) -> str:
    value = _field(data, key)
    if not isinstance(value, str):
        raise ConventionError(f"Veld '{key}' moet tekst zijn.")
    return value


def _optional_str(data: Definitie, key: str) -> str | None:
    return _str(data, key) if data.get(key) is not None else None


def _list(data: Definitie, key: str) -> list[object]:
    value = data.get(key, [])
    if not isinstance(value, list):
        raise ConventionError(f"Veld '{key}' moet een lijst zijn.")
    return value


def _mapping(value: object, wat: str) -> Definitie:
    if not isinstance(value, Mapping):
        raise ConventionError(f"{wat} moet een object zijn.")
    return value


def _str_mapping(data: Definitie, key: str) -> dict[str, str]:
    raw = _mapping(data.get(key, {}), f"Veld '{key}'")
    if not all(isinstance(v, str) for v in raw.values()):
        raise ConventionError(f"Veld '{key}' mag alleen tekstwaarden bevatten.")
    return {str(k): str(v) for k, v in raw.items()}


def _omgeving(value: object) -> Omgeving:
    try:
        return Omgeving(str(value))
    except ValueError:
        raise ConventionError(f"Onbekende omgeving '{value}'.") from None


def _database_rol(data: Definitie) -> DatabaseRol | None:
    waarde = _optional_str(data, "database_rol")
    try:
        return DatabaseRol(waarde) if waarde is not None else None
    except ValueError:
        raise ConventionError(f"Onbekende Database_rol '{waarde}'.") from None


def _parse_variant(raw: object) -> Variant:
    data = _mapping(raw, "Een variant")
    omgevingen = data.get("omgevingen")
    if omgevingen is not None and not isinstance(omgevingen, list):
        raise ConventionError("Veld 'omgevingen' moet een lijst zijn.")
    suffix = data.get("suffix")
    if suffix is not None and not isinstance(suffix, bool):
        raise ConventionError("Veld 'suffix' moet waar of onwaar zijn.")
    return Variant(
        sjabloon=_str(data, "sjabloon"),
        omgevingen=None if omgevingen is None else frozenset(_omgeving(o) for o in omgevingen),
        context=_optional_str(data, "context"),
        suffix=suffix,
        database_rol=_database_rol(data),
    )


def _hoofdletters(data: Definitie) -> Hoofdletters:
    try:
        return Hoofdletters(_str(data, "hoofdletters"))
    except ValueError:
        raise ConventionError(
            f"Onbekende hoofdletterinstelling '{data['hoofdletters']}'."
        ) from None


def parse_convention(code: RegelCode, versie: int, definitie: Definitie) -> Convention:
    """Lees een conventiedefinitie (NC-01 t/m NC-09) in en controleer haar (FR-082).

    Args:
        code: Code van de conventie.
        versie: Versienummer.
        definitie: De ingelezen `definitie_json`.

    Returns:
        De conventie.

    Raises:
        ConventionError: als de definitie ongeldig is.
    """
    convention = Convention(
        code=code,
        versie=versie,
        hoofdletters=_hoofdletters(definitie),
        varianten=tuple(_parse_variant(v) for v in _list(definitie, "varianten")),
        omgevingswaarden={
            _omgeving(k): v for k, v in _str_mapping(definitie, "omgevingswaarden").items()
        },
        tierwaarden=_str_mapping(definitie, "tierwaarden"),
    )
    validate_convention(convention)
    return convention


def _regex(patroon: str) -> str:
    try:
        re.compile(patroon)
    except re.error as exc:
        raise ConventionError(f"Ongeldige reguliere expressie '{patroon}': {exc}.") from None
    return patroon


def _volgnummer_cijfers(validatie: Definitie) -> int:
    cijfers = _field(validatie, "volgnummer_cijfers")
    if not isinstance(cijfers, int) or isinstance(cijfers, bool) or cijfers < 1:
        raise ConventionError("Veld 'volgnummer_cijfers' moet een positief geheel getal zijn.")
    return cijfers


def parse_server_name_rule(versie: int, definitie: Definitie) -> ServerNameRule:
    """FR-086: lees de NC-01-definitie in (conventie plus validatieregel).

    Args:
        versie: Versienummer.
        definitie: De ingelezen `definitie_json` met de sleutel `validatie`.

    Returns:
        De servernaamregel.

    Raises:
        ConventionError: als de definitie ongeldig is.
    """
    convention = parse_convention(RegelCode.NC_01, versie, definitie)
    if len(convention.varianten) != 1:
        raise ConventionError("NC-01 heeft precies één variant.")
    validatie = _mapping(_field(definitie, "validatie"), "Veld 'validatie'")
    platforms = [str(p) for p in _list(validatie, "platforms")]
    omgevingen = [
        _mapping(r, "Geweigerde omgeving") for r in _list(validatie, "geweigerde_omgevingen")
    ]
    patronen = [_mapping(r, "Geweigerd patroon") for r in _list(validatie, "geweigerde_patronen")]
    uitzonderingen = [_mapping(r, "Uitzondering") for r in _list(validatie, "uitzonderingen")]
    return ServerNameRule(
        convention=convention,
        platforms=frozenset(platforms),
        geweigerde_omgevingen=tuple(
            GeweigerdeWaarde(_str(r, "waarde"), _str(r, "melding")) for r in omgevingen
        ),
        geweigerde_patronen=tuple(
            GeweigerdPatroon(_str(r, "naam"), _regex(_str(r, "patroon")), _str(r, "melding"))
            for r in patronen
        ),
        volgnummer_cijfers=_volgnummer_cijfers(validatie),
        uitzonderingen=tuple(
            Uitzondering(_str(r, "naam"), _regex(_str(r, "patroon")), _str(r, "toelichting"))
            for r in uitzonderingen
        ),
    )


_KT_KOLOMMEN: Mapping[RegelCode, tuple[str, str]] = {
    RegelCode.KT_01: ("kavel", "letter"),
    RegelCode.KT_02: ("kavel", "domeingroep"),
    RegelCode.KT_04: ("context", "segment"),
}


def parse_koppeltabel(code: RegelCode, versie: int, definitie: Definitie) -> Koppeltabel:
    """Lees KT-01, KT-02 of KT-04 in (`{"rijen": [{"kavel": ..., "letter": ...}, ...]}`).

    Args:
        code: KT-01, KT-02 of KT-04.
        versie: Versienummer.
        definitie: De ingelezen `definitie_json`.

    Returns:
        De koppeltabel.

    Raises:
        ConventionError: bij een ongeldige definitie of een dubbele sleutel.
    """
    sleutel, kolom = _KT_KOLOMMEN[code]
    waarden: dict[str, str] = {}
    for raw in _list(definitie, "rijen"):
        rij = _mapping(raw, "Een rij")
        key = _str(rij, sleutel)
        if key in waarden:
            raise ConventionError(f"{code}: dubbele rij voor '{key}'.")
        waarden[key] = _str(rij, kolom)
    return Koppeltabel(code, versie, waarden)


def parse_domeintabel(versie: int, definitie: Definitie) -> DomeinTabel:
    """Lees KT-03 in (`{"rijen": [{"domeingroep": ..., "omgeving": ..., "domein": ...}]}`).

    Args:
        versie: Versienummer.
        definitie: De ingelezen `definitie_json`.

    Returns:
        De domeintabel.

    Raises:
        ConventionError: bij een ongeldige definitie of een dubbele rij.
    """
    waarden: dict[tuple[str, Omgeving], str] = {}
    for raw in _list(definitie, "rijen"):
        rij = _mapping(raw, "Een rij")
        key = (_str(rij, "domeingroep"), _omgeving(_field(rij, "omgeving")))
        if key in waarden:
            raise ConventionError(f"KT-03: dubbele rij voor {key[0]} en {key[1]}.")
        waarden[key] = _str(rij, "domein")
    return DomeinTabel(RegelCode.KT_03, versie, waarden)


def parse_regelset(definities: Mapping[RegelCode, tuple[int, Definitie]]) -> Regelset:
    """Bouw een regelset uit de vastgelegde versies van alle NC's en KT's (FR-085).

    Args:
        definities: Per regelcode het versienummer en de ingelezen `definitie_json`.

    Returns:
        De regelset.

    Raises:
        ConventionError: als een regel ontbreekt of een definitie ongeldig is.
    """
    ontbrekend = sorted(set(RegelCode) - set(definities))
    if ontbrekend:
        raise ConventionError(f"Regelset onvolledig: {', '.join(ontbrekend)} ontbreekt.")

    def tabel(code: RegelCode) -> Koppeltabel:
        return parse_koppeltabel(code, *definities[code])

    conventies: dict[RegelCode, Convention] = {
        code: parse_convention(code, *definities[code])
        for code in SPECS
        if code is not RegelCode.NC_01
    }
    return Regelset(
        server_naam=parse_server_name_rule(*definities[RegelCode.NC_01]),
        conventies=conventies,
        kavel_letters=tabel(RegelCode.KT_01),
        domeingroepen=tabel(RegelCode.KT_02),
        domeinen=parse_domeintabel(*definities[RegelCode.KT_03]),
        endpoint_segmenten=tabel(RegelCode.KT_04),
    )
