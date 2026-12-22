"""DR-005 t/m DR-010: afleidingen van een VM (PRD §7.2, §15.1)."""

from dataclasses import replace

import pytest

from isk.domain.codes import Niveau, Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.vm import (
    check_domein,
    derive_ad_domain,
    derive_alias,
    derive_domein,
    derive_omgeving,
    derive_os,
    derive_platform,
    derive_tier,
    derive_tier_block_storage,
    platform_for_os,
    propose_server_name,
)
from isk.domain.refdata import Platform, ReferenceData


@pytest.mark.parametrize(
    ("platform", "alias", "omgeving", "kavel", "bestaand", "verwacht"),
    [
        ("MS", "APP", Omgeving.P, "ALGEMEEN", [], "MS-APPP-A01"),
        ("MS", "APP", Omgeving.P, "ALGEMEEN", ["MS-APPP-A01"], "MS-APPP-A02"),
        ("MS", "APP", Omgeving.P, "ALGEMEEN", ["ms-appp-a01", "MS-APPP-A03"], "MS-APPP-A02"),
        ("LX", "DBS", Omgeving.A, "UZI", [], "LX-DBSA-U01"),
    ],
)
def test_dr005_voorstel_met_laagste_vrije_volgnummer(  # noqa: PLR0913, PLR0917 - parametrisatie
    platform: str,
    alias: str,
    omgeving: Omgeving,
    kavel: str,
    bestaand: list[str],
    verwacht: str,
    regelset: Regelset,
) -> None:
    voorstel = propose_server_name(
        platform, alias, omgeving, kavel, bestaande_namen=bestaand, regelset=regelset
    )
    assert voorstel.server_naam == verwacht
    assert voorstel.melding is None


@pytest.mark.parametrize(
    ("platform", "alias", "omgeving"),
    [(None, "APP", Omgeving.P), ("MS", None, Omgeving.P), ("MS", "APP", None)],
)
def test_dr005_ontbrekende_invoer_geeft_geen_voorstel(
    platform: str | None, alias: str | None, omgeving: Omgeving | None, regelset: Regelset
) -> None:
    voorstel = propose_server_name(
        platform, alias, omgeving, "ALGEMEEN", bestaande_namen=[], regelset=regelset
    )
    assert voorstel.server_naam is None
    assert voorstel.melding is None


def test_dr005_kavel_zonder_kavel_letter_geeft_melding(regelset: Regelset) -> None:
    voorstel = propose_server_name(
        "MS", "APP", Omgeving.P, "OT", bestaande_namen=[], regelset=regelset
    )
    assert voorstel.server_naam is None
    assert voorstel.melding == "Kavel heeft geen kavel-letter"


def test_dr005_alle_volgnummers_bezet_geeft_melding(regelset: Regelset) -> None:
    bezet = [f"MS-APPP-A{n:02d}" for n in range(1, 100)]
    voorstel = propose_server_name(
        "MS", "APP", Omgeving.P, "ALGEMEEN", bestaande_namen=bezet, regelset=regelset
    )
    assert voorstel.server_naam is None
    assert voorstel.melding == "Geen vrij volgnummer beschikbaar"


@pytest.mark.parametrize(
    ("naam", "tier"),
    [
        ("MS-WEBP-A01", "FE"),
        ("MS-APPA-A01", "BE"),
        ("LX-DBSP-K01", "DB"),
        ("MS-DBET-A01", "REPORTING"),
        ("MS-BATP-A01", "BATCH"),
    ],
)
def test_dr006_tier_uit_alias(
    naam: str, tier: str, regelset: Regelset, refdata: ReferenceData
) -> None:
    assert derive_tier(naam, regelset, refdata) == tier


@pytest.mark.parametrize("naam", ["MS-XYZP-A01", "MSAPPPA01"])
def test_dr006_onbekende_alias_of_onleesbare_naam_geeft_geen_tier(
    naam: str, regelset: Regelset, refdata: ReferenceData
) -> None:
    assert derive_tier(naam, regelset, refdata) is None


@pytest.mark.parametrize(
    ("naam", "omgeving"),
    [("MS-APPP-A01", Omgeving.P), ("MS-WEBT-A01", Omgeving.T), ("MS-WEBO-A01", Omgeving.O)],
)
def test_dr007_omgeving_uit_naam(naam: str, omgeving: Omgeving, regelset: Regelset) -> None:
    assert derive_omgeving(naam, regelset) is omgeving


