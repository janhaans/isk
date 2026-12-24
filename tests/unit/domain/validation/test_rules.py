"""VR-001 t/m VR-009, VR-016, VR-018, VR-022 t/m VR-024 (PRD §7.3, §15.1)."""

import pytest

from isk.domain.codes import Niveau, PortaalType
from isk.domain.conventions.regelset import Regelset
from isk.domain.refdata import ReferenceData
from isk.domain.validation.rules import (
    OPTIONAL_FIELDS,
    REQUIRED_FOR_DEFINITIEF,
    check_authenticatiemiddelen,
    check_convention_deviation,
    check_database_suffix,
    check_endpoint_fe,
    check_kavel,
    check_kavel_letter,
    check_obsolete_derived_object,
    check_os_platform,
    check_os_versie,
    check_portaal_type,
    check_product_code,
    check_required,
    check_tenant_ap,
    check_tier,
    normalize_database_suffix,
    refuse_missing,
    refuse_tier,
)

FORMAAT = (
    "Product_code wijkt af van het formaat: 2 tot 15 tekens, beginnend met een letter, met "
    "alleen letters en cijfers."
)


@pytest.mark.parametrize("code", ["ada", "cisza", "a1", "abcdefghijklmno"])
def test_vr001_geldige_product_code(code: str) -> None:
    assert check_product_code(code, ["kvl"]) == ()


@pytest.mark.parametrize(
    ("code", "melding"),
    [
        ("", "Product_code is verplicht"),
        ("abcdefghijklmnop", "Product_code is langer dan 15 tekens."),
        ("a/b", "Product_code `a/b` is niet bruikbaar in een webadres."),
        ("..", "Product_code `..` is niet bruikbaar in een webadres."),
        ("nieuw", "Product_code `nieuw` is niet bruikbaar in een webadres."),
        ("kvl", "Product_code `kvl` is al in gebruik."),
    ],
)
def test_vr001_onbruikbare_of_dubbele_product_code_is_fout(code: str, melding: str) -> None:
    bevindingen = check_product_code(code, ["KVL"])
    assert [(b.regel, b.niveau, b.melding) for b in bevindingen] == [
        ("VR-001", Niveau.FOUT, melding)
    ]


@pytest.mark.parametrize("code", ["a", "1ada", "ada-x", "ada_x", "a b?#"])
def test_vr001_afwijkend_formaat_geeft_waarschuwing(code: str) -> None:
    bevindingen = check_product_code(code, [])
    assert [(b.niveau, b.melding) for b in bevindingen] == [(Niveau.WAARSCHUWING, FORMAAT)]


def test_vr002_productkavel_is_geldig(refdata: ReferenceData) -> None:
    assert check_kavel("ALGEMEEN", refdata) is None


@pytest.mark.parametrize(
    ("kavel", "niveau", "melding"),
    [
        ("OT", Niveau.WAARSCHUWING, "Kavel O&T is geen productkavel."),
        ("DMS", Niveau.FOUT, "Kavel DMS bestaat niet."),
        (None, Niveau.FOUT, "Kavel is verplicht."),
    ],
)
def test_vr002_afwijkende_kavel_geeft_waarschuwing_onbekende_is_fout(
    kavel: str | None, niveau: Niveau, melding: str, refdata: ReferenceData
) -> None:
    bevinding = check_kavel(kavel, refdata)
    assert bevinding is not None
    assert (bevinding.niveau, bevinding.melding) == (niveau, melding)


@pytest.mark.parametrize(
    ("tenant", "kavel"), [("10000083", "ADR"), ("10000087", "ADR"), (None, "ADR"), ("x", None)]
)
def test_vr003_tenant_van_de_kavel_is_geldig(
    tenant: str | None, kavel: str | None, refdata: ReferenceData
) -> None:
    assert check_tenant_ap(tenant, kavel, refdata) is None


