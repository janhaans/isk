"""Validatieregels voor databases, clusters, loadbalancers en Kubernetes (PRD §7.3)."""

from collections.abc import Collection, Iterable

from isk.domain.codes import (
    LOADBALANCER_TIERS,
    OMGEVINGEN_AP,
    Beheer,
    ClusterType,
    DatabaseRol,
    Omgeving,
)
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.cluster import cluster_type_of
from isk.domain.derivation.database import expected_server_alias, parse_database_omgeving
from isk.domain.model import Database, Vm
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, fout, onvolledig, waarschuwing

MIN_CLUSTER_MEMBERS = 2
"""VR-013 / A-10: hoge beschikbaarheid vraagt minstens twee databaseservers."""

_OVERSCHREVEN = "(handmatig overschreven)"


def check_database_naam_unique(
    database: Database, andere: Iterable[Database], refdata: ReferenceData
) -> Bevinding | None:
    """VR-010: Database_naam is uniek binnen product en omgeving (B-9, besluit 1.4).

    Args:
        database: De database (effectieve naam en omgeving).
        andere: De overige databases van het product.
        refdata: Actuele referentiedata (labels).

    Returns:
        Een Fout, of None.
    """
    naam = (database.database_naam or "").upper()
    if not naam:
        return None
    for other in andere:
        dubbel = other.id != database.id and other.omgeving == database.omgeving
        if dubbel and (other.database_naam or "").upper() == naam:
            return fout(
                "VR-010",
                f"Database_naam {database.database_naam} bestaat al in "
                f"{refdata.omgeving_label(database.omgeving)}.",
                "database_naam",
            )
    return None


def check_database_server(
    database: Database, server: Vm | None, product_vm_ids: Collection[int], refdata: ReferenceData
) -> tuple[Bevinding, ...]:
    """VR-011: Database_server is een VM van het product, in dezelfde omgeving, die past (AR-10).

    Args:
        database: De database.
        server: De gekozen Database_server, of None.
        product_vm_ids: ID's van de VM's die aan het product gekoppeld zijn.
        refdata: Actuele referentiedata.

    Returns:
        Nul of meer waarschuwingen.
    """
    if server is None:
        return ()
    if server.id not in product_vm_ids:
        return (
            waarschuwing(
                "VR-011",
                f"Server {server.server_naam} hoort niet bij dit product.",
                "database_server",
            ),
        )
    bevindingen: list[Bevinding] = []
    if server.omgeving != database.omgeving:
        server_omgeving = refdata.omgeving_label(server.omgeving) if server.omgeving else "?"
        bevindingen.append(
            waarschuwing(
                "VR-011",
                f"Server {server.server_naam} staat in {server_omgeving}, de database in "
                f"{refdata.omgeving_label(database.omgeving)}.",
                "database_server",
            )
        )
    rdbms = refdata.rdbms.get(database.rdbms)
    alias = expected_server_alias(database.database_rol)
    if rdbms is not None and (server.alias != alias or server.os != rdbms.os):
        rol = refdata.label("database_rol", database.database_rol.value)
        os_label = refdata.os_labels.get(rdbms.os, rdbms.os)
        bevindingen.append(
            waarschuwing(
                "VR-011",
                f"Server {server.server_naam} past niet bij {rdbms.label}/{rol} "
                f"(verwacht alias {alias} en OS {os_label}).",
                "database_server",
            )
        )
    return tuple(bevindingen)


def check_loadbalancer_placement(
    lb_vip_naam: str, tier: str | None, omgeving: Omgeving | None, refdata: ReferenceData
) -> tuple[Bevinding, ...]:
    """VR-012: loadbalancers alleen in A en P en alleen voor Tier FE/BE (B-8, AR-10).

    Args:
        lb_vip_naam: LB_VIP_naam (voor de melding).
        tier: Effectieve Tier van de loadbalancer.
        omgeving: Effectieve Omgeving van de loadbalancer.
        refdata: Actuele referentiedata (labels).

    Returns:
        Nul of meer waarschuwingen.
    """
    bevindingen: list[Bevinding] = []
    if omgeving is not None and omgeving not in OMGEVINGEN_AP:
        bevindingen.append(
            waarschuwing(
                "VR-012",
                f"Loadbalancer {lb_vip_naam} staat in {refdata.omgeving_label(omgeving)}; "
                f"loadbalancers horen alleen in Acceptatie en Productie {_OVERSCHREVEN}.",
                "omgeving",
            )
        )
    if tier is not None and tier not in LOADBALANCER_TIERS:
        bevindingen.append(
            waarschuwing(
                "VR-012",
                f"Loadbalancer {lb_vip_naam} heeft Tier {tier}; loadbalancers zijn er alleen "
                f"voor FE en BE {_OVERSCHREVEN}.",
                "tier",
            )
        )
    return tuple(bevindingen)


def _database_in_cluster_problem(
    database: Database, cluster_type: ClusterType, omgeving: Omgeving, refdata: ReferenceData
) -> str | None:
    naam = database.database_naam or f"#{database.id}"
    if database.database_rol is not DatabaseRol.OLTP:
        return f"database {naam} is geen OLTP-database; clusters zijn er alleen voor OLTP"
    rdbms = refdata.rdbms.get(database.rdbms)
    if rdbms is not None and rdbms.cluster_type is not cluster_type:
        return f"database {naam} ({rdbms.label}) hoort niet in dit soort cluster"
    if database.omgeving != omgeving:
        return (
            f"database {naam} staat in {refdata.omgeving_label(database.omgeving)}, "
            f"het cluster in {refdata.omgeving_label(omgeving)}"
        )
    return None


