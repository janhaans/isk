"""Dataclasses van het product-aggregaat zoals de afleidingsregels ze gebruiken.

Velden heten zoals in `ISK_data_v2.md`, in kleine letters. Referentiewaarden staan als code.
Waarden zijn de effectieve waarden (afgeleid of overschreven, AR-10).
"""

from dataclasses import dataclass

from isk.domain.codes import DatabaseRol, Omgeving


@dataclass(frozen=True)
class Vm:
    """VM zoals gekoppeld aan een product (v2 §3.3).

    Attributes:
        id: Technische sleutel.
        server_naam: Server_naam (hoofdletters).
        omgeving: Effectieve omgeving.
        tier: Effectieve Tier-code.
        os: Effectieve OS-code.
        alias: Alias uit de Server_naam (systeemveld, DR-007).
    """

    id: int
    server_naam: str
    omgeving: Omgeving | None
    tier: str | None
    os: str | None
    alias: str | None


@dataclass(frozen=True)
class Database:
    """Database-record van een product in één omgeving (v2 §3.6).

    Attributes:
        id: Technische sleutel.
        omgeving: Effectieve omgeving.
        database_rol: OLTP of Rapportage.
        rdbms: RDBMS-code.
        database_suffix: Database_suffix, of None.
        database_naam: Effectieve Database_naam, of None.
    """

    id: int
    omgeving: Omgeving
    database_rol: DatabaseRol
    rdbms: str
    database_suffix: str | None = None
    database_naam: str | None = None


@dataclass(frozen=True)
class LoadbalancerSpec:
    """Een loadbalancer zoals DR-015 hem afleidt."""

    afleidingssleutel: str
    omgeving: Omgeving
    tier: str
    lb_vip_naam: str | None


@dataclass(frozen=True)
class AvailabilityGroupSpec:
    """Een AG zoals DR-025 haar afleidt (één database per AG, B-9)."""

    afleidingssleutel: str
    omgeving: Omgeving
    database_id: int


@dataclass(frozen=True)
class InnodbClusterSpec:
    """Een InnoDB Cluster zoals DR-025/DR-030 het afleiden."""

    afleidingssleutel: str
    omgeving: Omgeving
    database_ids: tuple[int, ...]


@dataclass(frozen=True)
class KubernetesSpec:
    """Een Kubernetes-record zoals DR-031 het afleidt."""

    afleidingssleutel: str
    omgeving: Omgeving
    kubernetes_cluster: str


def loadbalancer_key(omgeving: Omgeving, tier: str) -> str:
    """AR-9: afleidingssleutel van een loadbalancer, bijv. `LB:P:FE`.

    Args:
        omgeving: Omgeving van de aanmaakvoorwaarde.
        tier: Tier-code van de aanmaakvoorwaarde.

    Returns:
        De sleutel.
    """
    return f"LB:{omgeving}:{tier}"


def availability_group_key(database_id: int) -> str:
    """AR-9: afleidingssleutel van een AG, bijv. `AG:db=12`.

    Args:
        database_id: De database waarvoor de AG is aangemaakt.

    Returns:
        De sleutel.
    """
    return f"AG:db={database_id}"


def innodb_cluster_key(omgeving: Omgeving) -> str:
    """AR-9: afleidingssleutel van een InnoDB Cluster, bijv. `INNODB:A`.

    Args:
        omgeving: Omgeving van de aanmaakvoorwaarde.

    Returns:
        De sleutel.
    """
    return f"INNODB:{omgeving}"


def kubernetes_key(omgeving: Omgeving) -> str:
    """AR-9: afleidingssleutel van een Kubernetes-record, bijv. `K8S:O`.

    Args:
        omgeving: Omgeving van de aanmaakvoorwaarde.

    Returns:
        De sleutel.
    """
    return f"K8S:{omgeving}"
