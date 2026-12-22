"""NC-01 servernaamvalidatie: VR-004 en VR-020 (PRD §15.1)."""

from typing import Any

import pytest

from isk.domain.codes import Niveau, Omgeving, RegelCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.registry import parse_server_name_rule
from isk.domain.conventions.server_name import (
    check_server_name,
    is_conform,
    normalize_server_name,
    parse_server_name,
)

DEVO = "DEVO-machines (ontwikkelwerkplekken) horen niet in een ISK."
OTA = "Servers met omgevingsdeel OTA horen normaal niet bij een product."
BEHEER = "Servers in het beheerdomein (omgevingsletter B) vallen buiten de ISK."


@pytest.mark.parametrize(
    ("naam", "omgeving"),
    [
        ("MS-APPP-A01", Omgeving.P),
        ("MS-WEBO-A01", Omgeving.O),
        ("LX-DBSA-K01", Omgeving.A),
        ("MS-DBET-U01", Omgeving.T),
        ("ms-appp-a01", Omgeving.P),
        ("MS-XYZP-A01", Omgeving.P),
    ],
)
def test_nc01_conforme_naam_geeft_geen_bevinding(
    naam: str, omgeving: Omgeving, regelset: Regelset
) -> None:
    assert is_conform(naam, regelset.server_naam)
    assert check_server_name(naam, omgeving, regelset.server_naam) == ()


def test_nc01_a04_naam_wordt_naar_hoofdletters_genormaliseerd() -> None:
    assert normalize_server_name(" ms-appp-a01 ") == "MS-APPP-A01"


def test_nc01_naam_wordt_in_delen_ontleed(regelset: Regelset) -> None:
    parts = parse_server_name("MS-APPP-A01", regelset.server_naam)
    assert parts is not None
    assert (parts.platform, parts.alias, parts.omgeving_deel) == ("MS", "APP", "P")
    assert (parts.kavel_letter, parts.volgnummer) == ("A", "01")


@pytest.mark.parametrize(
    ("naam", "melding"),
    [
        ("MS-DEVO-001", DEVO),
        ("MS-DEVO-U01", DEVO),
        ("MS-WEBOTA-S01", OTA),
        ("MS-APPB-A01", BEHEER),
    ],
)
def test_vr020_servers_buiten_de_isk_geven_een_waarschuwing(
    naam: str, melding: str, regelset: Regelset
) -> None:
    bevindingen = check_server_name(naam, Omgeving.P, regelset.server_naam)
    assert [(b.regel, b.niveau, b.melding) for b in bevindingen] == [
        ("VR-020", Niveau.WAARSCHUWING, melding)
    ]


@pytest.mark.parametrize("naam", ["MS-DEVO-0012", "MS-DEVA-001", "MS-DEVP-A01"])
def test_vr020_namen_die_er_op_lijken_geven_geen_vr020(naam: str, regelset: Regelset) -> None:
    bevindingen = check_server_name(naam, Omgeving.P, regelset.server_naam)
    assert all(b.regel != "VR-020" for b in bevindingen)


@pytest.mark.parametrize(
    "naam", ["MS-APPP-A1", "XX-APPP-A01", "MS-APPX-A01", "MSAPPPA01", "MS-APPP-A001"]
)
def test_vr004_afwijkende_naam_is_toegestaan_met_waarschuwing(
    naam: str, regelset: Regelset
) -> None:
    bevindingen = check_server_name(naam, Omgeving.P, regelset.server_naam)
    assert [(b.regel, b.niveau) for b in bevindingen] == [("VR-004", Niveau.WAARSCHUWING)]
    assert bevindingen[0].melding == (
        f"Server_naam {naam} wijkt af van de servernaamconventie (bijv. MS-APPP-A01)."
    )


def test_vr004_omgevingsletter_past_niet_bij_gekozen_omgeving(regelset: Regelset) -> None:
    bevindingen = check_server_name("MS-APPP-A01", Omgeving.A, regelset.server_naam)
    assert [b.melding for b in bevindingen] == [
        "Omgevingsletter P in de naam past niet bij omgeving A."
    ]


def test_vr004_niet_ontleedbare_naam_is_niet_te_ontleden(regelset: Regelset) -> None:
    assert parse_server_name("MSAPPPA01", regelset.server_naam) is None


def test_fr086_uitzondering_maakt_afwijkende_naam_conform(
    definities: dict[RegelCode, tuple[int, dict[str, Any]]],
) -> None:
    definitie = definities[RegelCode.NC_01][1]
    definitie["validatie"]["uitzonderingen"] = [
        {"naam": "Legacy", "patroon": r"^LEGACY\d+$", "toelichting": "oude server"}
    ]
    rule = parse_server_name_rule(2, definitie)
    assert is_conform("legacy01", rule)
    assert check_server_name("LEGACY01", Omgeving.P, rule) == ()
    assert not is_conform("LEGACY", rule)