def check_cluster_placement(
    cluster_label: str,
    cluster_type: ClusterType,
    omgeving: Omgeving,
    databases: Iterable[Database],
    refdata: ReferenceData,
) -> tuple[Bevinding, ...]:
    """VR-012: clusters alleen in A/P, alleen voor OLTP van het juiste RDBMS, zelfde omgeving.

    Args:
        cluster_label: Leesbare naam, bijv. `AG ADA_AG`.
        cluster_type: AG of InnoDB.
        omgeving: Effectieve omgeving van het cluster.
        databases: De (effectieve) databases van het cluster.
        refdata: Actuele referentiedata.

    Returns:
        Nul of meer waarschuwingen.
    """
    problemen: list[str] = []
    if omgeving not in OMGEVINGEN_AP:
        problemen.append(
            f"staat in {refdata.omgeving_label(omgeving)}; clusters horen alleen in "
            "Acceptatie en Productie"
        )
    for database in databases:
        probleem = _database_in_cluster_problem(database, cluster_type, omgeving, refdata)
        if probleem:
            problemen.append(probleem)
    return tuple(waarschuwing("VR-012", f"{cluster_label} {p} {_OVERSCHREVEN}.") for p in problemen)


def check_database_cluster_type(
    database: Database, cluster_type: ClusterType | None, refdata: ReferenceData
) -> Bevinding | None:
    """VR-012: een database is (handmatig) aan een cluster gekoppeld waar hij niet hoort.

    Args:
        database: De database.
        cluster_type: Type van het effectieve cluster van de database, of None.
        refdata: Actuele referentiedata.

    Returns:
        Een waarschuwing als de database volgens de regels geen of een ander cluster heeft.
    """
    if cluster_type is None or cluster_type_of(database, refdata) is cluster_type:
        return None
    naam = database.database_naam or f"#{database.id}"
    return waarschuwing(
        "VR-012",
        f"Database {naam} hoort volgens de regels niet in dit cluster {_OVERSCHREVEN}.",
        "cluster",
    )


def check_cluster_members(cluster_label: str, aantal: int) -> Bevinding | None:
    """VR-013: een cluster heeft ten minste twee Cluster_members (A-10).

    Args:
        cluster_label: Leesbare naam van het cluster.
        aantal: Aantal effectieve Cluster_members.

    Returns:
        Onvolledig bij 0 leden, een waarschuwing bij 1, anders None.
    """
    if aantal >= MIN_CLUSTER_MEMBERS:
        return None
    melding = (
        f"Cluster {cluster_label} heeft {aantal} databaseserver(s); hoge beschikbaarheid "
        f"vraagt er minstens {MIN_CLUSTER_MEMBERS}."
    )
    maker = onvolledig if aantal == 0 else waarschuwing
    return maker("VR-013", melding, "cluster_members")


def check_placeholder(
    kubernetes_cluster: str | None, url_api_server: str | None, refdata: ReferenceData
) -> Bevinding | None:
    """VR-014: URL_API_Server is nog een placeholder (RD-03 `is_placeholder`, A-30).

    Args:
        kubernetes_cluster: Effectieve clustercode van het record.
        url_api_server: Effectieve URL_API_Server.
        refdata: Actuele referentiedata.

    Returns:
        Een waarschuwing als de waarde de placeholder-URL van het cluster is, anders None.
    """
    cluster = refdata.kubernetes_clusters.get(kubernetes_cluster) if kubernetes_cluster else None
    if cluster is None or not cluster.is_placeholder or url_api_server != cluster.url_api_server:
        return None
    return waarschuwing(
        "VR-014", "URL_API_Server is nog niet bekend (placeholder).", "url_api_server"
    )


def check_server_pool(lb_vip_naam: str, server_pool: Collection[Vm]) -> Bevinding | None:
    """VR-017: een loadbalancer met een lege Server_pool (v2 §3.5).

    Args:
        lb_vip_naam: LB_VIP_naam.
        server_pool: De effectieve Server_pool.

    Returns:
        Een waarschuwing, of None.
    """
    if server_pool:
        return None
    return waarschuwing(
        "VR-017", f"Loadbalancer {lb_vip_naam} heeft geen servers in de pool.", "server_pool"
    )


def check_database_naam_omgeving(
    database: Database, regelset: Regelset, refdata: ReferenceData
) -> Bevinding | None:
    """VR-021: het einde van een overschreven Database_naam past bij de omgeving (DR-021).

    Alleen aanroepen voor een overschreven Database_naam.

    Args:
        database: De database (effectieve naam en omgeving).
        regelset: Regelset van het product (NC-05).
        refdata: Actuele referentiedata (labels).

    Returns:
        Een waarschuwing, of None.
    """
    if not database.database_naam:
        return None
    if parse_database_omgeving(database.database_naam, regelset) == database.omgeving:
        return None
    return waarschuwing(
        "VR-021",
        f"Database_naam {database.database_naam}: de omgeving is niet uit de naam af te leiden "
        f"of past niet bij {refdata.omgeving_label(database.omgeving)}.",
        "database_naam",
    )


def check_lb_beheer(beheer: str | None) -> Bevinding | None:
    """VR-023: Beheer van een loadbalancer is overschreven naar iets anders dan Managed (DR-018).

    Args:
        beheer: Effectieve Beheer-code van de loadbalancer.

    Returns:
        Een waarschuwing, of None.
    """
    if beheer is None or beheer == Beheer.MANAGED:
        return None
    return waarschuwing("VR-023", "Loadbalancers zijn volgens ISK_data_v2 altijd Managed", "beheer")
