"""DR-011 t/m DR-014: endpoints en extern koppelvlak (PRD §7.2, §15.1)."""

import pytest

from isk.domain.codes import Niveau, Omgeving, PortaalType
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.endpoints import (
    EndpointBasis,
    check_endpoint_segment,
    derive_endpoint_be,
    derive_endpoint_extern_koppelvlak,
    derive_endpoint_extern_koppelvlak_backend,
    derive_endpoint_fe,
)
from isk.domain.refdata import ReferenceData

ADA_KLANT = EndpointBasis("ada", "ALGEMEEN", "KLANT", PortaalType.PORTAAL)


@pytest.mark.parametrize(
    ("omgeving", "verwacht"),
    [
        (Omgeving.O, "ada-web-klant-dev.mso.mhsrijk.nl"),
        (Omgeving.T, "ada-web-klant-dev.mst.mhsrijk.nl"),
        # B-5: A gebruikt het A-domein en geen -dev (template-fouten niet overnemen).
        (Omgeving.A, "ada-web-klant.msa.mhscibg.nl"),
        (Omgeving.P, "ada-web-klant.msp.mhscibg.nl"),
    ],
)
def test_dr011_portaal_krijgt_endpoint_fe_met_dev_alleen_in_o_en_t(
    omgeving: Omgeving, verwacht: str, regelset: Regelset, refdata: ReferenceData
) -> None:
    assert derive_endpoint_fe(ADA_KLANT, omgeving, regelset, refdata) == verwacht


def test_dr011_uzi_product_gebruikt_uzi_domein(regelset: Regelset, refdata: ReferenceData) -> None:
    basis = EndpointBasis("zts", "UZI", "BEHEER", PortaalType.PORTAAL)
    assert derive_endpoint_fe(basis, Omgeving.A, regelset, refdata) == (
        "zts-web-beheer.uzia.mhscibg.nl"
    )


@pytest.mark.parametrize(
    "basis",
    [
        EndpointBasis("ada", "ALGEMEEN", "KLANT", PortaalType.RESTAPI),
        EndpointBasis("ada", "ALGEMEEN", "KLANT", PortaalType.SOAPSERVICE),
        EndpointBasis("ada", "ALGEMEEN", "KLANT", None),
        EndpointBasis("ada", "ALGEMEEN", "SYSTEEMZOEK", PortaalType.PORTAAL),
        EndpointBasis("ada", "ALGEMEEN", None, PortaalType.PORTAAL),
        EndpointBasis(None, "ALGEMEEN", "KLANT", PortaalType.PORTAAL),
        EndpointBasis("ada", None, "KLANT", PortaalType.PORTAAL),
    ],
)
def test_dr011_geen_endpoint_fe_bij_api_backend_context_of_ontbrekende_invoer(
    basis: EndpointBasis, regelset: Regelset, refdata: ReferenceData
) -> None:
    assert derive_endpoint_fe(basis, Omgeving.P, regelset, refdata) is None


@pytest.mark.parametrize(
    ("context", "omgeving", "verwacht"),
    [
        ("KLANT", Omgeving.P, "ada-app-klant.msp.mhscibg.nl"),
        ("SYSTEEMZOEK", Omgeving.P, "ada-app-systeemzoek.msp.mhscibg.nl"),
        ("KETENPARTNER", Omgeving.O, "ada-app-ketenpartner.mso.mhsrijk.nl"),
    ],
)
def test_dr012_endpoint_be_voor_alle_types_en_contexten(
    context: str, omgeving: Omgeving, verwacht: str, regelset: Regelset
) -> None:
    basis = EndpointBasis("ada", "ALGEMEEN", context, PortaalType.RESTAPI)
    assert derive_endpoint_be(basis, omgeving, regelset) == verwacht


