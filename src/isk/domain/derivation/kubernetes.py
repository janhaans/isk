"""Kubernetes: DR-031 t/m DR-033 (NC-09, B-7, v2 §3.9)."""

from isk.domain.codes import Omgeving, RegelCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.model import KubernetesSpec, kubernetes_key
from isk.domain.refdata import ReferenceData

_OTA = (Omgeving.O, Omgeving.T, Omgeving.A)


def derive_kubernetes_records(
    kubernetes_cluster_ota: str | None, kubernetes_cluster_p: str | None
) -> tuple[KubernetesSpec, ...]:
    """DR-031: Kubernetes-records per omgeving met een gekozen cluster (B-7).

    Args:
        kubernetes_cluster_ota: Clustercode voor O, T en A, of None.
        kubernetes_cluster_p: Clustercode voor P, of None.

    Returns:
        `_OTA` gevuld → records O, T en A; `_P` gevuld → record P.
    """
    records = [
        KubernetesSpec(kubernetes_key(omgeving), omgeving, kubernetes_cluster_ota)
        for omgeving in _OTA
        if kubernetes_cluster_ota
    ]
    if kubernetes_cluster_p:
        records.append(KubernetesSpec(kubernetes_key(Omgeving.P), Omgeving.P, kubernetes_cluster_p))
    return tuple(records)


def derive_url_api_server(kubernetes_cluster: str | None, refdata: ReferenceData) -> str | None:
    """DR-032: URL_API_Server = de actuele URL van het cluster in RD-03 (A-14).

    Args:
        kubernetes_cluster: Effectieve clustercode van het record.
        refdata: Actuele referentiedata.

    Returns:
        De URL (eventueel een placeholder, VR-014), of None.
    """
    cluster = refdata.kubernetes_clusters.get(kubernetes_cluster) if kubernetes_cluster else None
    return cluster.url_api_server if cluster else None


def derive_namespace(
    product_code: str | None, omgeving: Omgeving | None, regelset: Regelset
) -> str | None:
    """DR-033: Namespace volgens NC-09, in hoofdletters.

    Args:
        product_code: Product_code.
        omgeving: Effectieve omgeving van het record.
        regelset: Regelset van het product.

    Returns:
        Bijv. `NS-ADA-P`, of None als invoer ontbreekt.
    """
    if not product_code or omgeving is None:
        return None
    return regelset.convention(RegelCode.NC_09).render(
        {"product_code": product_code}, omgeving=omgeving
    )