@pytest.mark.parametrize("naam", ["MS-APPX-A01", "MSAPPPA01", "MS-WEBOTA-S01"])
def test_dr007_onherkenbaar_omgevingsdeel_geeft_geen_omgeving(
    naam: str, regelset: Regelset
) -> None:
    assert derive_omgeving(naam, regelset) is None


def test_dr007_platform_en_alias_uit_naam(regelset: Regelset, refdata: ReferenceData) -> None:
    assert derive_platform("MS-APPP-A01", regelset, refdata) == "MS"
    assert derive_alias("MS-APPP-A01", regelset) == "APP"
    assert derive_platform("XX-APPP-A01", regelset, refdata) is None
    assert derive_alias("MSAPPPA01", regelset) is None


@pytest.mark.parametrize(("platform", "os"), [("MS", "WINDOWS"), ("LX", "UBUNTU")])
def test_dr008_os_uit_platform(platform: str, os: str, refdata: ReferenceData) -> None:
    assert derive_os(platform, refdata) == os


def test_dr005_platform_volgt_uit_het_os(refdata: ReferenceData) -> None:
    zonder_os = {"ZZ": Platform("ZZ", "Geen VM", None), **refdata.platforms}
    refdata = replace(refdata, platforms=zonder_os)
    assert platform_for_os("WINDOWS", refdata) == "MS"
    assert platform_for_os("UBUNTU", refdata) == "LX"
    assert platform_for_os("ONBEKEND", refdata) is None
    assert platform_for_os(None, refdata) is None


@pytest.mark.parametrize("platform", ["LB", "VA", "NS", "PD", "XX", None])
def test_dr008_platform_zonder_os_koppeling_geeft_geen_os(
    platform: str | None, refdata: ReferenceData
) -> None:
    assert derive_os(platform, refdata) is None


@pytest.mark.parametrize(
    ("kavel", "omgeving", "domein", "ad_domain"),
    [
        ("ALGEMEEN", Omgeving.A, "msa.mhscibg.nl", "MSA"),
        ("ALGEMEEN", Omgeving.O, "mso.mhsrijk.nl", "MSO"),
        ("UZI", Omgeving.T, "uzit.mhscibg.nl", "UZIT"),
        # B-4: OLAV gebruikt de standaarddomeinen, niet de foute template-domeinen oal*.
        ("OLAV", Omgeving.P, "msp.mhscibg.nl", "MSP"),
    ],
)
def test_dr009_domein_en_ad_domain(
    kavel: str, omgeving: Omgeving, domein: str, ad_domain: str, regelset: Regelset
) -> None:
    assert derive_domein(kavel, omgeving, regelset) == domein
    assert derive_ad_domain(domein) == ad_domain


@pytest.mark.parametrize(
    ("kavel", "omgeving"), [("ONBEKEND", Omgeving.A), (None, Omgeving.A), ("ALGEMEEN", None)]
)
def test_dr009_ontbrekend_domein_geeft_geen_waarde(
    kavel: str | None, omgeving: Omgeving | None, regelset: Regelset
) -> None:
    assert derive_domein(kavel, omgeving, regelset) is None
    assert derive_ad_domain(None) is None


def test_dr009_geen_domein_in_kt03_geeft_bevinding_onvolledig(
    regelset: Regelset, refdata: ReferenceData
) -> None:
    bevinding = check_domein("ONBEKEND", Omgeving.A, regelset, refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.ONVOLLEDIG
    assert bevinding.melding == "Geen domein voor kavel ONBEKEND en omgeving Acceptatie"
    assert check_domein("ALGEMEEN", Omgeving.A, regelset, refdata) is None
    assert check_domein(None, Omgeving.A, regelset, refdata) is None


def test_dr010_tier_block_storage_is_standaard_tier1(refdata: ReferenceData) -> None:
    assert derive_tier_block_storage(refdata) == "TIER1"


def test_dr010_zonder_standaard_geen_waarde(refdata: ReferenceData) -> None:
    assert derive_tier_block_storage(replace(refdata, standaardwaarden={})) is None
