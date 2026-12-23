"""Afleidingen van een VM: DR-005 t/m DR-010."""

from collections.abc import Iterable
from dataclasses import dataclass

from isk.domain.codes import Keuzelijst, Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.server_name import normalize_server_name, parse_server_name
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, onvolledig


@dataclass(frozen=True)
class ServerNameDerivation:
    """Resultaat van DR-005.

    Attributes:
        server_naam: De samengestelde naam, of None zolang er invoer ontbreekt.
        bezet: True als de samengestelde naam al bestaat; het volgnummer is dan niet vrij.
        vrij_volgnummer: Het laagste vrije volgnummer, als hulp bij het invullen.
        voorlopig: De naam met volgnummer 0, om de andere velden alvast af te leiden.
        melding: Waarom er geen naam is te maken, indien van toepassing.
        ontbreekt: De velden die de gebruiker daarvoor nog moet invullen.
    """

    server_naam: str | None = None
    bezet: bool = False
    vrij_volgnummer: str | None = None
    voorlopig: str | None = None
    melding: str | None = None
    ontbreekt: tuple[str, ...] = ()


def normalize_volgnummer(tekst: str | None, cijfers: int) -> str | None:
    """DR-005: vul een ingevoerd volgnummer aan met voorloopnullen (NC-01).

    Args:
        tekst: De invoer, bijv. `1`.
        cijfers: Het aantal cijfers uit de regelset.

    Returns:
        Bijv. `01`, of None als de invoer geen getal vanaf 1 is of te lang is.
    """
    schoon = (tekst or "").strip()
    if not (schoon.isascii() and schoon.isdigit()) or len(schoon) > cijfers or int(schoon) == 0:
        return None
    return schoon.zfill(cijfers)


def derive_server_naam(  # noqa: PLR0913 - DR-005 heeft precies deze zeven invoerwaarden.
    platform: str | None,
    alias: str | None,
    omgeving: Omgeving | None,
    kavel_code: str | None,
    volgnummer: str | None,
    *,
    bestaande_namen: Iterable[str],
    regelset: Regelset,
) -> ServerNameDerivation:
    """DR-005: stel Server_naam samen met het handmatige volgnummer (NC-01, B-3, besluit 1.8).

    Args:
        platform: Platformcode bij het OS (`platform_for_os`).
        alias: Gekozen alias (RD-06).
        omgeving: Gekozen omgeving.
        kavel_code: Kavel van het product (KT-01 levert de kavel-letter).
        volgnummer: Het genormaliseerde volgnummer, of None als het ontbreekt.
        bestaande_namen: Alle bestaande Server_namen.
        regelset: Regelset van het product.

    Returns:
        De naam met de controle of hij vrij is, of een melding waarom er geen naam is.
    """
    if not platform or not alias or omgeving is None:
        return ServerNameDerivation()
    letter = regelset.kavel_letters.waarden.get(kavel_code or "")
    if letter is None:
        return ServerNameDerivation(melding="Kavel heeft geen kavel-letter")
    rule = regelset.server_naam

    def naam(nummer: str) -> str | None:
        waarden = {
            "platform": platform,
            "alias": alias,
            "kavel_letter": letter,
            "volgnummer": nummer,
        }
        return rule.convention.render(waarden, omgeving=omgeving)

    bezet = {normalize_server_name(n) for n in bestaande_namen}
    nummers = (f"{n:0{rule.volgnummer_cijfers}d}" for n in range(1, 10**rule.volgnummer_cijfers))
    samengesteld = naam(volgnummer) if volgnummer else None
    return ServerNameDerivation(
        server_naam=samengesteld,
        bezet=samengesteld in bezet,
        vrij_volgnummer=next((n for n in nummers if naam(n) not in bezet), None),
        voorlopig=naam("0" * rule.volgnummer_cijfers),
    )


def derive_tier(server_naam: str, regelset: Regelset, refdata: ReferenceData) -> str | None:
    """DR-006: Tier uit het ALIAS-deel van Server_naam (RD-06, B-3).

    Args:
        server_naam: De servernaam.
        regelset: Regelset van het product (NC-01).
        refdata: Actuele referentiedata (serverrollen).

    Returns:
        De Tier-code, of None als de naam niet ontleedbaar is of de alias geen Tier heeft.
    """
    parts = parse_server_name(server_naam, regelset.server_naam)
    rol = refdata.serverrollen.get(parts.alias) if parts else None
    return rol.tier if rol else None


def match_role_and_tier(
    alias: str | None, tier: str | None, gewijzigd: str | None, refdata: ReferenceData
) -> tuple[str | None, str | None]:
    """DR-006: houd rol en Tier bij elkaar; bij elke rol hoort één Tier en omgekeerd (RD-06).

    Args:
        alias: De gekozen rol.
        tier: De gekozen Tier.
        gewijzigd: Het laatst gekozen veld (`alias` of `tier`); dat bepaalt het andere. Is het
            geen van beide, dan wordt alleen een leeg veld ingevuld.
        refdata: Actuele referentiedata (serverrollen).

    Returns:
        De rol en de Tier. Een rol zonder Tier in de referentiedata laat de Tier staan.
    """
    rol = refdata.serverrollen.get(alias or "")
    if alias and (rol is None or rol.tier is None):
        return alias, tier
    if gewijzigd == "alias" or (gewijzigd != "tier" and tier is None):
        return alias, rol.tier if rol else None
    if gewijzigd == "tier" or alias is None:
        rollen = [r.alias for r in refdata.serverrollen.values() if tier and r.tier == tier]
        return rollen[0] if len(rollen) == 1 else None, tier
    return alias, tier


