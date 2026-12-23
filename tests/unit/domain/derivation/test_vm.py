"""DR-005 t/m DR-010: afleidingen van een VM (PRD §7.2, §15.1)."""

from dataclasses import replace

import pytest

from isk.domain.codes import Niveau, Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.vm import (
    ServerNameDerivation,
    check_domein,
    derive_ad_domain,
    derive_alias,
    derive_alias_from_tier,
    derive_domein,
    derive_omgeving,
    derive_os,
    derive_platform,
    derive_server_naam,
    derive_tier,
    derive_tier_block_storage,
    derive_volgnummer,
    normalize_volgnummer,
    platform_for_os,
)
from isk.domain.refdata import Platform, ReferenceData


@pytest.mark.parametrize(
    ("delen", "nummer", "naam"),
    [
        (("MS", "APP", Omgeving.P, "ALGEMEEN"), "01", "MS-APPP-A01"),
        (("MS", "APP", Omgeving.P, "ALGEMEEN"), "17", "MS-APPP-A17"),
        (("LX", "DBS", Omgeving.A, "UZI"), "01", "LX-DBSA-U01"),
    ],
)
def test_dr005_naam_met_handmatig_volgnummer(
    delen: tuple[str, str, Omgeving, str], nummer: str, naam: str, regelset: Regelset
) -> None:
    opbouw = derive_server_naam(*delen, nummer, bestaande_namen=[], regelset=regelset)
    assert (opbouw.server_naam, opbouw.bezet, opbouw.melding) == (naam, False, None)


@pytest.mark.parametrize(
    ("nummer", "bezet"), [("01", True), ("02", False), ("03", True), (None, False)]
)
def test_dr005_controle_of_het_volgnummer_vrij_is(
    nummer: str | None, bezet: bool, regelset: Regelset
) -> None:
    opbouw = derive_server_naam(
        "MS",
        "APP",
        Omgeving.P,
        "ALGEMEEN",
        nummer,
        bestaande_namen=["ms-appp-a01", "MS-APPP-A03", "MS-WEBP-A02"],
        regelset=regelset,
    )
    assert (opbouw.bezet, opbouw.vrij_volgnummer) == (bezet, "02")
    assert opbouw.voorlopig == "MS-APPP-A00"


@pytest.mark.parametrize(
    ("platform", "alias", "omgeving"),
    [(None, "APP", Omgeving.P), ("MS", None, Omgeving.P), ("MS", "APP", None)],
)
def test_dr005_ontbrekende_invoer_geeft_geen_naam(
    platform: str | None, alias: str | None, omgeving: Omgeving | None, regelset: Regelset
) -> None:
    opbouw = derive_server_naam(
        platform, alias, omgeving, "ALGEMEEN", "01", bestaande_namen=[], regelset=regelset
    )
    assert opbouw == ServerNameDerivation()


def test_dr005_kavel_zonder_kavel_letter_geeft_melding(regelset: Regelset) -> None:
    opbouw = derive_server_naam(
        "MS", "APP", Omgeving.P, "OT", "01", bestaande_namen=[], regelset=regelset
    )
    assert (opbouw.server_naam, opbouw.melding) == (None, "Kavel heeft geen kavel-letter")


def test_dr005_alle_volgnummers_bezet(regelset: Regelset) -> None:
    namen = [f"MS-APPP-A{n:02d}" for n in range(1, 100)]
    opbouw = derive_server_naam(
        "MS", "APP", Omgeving.P, "ALGEMEEN", "50", bestaande_namen=namen, regelset=regelset
    )
    assert (opbouw.bezet, opbouw.vrij_volgnummer) == (True, None)


@pytest.mark.parametrize(
    ("invoer", "verwacht"),
    [("1", "01"), (" 07 ", "07"), ("99", "99"), ("0", None), ("00", None)]
    + [("100", None), ("A1", None), ("²", None), ("-1", None), ("", None), (None, None)],
)
def test_dr005_volgnummer_wordt_aangevuld_of_afgekeurd(
    invoer: str | None, verwacht: str | None
) -> None:
    assert normalize_volgnummer(invoer, 2) == verwacht


@pytest.mark.parametrize(
    ("naam", "nummer"), [("MS-DBSP-A03", "03"), ("LX-XYZT-K12", "12"), ("AFWIJKEND", None)]
)
def test_dr005_volgnummer_uit_getypte_naam(
    naam: str, nummer: str | None, regelset: Regelset
) -> None:
    assert derive_volgnummer(naam, regelset) == nummer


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


@pytest.mark.parametrize(
    ("alias", "tier"),
    [("WEB", "FE"), ("APP", "BE"), ("DBS", "DB"), ("DBE", "REPORTING"), ("BAT", "BATCH")],
)
def test_dr006_rol_volgt_uit_de_tier(alias: str, tier: str, refdata: ReferenceData) -> None:
    assert derive_alias_from_tier(tier, refdata) == alias


@pytest.mark.parametrize("tier", [None, "ONZIN"])
def test_dr006_zonder_bekende_tier_is_er_geen_rol(tier: str | None, refdata: ReferenceData) -> None:
    assert derive_alias_from_tier(tier, refdata) is None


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