def test_vr003_tenant_van_andere_kavel_geeft_waarschuwing(refdata: ReferenceData) -> None:
    bevinding = check_tenant_ap("10000087", "ALGEMEEN", refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.WAARSCHUWING
    assert bevinding.melding == "Tenant 10000087 VWS hoort niet bij kavel Algemeen."


def test_vr003_ot_tenant_geeft_waarschuwing(refdata: ReferenceData) -> None:
    bevinding = check_tenant_ap("10000067", "OT", refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.WAARSCHUWING


def test_vr003_onbekende_tenant_is_fout(refdata: ReferenceData) -> None:
    bevinding = check_tenant_ap("1", "ALGEMEEN", refdata)
    assert bevinding is not None
    assert (bevinding.niveau, bevinding.melding) == (Niveau.FOUT, "Tenant 1 bestaat niet.")


@pytest.mark.parametrize(("versie", "os"), [("2022", "WINDOWS"), (None, "WINDOWS"), ("2022", None)])
def test_vr025_passende_of_ontbrekende_os_versie(
    versie: str | None, os: str | None, refdata: ReferenceData
) -> None:
    assert check_os_versie(versie, os, {"WINDOWS"}, refdata) is None


def test_vr025_os_versie_van_ander_os_geeft_waarschuwing(refdata: ReferenceData) -> None:
    bevinding = check_os_versie("2022", "UBUNTU", {"WINDOWS"}, refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.WAARSCHUWING
    assert bevinding.melding == "OS_versie 2022 hoort niet bij OS Ubuntu."


def test_vr005_alias_met_tier_geeft_geen_bevinding(refdata: ReferenceData) -> None:
    assert check_tier("APP", "BE", refdata, {}) == ()
    assert check_tier(None, None, refdata, {}) == ()


def test_vr005_tier_die_niet_bij_de_rol_hoort_geeft_waarschuwing(refdata: ReferenceData) -> None:
    (bevinding,) = check_tier("APP", "FE", refdata, {"FE": "Voorkant"})
    assert bevinding.niveau is Niveau.WAARSCHUWING
    assert bevinding.melding == "Tier Voorkant past niet bij rol APP; daar hoort BE bij."


def test_vr005_tier_die_niet_bij_de_rol_hoort_wordt_bij_invoer_geweigerd(
    refdata: ReferenceData,
) -> None:
    bevinding = refuse_tier("APP", "FE", refdata, {})
    assert bevinding is not None
    assert (bevinding.niveau, bevinding.veld) == (Niveau.FOUT, "tier")
    for alias, tier in (("APP", "BE"), ("APP", None), ("XYZ", "BE"), (None, "BE")):
        assert refuse_tier(alias, tier, refdata, {}) is None


def test_vr016_leeg_verplicht_veld_wordt_bij_opslaan_geweigerd() -> None:
    velden = {"naam": "x", "context": "", "type": "PORTAAL"}
    (bevinding,) = refuse_missing("portaal_api", velden)
    assert (bevinding.niveau, bevinding.veld) == (Niveau.FOUT, "context")
    assert bevinding.melding == "Context is verplicht."
    assert refuse_missing("portaal_api", {**velden, "context": "KLANT"}) == ()


def test_vr005_alias_zonder_tier_geeft_waarschuwing_en_onvolledig(refdata: ReferenceData) -> None:
    bevindingen = check_tier("XYZ", None, refdata, {})
    assert [b.niveau for b in bevindingen] == [Niveau.WAARSCHUWING, Niveau.ONVOLLEDIG]
    assert bevindingen[0].melding == (
        "Alias XYZ heeft geen Tier-koppeling; kies de Tier handmatig."
    )


def test_vr005_handmatig_gekozen_tier_laat_alleen_waarschuwing_over(refdata: ReferenceData) -> None:
    assert [b.niveau for b in check_tier("XYZ", "BE", refdata, {})] == [Niveau.WAARSCHUWING]


@pytest.mark.parametrize(
    ("platform", "os"), [("MS", "WINDOWS"), ("LX", "UBUNTU"), ("LB", "WINDOWS"), ("MS", None)]
)
def test_vr006_os_past_bij_platform(platform: str, os: str | None, refdata: ReferenceData) -> None:
    assert check_os_platform(platform, os, refdata) is None


def test_vr006_overschreven_os_past_niet_bij_platform(refdata: ReferenceData) -> None:
    bevinding = check_os_platform("LX", "WINDOWS", refdata)
    assert bevinding is not None
    assert (bevinding.niveau, bevinding.melding) == (
        Niveau.WAARSCHUWING,
        "Platform LX past niet bij OS Windows.",
    )


@pytest.mark.parametrize(
    ("naam", "kavel"),
    [("MS-APPP-A01", "ALGEMEEN"), ("MSAPPPA01", "ALGEMEEN"), ("MS-APPP-Z01", "OT")],
)
def test_vr007_kavel_letter_past_of_is_niet_te_controleren(
    naam: str, kavel: str, regelset: Regelset, refdata: ReferenceData
) -> None:
    assert check_kavel_letter(naam, kavel, regelset, refdata) is None


@pytest.mark.parametrize(
    ("naam", "kavel", "melding"),
    [
        ("MS-APPP-Z01", "ALGEMEEN", "Kavel-letter Z past niet bij kavel Algemeen (verwacht A)."),
        ("MS-APPP-X91", "UZI", "Kavel-letter X past niet bij kavel ZorgTSP (UZI) (verwacht U)."),
    ],
)
def test_vr007_kavel_letter_wijkt_af(
    naam: str, kavel: str, melding: str, regelset: Regelset, refdata: ReferenceData
) -> None:
    bevinding = check_kavel_letter(naam, kavel, regelset, refdata)
    assert bevinding is not None
    assert (bevinding.niveau, bevinding.melding) == (Niveau.WAARSCHUWING, melding)


@pytest.mark.parametrize(
    ("context", "portaal_type"),
    [
        ("LEVERING", PortaalType.RESTAPI),
        ("SYSTEEMZOEK", PortaalType.SOAPSERVICE),
        ("KLANT", PortaalType.PORTAAL),
        (None, PortaalType.PORTAAL),
    ],
)
def test_vr008_type_past_bij_context(
    context: str | None, portaal_type: PortaalType, refdata: ReferenceData
) -> None:
    assert check_portaal_type(context, portaal_type, refdata) is None


def test_vr008_portaal_bij_backendcontext_geeft_waarschuwing(refdata: ReferenceData) -> None:
    bevinding = check_portaal_type("LEVERING", PortaalType.PORTAAL, refdata)
    assert bevinding is not None
    assert (bevinding.niveau, bevinding.melding) == (
        Niveau.WAARSCHUWING,
        "Context Levering wordt normaal alleen door een backend geïmplementeerd "
        "(RestAPI of SoapService).",
    )


@pytest.mark.parametrize(
    ("invoer", "verwacht"), [(" report ", "REPORT"), ("", None), (None, None), ("  ", None)]
)
def test_vr009_suffix_wordt_genormaliseerd(invoer: str | None, verwacht: str | None) -> None:
    assert normalize_database_suffix(invoer) == verwacht


@pytest.mark.parametrize("suffix", ["REPORT", "LOG2", None, "A" * 20])
def test_vr009_geldige_suffix(suffix: str | None) -> None:
    assert check_database_suffix(suffix) is None


@pytest.mark.parametrize("suffix", ["REP-ORT", "REP ORT", "A" * 21])
def test_vr009_afwijkende_suffix_geeft_waarschuwing(suffix: str) -> None:
    bevinding = check_database_suffix(suffix)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.WAARSCHUWING


def test_vr016_gevulde_verplichte_velden_geven_geen_bevinding() -> None:
    velden = {"naam": "Klantportaal", "context": "KLANT", "type": "PORTAAL"}
    assert check_required("portaal_api", velden) == ()


def test_vr016_ontbrekende_verplichte_velden_zijn_onvolledig() -> None:
    velden = {"server_naam": "MS-APPP-A01", "tier": "BE", "omgeving": "P", "os": ""}
    bevindingen = check_required("vm", velden)
    assert [b.melding for b in bevindingen] == [
        "Beheer ontbreekt.",
        "OS ontbreekt.",
        "OS_versie ontbreekt.",
        "Tenant ontbreekt.",
        "AD_domain ontbreekt.",
    ]
    assert {b.niveau for b in bevindingen} == {Niveau.ONVOLLEDIG}


def test_vr016_fr049_extra_verplicht_veld() -> None:
    velden = {
        "database_naam": "ADA_TST",
        "database_rol": "OLTP",
        "rdbms": "MSSQL",
        "rdbms_versie": "2022",
        "database_server": None,
    }
    bevindingen = check_required("database", velden, [("database_server", "Database_server")])
    assert [b.melding for b in bevindingen] == ["Database_server ontbreekt."]


def test_vr018_vervallen_object_met_handmatige_gegevens() -> None:
    bevinding = check_obsolete_derived_object("Loadbalancer ada-productie-fe")
    assert bevinding.niveau is Niveau.WAARSCHUWING
    assert bevinding.melding.startswith("Loadbalancer ada-productie-fe is volgens de regels niet")


@pytest.mark.parametrize("codes", [[], ["GEEN"], ["DIGID", "EHERKENNING"], ["GEEN", "GEEN"]])
def test_vr022_geen_alleen_of_niet_gekozen(codes: list[str]) -> None:
    assert check_authenticatiemiddelen(codes) is None


def test_vr022_geen_met_andere_middelen_geeft_waarschuwing() -> None:
    bevinding = check_authenticatiemiddelen(["GEEN", "DIGID"])
    assert bevinding is not None
    assert bevinding.melding == "'Geen' is gekozen samen met andere authenticatiemiddelen."


@pytest.mark.parametrize(
    ("waarde", "verwacht"), [("ADA_PRD", "ADA_PRD"), (None, "ADA_PRD"), ("ADA_X", None)]
)
def test_vr023_conforme_of_onvergelijkbare_naam(waarde: str | None, verwacht: str | None) -> None:
    assert check_convention_deviation("Database_naam", waarde, verwacht) is None


def test_vr023_overschreven_naam_wijkt_af_van_conventie() -> None:
    bevinding = check_convention_deviation("Database_naam", "ADA_OUD", "ADA_PRD")
    assert bevinding is not None
    assert (bevinding.niveau, bevinding.melding, bevinding.veld) == (
        Niveau.WAARSCHUWING,
        "Database_naam ADA_OUD wijkt af van de naamgevingsconventie (verwacht ADA_PRD).",
        "database_naam",
    )


@pytest.mark.parametrize(
    ("endpoint", "context", "portaal_type"),
    [
        (None, "KLANT", PortaalType.RESTAPI),
        ("x.nl", "KLANT", PortaalType.PORTAAL),
        ("x.nl", None, None),
    ],
)
def test_vr024_endpoint_fe_waar_het_hoort(
    endpoint: str | None,
    context: str | None,
    portaal_type: PortaalType | None,
    refdata: ReferenceData,
) -> None:
    assert check_endpoint_fe(endpoint, context, portaal_type, refdata) is None


@pytest.mark.parametrize(
    ("context", "portaal_type", "reden"),
    [
        ("KLANT", PortaalType.RESTAPI, "Type RestAPI"),
        ("LEVERING", PortaalType.PORTAAL, "context Levering"),
    ],
)
def test_vr024_handmatig_endpoint_fe_bij_api_of_backend_geeft_waarschuwing(
    context: str, portaal_type: PortaalType, reden: str, refdata: ReferenceData
) -> None:
    bevinding = check_endpoint_fe("x.nl", context, portaal_type, refdata)
    assert bevinding is not None
    assert bevinding.melding == (
        f"Endpoint_FE is ingevuld, terwijl {reden} normaal geen frontend heeft."
    )


def test_fr063_een_verplicht_veld_is_nooit_optioneel() -> None:
    verplicht = {veld for velden in REQUIRED_FOR_DEFINITIEF.values() for veld, _ in velden}
    assert not verplicht & OPTIONAL_FIELDS