def derive_omgeving(server_naam: str, regelset: Regelset) -> Omgeving | None:
    """DR-007: Omgeving uit het OMGEVING-deel van Server_naam (B-3, v2 §3.3).

    Args:
        server_naam: De servernaam.
        regelset: Regelset van het product (NC-01).

    Returns:
        De omgeving, of None als het omgevingsdeel niet herkenbaar is; dan blijft de omgeving
        van het tabblad gelden (status `overschreven`) en volgt VR-004.
    """
    parts = parse_server_name(server_naam, regelset.server_naam)
    if parts is None:
        return None
    return regelset.server_naam.convention.omgeving_for_value(parts.omgeving_deel)


def derive_platform(server_naam: str, regelset: Regelset, refdata: ReferenceData) -> str | None:
    """DR-007: systeemveld `platform` uit Server_naam.

    Args:
        server_naam: De servernaam.
        regelset: Regelset van het product (NC-01).
        refdata: Actuele referentiedata (platforms).

    Returns:
        De platformcode als die in RD-10 staat, anders None.
    """
    parts = parse_server_name(server_naam, regelset.server_naam)
    return parts.platform if parts and parts.platform in refdata.platforms else None


def derive_alias(server_naam: str, regelset: Regelset) -> str | None:
    """DR-007: systeemveld `alias` uit Server_naam.

    Args:
        server_naam: De servernaam.
        regelset: Regelset van het product (NC-01).

    Returns:
        De alias, of None als de naam niet ontleedbaar is.
    """
    parts = parse_server_name(server_naam, regelset.server_naam)
    return parts.alias if parts else None


def platform_for_os(os: str | None, refdata: ReferenceData) -> str | None:
    """DR-005: het platform voor Server_naam bij een gekozen OS (omgekeerde van DR-008).

    Args:
        os: De OS-code.
        refdata: Actuele referentiedata (platforms).

    Returns:
        De eerste platformcode in RD-10 met dit OS, of None als die er niet is.
    """
    if os is None:
        return None
    return next((code for code, p in refdata.platforms.items() if p.os == os), None)


def derive_os(platform: str | None, refdata: ReferenceData) -> str | None:
    """DR-008: OS uit het platform (v2 §3.3, Q-02, A-05).

    Args:
        platform: Platformcode van de VM.
        refdata: Actuele referentiedata (platforms).

    Returns:
        De OS-code, of None bij een platform zonder OS-koppeling of een onbekend platform.
    """
    gevonden = refdata.platforms.get(platform) if platform else None
    return gevonden.os if gevonden else None


def derive_domein(
    kavel_code: str | None, omgeving: Omgeving | None, regelset: Regelset
) -> str | None:
    """DR-009: domein (FQDN) bij kavel en omgeving via KT-02 en KT-03 (B-4, B-10).

    Args:
        kavel_code: Kavel van het product; voor O/T niet kavel O&T (B-10).
        omgeving: Omgeving van de VM of het object.
        regelset: Regelset van het product.

    Returns:
        Het domein, of None als KT-02 of KT-03 geen waarde heeft.
    """
    if kavel_code is None or omgeving is None:
        return None
    groep = regelset.domeingroepen.waarden.get(kavel_code)
    return regelset.domeinen.waarden.get((groep, omgeving)) if groep else None


def derive_ad_domain(domein: str | None) -> str | None:
    """DR-009: AD_domain = het eerste label van het domein in hoofdletters (AR-7).

    Args:
        domein: Het domein (FQDN).

    Returns:
        Bijv. `MSA` bij `msa.mhscibg.nl`, of None.
    """
    return domein.split(".", 1)[0].upper() if domein else None


def check_domein(
    kavel_code: str | None, omgeving: Omgeving | None, regelset: Regelset, refdata: ReferenceData
) -> Bevinding | None:
    """DR-009: bevinding Onvolledig als KT-03 geen domein heeft voor kavel en omgeving.

    Args:
        kavel_code: Kavel van het product.
        omgeving: Omgeving van het object.
        regelset: Regelset van het product.
        refdata: Actuele referentiedata (labels).

    Returns:
        De bevinding, of None als er een domein is of de invoer nog ontbreekt.
    """
    if kavel_code is None or omgeving is None or derive_domein(kavel_code, omgeving, regelset):
        return None
    kavel = refdata.kavels.get(kavel_code)
    label = kavel.label if kavel else kavel_code
    return onvolledig(
        "DR-009",
        f"Geen domein voor kavel {label} en omgeving {refdata.omgeving_label(omgeving)}",
        "ad_domain",
    )


def derive_tier_block_storage(refdata: ReferenceData) -> str | None:
    """DR-010: Tier_block_storage = de standaardwaarde van de keuzelijst (v2 §3.3).

    Args:
        refdata: Actuele referentiedata (standaardwaarden).

    Returns:
        De standaardcode (beginwaarde TIER1), of None als er geen standaard is.
    """
    return refdata.standaardwaarden.get(Keuzelijst.TIER_BLOCK_STORAGE)
