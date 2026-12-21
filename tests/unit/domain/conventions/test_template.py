"""Conventie-engine: sjabloontaal, hoofdletters, variantkeuze en regex (§8.3.1, §15.1)."""

import pytest

from isk.domain.codes import Hoofdletters, Omgeving, RegelCode
from isk.domain.conventions.convention import Convention, Variant
from isk.domain.conventions.template import apply_case, fill, placeholders, to_regex
from isk.domain.errors import ConventionError


def test_sjabloon_placeholders_zijn_hoofdletterongevoelig() -> None:
    assert placeholders("{PRODUCT_CODE}-web-{Context}") == ("product_code", "context")


@pytest.mark.parametrize(
    "sjabloon", ["{product_code", "product_code}", "{a}}", "{{a}}", "{a{b}}", "x{}y", "{a-b}"]
)
def test_sjabloon_ongebalanceerde_of_ongeldige_accolades_geven_fout(sjabloon: str) -> None:
    with pytest.raises(ConventionError):
        placeholders(sjabloon)


@pytest.mark.parametrize(
    ("hoofdletters", "verwacht"),
    [
        (Hoofdletters.LOWER, "ada-web"),
        (Hoofdletters.UPPER, "ADA-WEB"),
        (Hoofdletters.ONGEWIJZIGD, "Ada-Web"),
    ],
)
def test_ar007_hoofdletterinstelling_wordt_toegepast(
    hoofdletters: Hoofdletters, verwacht: str
) -> None:
    assert apply_case("Ada-Web", hoofdletters) == verwacht


def test_invullen_zonder_waarde_voor_placeholder_geeft_fout() -> None:
    assert fill("{a}-{b}", {"a": "x", "b": "y"}) == "x-y"
    with pytest.raises(ConventionError, match="Geen waarde"):
        fill("{a}-{b}", {"a": "x"})


def test_sjabloon_naar_regex_en_terug_ontleedt_de_delen() -> None:
    regex = to_regex(
        "{product_code}-{omgeving}-{tier}",
        {"product_code": "[a-z]+", "omgeving": "acceptatie|productie", "tier": "fe|be"},
        Hoofdletters.LOWER,
    )
    match = regex.match("ada-productie-fe")
    assert match is not None
    assert (match["product_code"], match["omgeving"], match["tier"]) == ("ada", "productie", "fe")
    assert regex.match("ada-test-fe") is None


def test_regex_herhaalde_placeholder_moet_gelijk_zijn_en_vaste_delen_volgen_hoofdletters() -> None:
    regex = to_regex("{a}_ag_{a}", {"a": "[A-Z]+"}, Hoofdletters.UPPER)
    assert regex.match("ADA_AG_ADA")
    assert regex.match("ADA_AG_KVL") is None


def test_regex_zonder_patroon_voor_placeholder_geeft_fout() -> None:
    with pytest.raises(ConventionError, match="Geen patroon"):
        to_regex("{a}-{b}", {"a": ".+"}, Hoofdletters.LOWER)


def _convention(*varianten: Variant) -> Convention:
    return Convention(
        RegelCode.NC_08,
        1,
        Hoofdletters.LOWER,
        varianten,
        omgevingswaarden={Omgeving.A: "acc"},
    )


def test_variantkeuze_context_gaat_voor_omgeving_en_omgeving_voor_algemeen() -> None:
    algemeen = Variant("algemeen")
    omgeving = Variant("omgeving", omgevingen=frozenset({Omgeving.A}))
    context = Variant("context", context="LEVERING")
    convention = _convention(algemeen, omgeving, context)
    assert convention.select(Omgeving.A, "LEVERING") == context
    assert convention.select(Omgeving.A, "KLANT") == omgeving
    assert convention.select(Omgeving.P, "KLANT") == algemeen


def test_variantkeuze_zonder_passende_variant_geeft_geen_waarde() -> None:
    convention = _convention(Variant("{omgeving}", omgevingen=frozenset({Omgeving.A})))
    assert convention.select(Omgeving.P) is None
    assert convention.render({}, omgeving=Omgeving.P) is None
    assert convention.render({}, omgeving=Omgeving.A) == "acc"


def test_render_zonder_omgevingswaarde_geeft_geen_waarde() -> None:
    convention = _convention(Variant("{omgeving}"))
    assert convention.render({}, omgeving=Omgeving.T) is None
    assert convention.render({}) is None


def test_variantkeuze_op_suffix() -> None:
    zonder = Variant("{p}", suffix=False)
    met = Variant("{p}_{suffix}", suffix=True)
    convention = _convention(zonder, met)
    assert convention.select(met_suffix=False) == zonder
    assert convention.select(met_suffix=True) == met
    assert convention.select(met_suffix=None) is None


def test_omgeving_bij_omgevingswaarde() -> None:
    convention = _convention(Variant("x"))
    assert convention.omgeving_for_value("acc") is Omgeving.A
    assert convention.omgeving_for_value("prd") is None
