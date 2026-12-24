"""Inlezen en controleren van conventies en koppeltabellen (FR-082, FR-085, FR-086, §15.1)."""

from typing import Any

import pytest

from isk.domain.codes import DatabaseRol, Hoofdletters, Omgeving, RegelCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.registry import (
    parse_convention,
    parse_domeintabel,
    parse_koppeltabel,
    parse_regelset,
    parse_server_name_rule,
)
from isk.domain.errors import ConventionError

type Definities = dict[RegelCode, tuple[int, dict[str, Any]]]


def test_fr085_regelset_versie_1_wordt_ingelezen(regelset: Regelset) -> None:
    assert regelset.versies() == dict.fromkeys(sorted(RegelCode), 1)
    assert regelset.convention(RegelCode.NC_02).hoofdletters is Hoofdletters.LOWER
    assert regelset.kavel_letters.waarden["UZI"] == "U"
    assert regelset.domeinen.waarden[("UZI", Omgeving.A)] == "uzia.mhscibg.nl"
    assert regelset.endpoint_segmenten.waarden["SYSTEEMZOEK"] == "systeemzoek"


def test_fr085_regelset_met_ontbrekende_regel_wordt_geweigerd(definities: Definities) -> None:
    del definities[RegelCode.NC_09]
    with pytest.raises(ConventionError, match="NC-09 ontbreekt"):
        parse_regelset(definities)


def test_regelset_onbekende_conventie_opvragen_geeft_fout(regelset: Regelset) -> None:
    leeg = Regelset(
        regelset.server_naam,
        {},
        regelset.kavel_letters,
        regelset.domeingroepen,
        regelset.domeinen,
        regelset.endpoint_segmenten,
    )
    with pytest.raises(ConventionError, match="NC-03 ontbreekt"):
        leeg.convention(RegelCode.NC_03)


def test_fr082_onbekende_placeholder_geeft_fout(definities: Definities) -> None:
    definitie = definities[RegelCode.NC_03][1]
    definitie["varianten"] = [{"sjabloon": "{product_code}-app-{kavel_letter}.{domein}"}]
    with pytest.raises(ConventionError, match=r"onbekende placeholder\(s\) \{kavel_letter\}"):
        parse_convention(RegelCode.NC_03, 2, definitie)


def test_fr082_ongebalanceerde_accolades_geven_fout(definities: Definities) -> None:
    definitie = definities[RegelCode.NC_03][1]
    definitie["varianten"] = [{"sjabloon": "{product_code-app.{domein}"}]
    with pytest.raises(ConventionError, match="niet in balans|Geneste"):
        parse_convention(RegelCode.NC_03, 2, definitie)


def test_fr082_ontbrekende_variant_voor_een_omgeving_geeft_fout(definities: Definities) -> None:
    definitie = definities[RegelCode.NC_02][1]
    definitie["varianten"] = definitie["varianten"][:1]
    with pytest.raises(ConventionError, match="geen variant voor A"):
        parse_convention(RegelCode.NC_02, 2, definitie)


def test_fr082_ontbrekende_suffixvariant_geeft_fout(definities: Definities) -> None:
    definitie = definities[RegelCode.NC_05][1]
    definitie["varianten"] = definitie["varianten"][:1]
    with pytest.raises(ConventionError, match="met suffix"):
        parse_convention(RegelCode.NC_05, 2, definitie)


def test_fr082_suffix_in_variant_zonder_suffix_geeft_fout(definities: Definities) -> None:
    definitie = definities[RegelCode.NC_06][1]
    definitie["varianten"][0]["sjabloon"] = "{product_code}_{suffix}_AG"
    with pytest.raises(ConventionError, match="zonder suffixvariant"):
        parse_convention(RegelCode.NC_06, 2, definitie)


def test_fr082_ontbrekende_omgevings_of_tierwaarde_geeft_fout(definities: Definities) -> None:
    definitie = definities[RegelCode.NC_04][1]
    definitie["omgevingswaarden"] = {"A": "acceptatie"}
    definitie["tierwaarden"] = {"FE": "fe"}
    with pytest.raises(ConventionError) as exc:
        parse_convention(RegelCode.NC_04, 2, definitie)
    assert "geen omgevingswaarde voor P" in str(exc.value)
    assert "geen tierwaarde voor BE" in str(exc.value)


def test_fr082_conventie_zonder_varianten_geeft_fout() -> None:
    with pytest.raises(ConventionError, match="geen varianten"):
        parse_convention(RegelCode.NC_03, 2, {"hoofdletters": "lower", "varianten": []})