@pytest.mark.parametrize(
    "basis",
    [
        EndpointBasis("ada", "ALGEMEEN", "NIEUW", PortaalType.PORTAAL),
        EndpointBasis("", "ALGEMEEN", "KLANT", PortaalType.PORTAAL),
        EndpointBasis("ada", "ONBEKEND", "KLANT", PortaalType.PORTAAL),
    ],
)
def test_dr012_ontbrekend_segment_code_of_domein_geeft_geen_endpoint_be(
    basis: EndpointBasis, regelset: Regelset
) -> None:
    assert derive_endpoint_be(basis, Omgeving.P, regelset) is None


@pytest.mark.parametrize(
    ("context", "omgeving", "verwacht"),
    [
        ("BEHEER", Omgeving.O, "ontwikkel.beheer.ada.cibg.nl"),
        ("BEHEER", Omgeving.T, "test.beheer.ada.cibg.nl"),
        ("BEHEER", Omgeving.A, "acceptatie.beheer.ada.cibg.nl"),
        ("BEHEER", Omgeving.P, "beheer.ada.cibg.nl"),
        ("KETENPARTNER", Omgeving.P, "ketenpartner.ada.cibg.nl"),
    ],
)
def test_dr013_extern_koppelvlak_per_omgeving_bij_standaardcontext(
    context: str, omgeving: Omgeving, verwacht: str, regelset: Regelset, refdata: ReferenceData
) -> None:
    basis = EndpointBasis("ada", "ALGEMEEN", context, PortaalType.PORTAAL)
    assert derive_endpoint_extern_koppelvlak(basis, omgeving, regelset, refdata) == verwacht


@pytest.mark.parametrize(
    "basis",
    [
        EndpointBasis("ada", "ALGEMEEN", "LEVERING", PortaalType.RESTAPI),
        EndpointBasis(None, "ALGEMEEN", "BEHEER", PortaalType.PORTAAL),
        EndpointBasis("ada", "ALGEMEEN", "NIEUW", PortaalType.PORTAAL),
    ],
)
def test_dr013_geen_extern_koppelvlak_per_omgeving_bij_backend_of_ontbrekende_invoer(
    basis: EndpointBasis, regelset: Regelset, refdata: ReferenceData
) -> None:
    assert derive_endpoint_extern_koppelvlak(basis, Omgeving.P, regelset, refdata) is None


@pytest.mark.parametrize(
    ("context", "verwacht"),
    [
        ("SYSTEEMZOEK", "api.ada.nl/zoeken"),
        # B-6: regressietest tegen "corrigeren": Levering → /data, Verwerking → /leveren.
        ("LEVERING", "api.ada.nl/data"),
        ("VERWERKING", "api.ada.nl/leveren"),
    ],
)
def test_dr014_extern_koppelvlak_backendcontext_is_een_waarde(
    context: str, verwacht: str, regelset: Regelset, refdata: ReferenceData
) -> None:
    basis = EndpointBasis("ada", "ALGEMEEN", context, PortaalType.RESTAPI)
    assert derive_endpoint_extern_koppelvlak_backend(basis, regelset, refdata) == verwacht


@pytest.mark.parametrize(
    "basis",
    [
        EndpointBasis("ada", "ALGEMEEN", "BEHEER", PortaalType.PORTAAL),
        EndpointBasis(None, "ALGEMEEN", "LEVERING", PortaalType.RESTAPI),
        EndpointBasis("ada", "ALGEMEEN", None, PortaalType.RESTAPI),
    ],
)
def test_dr014_geen_backendwaarde_bij_standaardcontext_of_ontbrekende_invoer(
    basis: EndpointBasis, regelset: Regelset, refdata: ReferenceData
) -> None:
    assert derive_endpoint_extern_koppelvlak_backend(basis, regelset, refdata) is None


def test_kt04_context_zonder_segment_geeft_bevinding_onvolledig(
    regelset: Regelset, refdata: ReferenceData
) -> None:
    bevinding = check_endpoint_segment("NIEUW", regelset, refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.ONVOLLEDIG
    assert bevinding.melding == (
        "Geen endpoint-segment voor context NIEUW in de regelset van dit product"
    )
    assert check_endpoint_segment("KLANT", regelset, refdata) is None
    assert check_endpoint_segment(None, regelset, refdata) is None
