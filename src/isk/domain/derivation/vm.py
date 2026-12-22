"""Afleidingen van een VM: DR-005 t/m DR-010."""

from collections.abc import Iterable
from dataclasses import dataclass

from isk.domain.codes import Keuzelijst, Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.server_name import normalize_server_name, parse_server_name
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, onvolledig


@dataclass(frozen=True)
class ServerNameProposal:
    """Resultaat van DR-005.

    Attributes:
        server_naam: Het voorstel, of None.
        melding: Waarom er geen voorstel is, indien van toepassing.
    """

    server_naam: str | None
    melding: str | None = None


def propose_server_name(  # noqa: PLR0913 - DR-005 heeft precies deze zes invoerwaarden.
    platform: str | None,
    alias: str | None,
    omgeving: Omgeving | None,
    kavel_code: str | None,
    *,
    bestaande_namen: Iterable[str],
    regelset: Regelset,
) -> ServerNameProposal:
    """DR-005: stel een Server_naam voor met het laagste vrije volgnummer (NC-01, B-3, A-04).

    Args:
        platform: Gekozen platformcode.
        alias: Gekozen alias (RD-06).
        omgeving: Gekozen omgeving.
        kavel_code: Kavel van het product (KT-01 levert de kavel-letter).
        bestaande_namen: Alle bestaande Server_namen.
        regelset: Regelset van het product.

    Returns:
        Het voorstel, of geen voorstel met (eventueel) een melding.
    """
    if not platform or not alias or omgeving is None:
        return ServerNameProposal(None)
    letter = regelset.kavel_letters.waarden.get(kavel_code or "")
    if letter is None:
        return ServerNameProposal(None, "Kavel heeft geen kavel-letter")
    rule = regelset.server_naam
    bezet = {normalize_server_name(n) for n in bestaande_namen}
    for nummer in range(1, 10**rule.volgnummer_cijfers):
        naam = rule.convention.render(
            {
                "platform": platform,
                "alias": alias,
                "kavel_letter": letter,
                "volgnummer": f"{nummer:0{rule.volgnummer_cijfers}d}",
            },
            omgeving=omgeving,
        )
        if naam is None:
            return ServerNameProposal(None)
        if naam not in bezet:
            return ServerNameProposal(naam)
    return ServerNameProposal(None, "Geen vrij volgnummer beschikbaar")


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


def vm_platforms(refdata: ReferenceData) -> frozenset[str]:
    """DR-005: de platforms waarmee een VM kan worden toegevoegd (FR-041, PRD 1.5).

    Een VM draait een besturingssysteem; RD-10 bevat ook platforms zonder OS-koppeling
    (loadbalancer, virtual appliance, namespace, pod) en dat zijn geen VM's.

    Args:
        refdata: Actuele referentiedata (platforms).

    Returns:
        De platformcodes met een OS-koppeling.
    """
    return frozenset(code for code, p in refdata.platforms.items() if p.os is not None)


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
        kavel_code: Kavel van het (eigenaar-)product; voor O/T niet kavel O&T (B-10).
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