@pytest.mark.parametrize(
    "definitie",
    [
        {"varianten": [{"sjabloon": "x"}]},
        {"hoofdletters": "klein", "varianten": [{"sjabloon": "x"}]},
        {"hoofdletters": 1, "varianten": [{"sjabloon": "x"}]},
        {"hoofdletters": "lower", "varianten": "x"},
        {"hoofdletters": "lower", "varianten": ["x"]},
        {"hoofdletters": "lower", "varianten": [{"sjabloon": "x", "omgevingen": "O"}]},
        {"hoofdletters": "lower", "varianten": [{"sjabloon": "x", "omgevingen": ["X"]}]},
        {"hoofdletters": "lower", "varianten": [{"sjabloon": "x", "suffix": "ja"}]},
        {"hoofdletters": "lower", "varianten": [{"sjabloon": "x"}], "omgevingswaarden": []},
        {"hoofdletters": "lower", "varianten": [{"sjabloon": "x"}], "tierwaarden": {"FE": 1}},
    ],
)
def test_ongeldige_definitie_geeft_fout(definitie: dict[str, Any]) -> None:
    with pytest.raises(ConventionError):
        parse_convention(RegelCode.NC_03, 2, definitie)


def test_fr086_nc01_validatieregel_wordt_ingelezen(regelset: Regelset) -> None:
    rule = regelset.server_naam
    assert rule.platforms == frozenset({"MS", "LX"})
    assert [g.waarde for g in rule.geweigerde_omgevingen] == ["B", "OTA"]
    assert [p.naam for p in rule.geweigerde_patronen] == ["DEVO"]
    assert rule.volgnummer_cijfers == 2
    assert rule.uitzonderingen == ()


@pytest.mark.parametrize(
    ("pad", "waarde"),
    [
        ("geweigerde_patronen", [{"naam": "X", "patroon": "([", "melding": "m"}]),
        ("uitzonderingen", [{"naam": "X", "patroon": "(", "toelichting": "t"}]),
        ("volgnummer_cijfers", 0),
        ("volgnummer_cijfers", True),
    ],
)
def test_fr086_ongeldige_validatieregel_geeft_fout(
    definities: Definities, pad: str, waarde: object
) -> None:
    definitie = definities[RegelCode.NC_01][1]
    definitie["validatie"][pad] = waarde
    with pytest.raises(ConventionError):
        parse_server_name_rule(2, definitie)


def test_fr086_nc01_met_meerdere_varianten_geeft_fout(definities: Definities) -> None:
    definitie = definities[RegelCode.NC_01][1]
    definitie["varianten"] = definitie["varianten"] * 2
    with pytest.raises(ConventionError, match="precies één variant"):
        parse_server_name_rule(2, definitie)


def test_koppeltabel_met_dubbele_rij_geeft_fout() -> None:
    rijen = [{"kavel": "ALGEMEEN", "letter": "A"}, {"kavel": "ALGEMEEN", "letter": "B"}]
    with pytest.raises(ConventionError, match="dubbele rij"):
        parse_koppeltabel(RegelCode.KT_01, 2, {"rijen": rijen})


def test_domeintabel_met_dubbele_rij_of_onbekende_omgeving_geeft_fout() -> None:
    rij = {"domeingroep": "STANDAARD", "omgeving": "O", "domein": "x"}
    with pytest.raises(ConventionError, match="dubbele rij"):
        parse_domeintabel(2, {"rijen": [rij, rij]})
    with pytest.raises(ConventionError, match="Onbekende omgeving"):
        parse_domeintabel(2, {"rijen": [rij | {"omgeving": "B"}]})


def test_koppeltabel_met_ontbrekende_kolom_geeft_fout() -> None:
    with pytest.raises(ConventionError, match="'letter' ontbreekt"):
        parse_koppeltabel(RegelCode.KT_01, 2, {"rijen": [{"kavel": "ALGEMEEN"}]})


def test_nc05_versie_zonder_rolvarianten_blijft_geldig(definities: Definities) -> None:
    definitie = definities[RegelCode.NC_05][1]
    definitie["varianten"] = definitie["varianten"][:2]
    conventie = parse_convention(RegelCode.NC_05, 1, definitie)
    naam = conventie.render(
        {"product_code": "ada", "suffix": ""},
        omgeving=Omgeving.P,
        met_suffix=False,
        database_rol=DatabaseRol.RAPPORTAGE,
    )
    assert naam == "ADA_PRD"


def test_fr082_ontbrekende_variant_voor_een_database_rol_geeft_fout(
    definities: Definities,
) -> None:
    definitie = definities[RegelCode.NC_05][1]
    definitie["varianten"] = definitie["varianten"][2:]
    with pytest.raises(ConventionError, match="zonder suffix bij OLTP"):
        parse_convention(RegelCode.NC_05, 2, definitie)


@pytest.mark.parametrize(
    ("code", "rol", "melding"),
    [
        (RegelCode.NC_05, "ARCHIEF", "Onbekende Database_rol"),
        (RegelCode.NC_06, "RAPPORTAGE", "niet per Database_rol"),
    ],
)
def test_fr082_onjuiste_database_rol_geeft_fout(
    code: RegelCode, rol: str, melding: str, definities: Definities
) -> None:
    definitie = definities[code][1]
    definitie["varianten"][0]["database_rol"] = rol
    with pytest.raises(ConventionError, match=melding):
        parse_convention(code, 2, definitie)
