"""DR-031 t/m DR-033: Kubernetes (PRD §7.2)."""

import pytest

from isk.domain.codes import Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.kubernetes import (
    derive_kubernetes_records,
    derive_namespace,
    derive_url_api_server,
)
from isk.domain.refdata import ReferenceData


def test_dr031_ota_en_prod_geven_vier_records() -> None:
    records = derive_kubernetes_records("MCP_OTA", "MCP_PROD")
    assert [(r.afleidingssleutel, r.kubernetes_cluster) for r in records] == [
        ("K8S:O", "MCP_OTA"),
        ("K8S:T", "MCP_OTA"),
        ("K8S:A", "MCP_OTA"),
        ("K8S:P", "MCP_PROD"),
    ]


def test_dr031_alleen_prod_geeft_een_record() -> None:
    records = derive_kubernetes_records(None, "MCP_PROD")
    assert [r.omgeving for r in records] == [Omgeving.P]


def test_dr031_zonder_clusters_geen_records() -> None:
    assert derive_kubernetes_records(None, None) == ()


@pytest.mark.parametrize(
    ("cluster", "url"),
    [
        ("MCP_OTA", "https://mcp-ota.placeholder.invalid:6443"),
        ("MCP_PROD", "https://mcp-prod.placeholder.invalid:6443"),
    ],
)
def test_dr032_url_api_server_uit_rd03(cluster: str, url: str, refdata: ReferenceData) -> None:
    assert derive_url_api_server(cluster, refdata) == url


@pytest.mark.parametrize("cluster", [None, "ONBEKEND"])
def test_dr032_zonder_cluster_geen_url(cluster: str | None, refdata: ReferenceData) -> None:
    assert derive_url_api_server(cluster, refdata) is None


@pytest.mark.parametrize(
    ("omgeving", "verwacht"), [(Omgeving.O, "NS-ADA-O"), (Omgeving.P, "NS-ADA-P")]
)
def test_dr033_namespace_in_hoofdletters(
    omgeving: Omgeving, verwacht: str, regelset: Regelset
) -> None:
    assert derive_namespace("ada", omgeving, regelset) == verwacht


@pytest.mark.parametrize(("product_code", "omgeving"), [(None, Omgeving.O), ("ada", None)])
def test_dr033_ontbrekende_invoer_geeft_geen_namespace(
    product_code: str | None, omgeving: Omgeving | None, regelset: Regelset
) -> None:
    assert derive_namespace(product_code, omgeving, regelset) is None
