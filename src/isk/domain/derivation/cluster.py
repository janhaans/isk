"""Databaseclusters: DR-025 t/m DR-030 (NC-06, NC-07, B-9, v2 §3.7 en §3.8)."""

from collections.abc import Iterable
from dataclasses import dataclass

from isk.domain.codes import (
    OMGEVINGEN_AP,
    ClusterType,
    DatabaseRol,
    Keuzelijst,
    Omgeving,
    RegelCode,
    ServerAlias,
)
from isk.domain.conventions.regelset import Regelset
from isk.domain.model import (
    AvailabilityGroupSpec,
    Database,
    InnodbClusterSpec,
    Vm,
    availability_group_key,
    innodb_cluster_key,
)
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, onvolledig


@dataclass(frozen=True)
class ClusterPlan:
    """Resultaat van DR-025: de af te leiden AG's en InnoDB Clusters van een product."""

    availability_groups: tuple[AvailabilityGroupSpec, ...]
    innodb_clusters: tuple[InnodbClusterSpec, ...]

    def cluster_key_for(self, database_id: int) -> str | None:
        """DR-025: het veld Cluster van een database, als afleidingssleutel van het cluster.

        Args:
            database_id: De database.

        Returns:
            De sleutel van de AG of het InnoDB Cluster, of None.
        """
        for ag in self.availability_groups:
            if ag.database_id == database_id:
                return ag.afleidingssleutel
        for cluster in self.innodb_clusters:
            if database_id in cluster.database_ids:
                return cluster.afleidingssleutel
        return None


def cluster_type_of(database: Database, refdata: ReferenceData) -> ClusterType | None:
    """B-9: het clustertype waarin een database thuishoort, of None (geen cluster).

    Args:
        database: De database (effectieve omgeving, rol en RDBMS).
        refdata: Actuele referentiedata (clustertype per RDBMS).

    Returns:
        AG of InnoDB voor een OLTP-database in A/P; anders None.
    """
    if database.database_rol is not DatabaseRol.OLTP or database.omgeving not in OMGEVINGEN_AP:
        return None
    rdbms = refdata.rdbms.get(database.rdbms)
    return rdbms.cluster_type if rdbms else None


def derive_innodb_databases(
    omgeving: Omgeving, databases: Iterable[Database], refdata: ReferenceData
) -> tuple[Database, ...]:
    """DR-030: alle MySQL OLTP-databases van het product in een omgeving ∈ {A, P}.

    Args:
        omgeving: Omgeving van het InnoDB Cluster.
        databases: De databases van het product.
        refdata: Actuele referentiedata.

    Returns:
        De databases van het InnoDB Cluster, in invoervolgorde.
    """
    return tuple(
        db
        for db in databases
        if db.omgeving == omgeving and cluster_type_of(db, refdata) is ClusterType.INNODB
    )


def derive_clusters(databases: Iterable[Database], refdata: ReferenceData) -> ClusterPlan:
    """DR-025: één AG per MSSQL OLTP-database in A/P; één InnoDB Cluster per omgeving (B-9).

    Args:
        databases: De databases van het product (effectieve waarden).
        refdata: Actuele referentiedata.

    Returns:
        De af te leiden clusters; geen clusters voor Rapportage of in O/T.
    """
    lijst = list(databases)
    ags = tuple(
        AvailabilityGroupSpec(availability_group_key(db.id), db.omgeving, db.id)
        for db in lijst
        if cluster_type_of(db, refdata) is ClusterType.AG
    )
    innodb = []
    for omgeving in sorted(OMGEVINGEN_AP):
        leden = derive_innodb_databases(omgeving, lijst, refdata)
        if leden:
            ids = tuple(db.id for db in leden)
            innodb.append(InnodbClusterSpec(innodb_cluster_key(omgeving), omgeving, ids))
    return ClusterPlan(ags, tuple(innodb))


def check_database_cluster(
    database: Database, cluster_key: str | None, refdata: ReferenceData
) -> Bevinding | None:
    """DR-025: bevinding Onvolledig voor een OLTP-database in A/P zonder cluster.

    Args:
        database: De database.
        cluster_key: Het effectieve cluster van de database, of None.
        refdata: Actuele referentiedata.

    Returns:
        De bevinding, of None.
    """
    if cluster_key is not None or cluster_type_of(database, refdata) is None:
        return None
    return onvolledig("DR-025", "OLTP-database in A/P zonder cluster", "cluster")


def derive_ag_naam(
    product_code: str | None, database_suffix: str | None, regelset: Regelset
) -> str | None:
    """DR-026: AG_naam volgens NC-06, in hoofdletters (B-9).

    Args:
        product_code: Product_code.
        database_suffix: Database_suffix van de database van de AG.
        regelset: Regelset van het product.

    Returns:
        Bijv. `ADA_AG` of `ADA_REPORT_AG`, of None als Product_code ontbreekt.
    """
    if not product_code:
        return None
    values = {"product_code": product_code, "suffix": database_suffix or ""}
    return regelset.convention(RegelCode.NC_06).render(values, met_suffix=bool(database_suffix))


def derive_ag_listener_naam(
    product_code: str | None,
    database_suffix: str | None,
    omgeving: Omgeving | None,
    regelset: Regelset,
) -> str | None:
    """DR-027: AG_listener_naam volgens NC-07, in hoofdletters (B-9).

    Args:
        product_code: Product_code.
        database_suffix: Database_suffix van de database van de AG.
        omgeving: Effectieve omgeving van de AG.
        regelset: Regelset van het product.

    Returns:
        Bijv. `ADA_AGLP`; None als invoer ontbreekt of NC-07 geen waarde voor de omgeving heeft.
    """
    if not product_code or omgeving is None:
        return None
    values = {"product_code": product_code, "suffix": database_suffix or ""}
    return regelset.convention(RegelCode.NC_07).render(
        values, omgeving=omgeving, met_suffix=bool(database_suffix)
    )


def check_ag_listener_naam(
    ag_listener_naam: str | None, omgeving: Omgeving | None, refdata: ReferenceData
) -> Bevinding | None:
    """DR-028: bevinding Onvolledig als NC-07 voor de (overschreven) omgeving niets oplevert.

    Args:
        ag_listener_naam: Effectieve AG_listener_naam.
        omgeving: Effectieve omgeving van de AG.
        refdata: Actuele referentiedata (labels).

    Returns:
        De bevinding, of None.
    """
    if ag_listener_naam or omgeving is None:
        return None
    return onvolledig(
        "DR-028",
        f"Geen conventie voor AG_listener_naam in omgeving {refdata.omgeving_label(omgeving)}",
        "ag_listener_naam",
    )


def derive_ag_omgeving(database: Database) -> Omgeving:
    """DR-028: de omgeving van een AG is die van haar database.

    Args:
        database: De database waarvoor de AG is aangemaakt.

    Returns:
        De omgeving.
    """
    return database.omgeving


def derive_ag_listener_poort(refdata: ReferenceData) -> str | None:
    """DR-028: AG_listener_poort = standaardwaarde van `ag_listener_poort` (beginwaarde 1433).

    Args:
        refdata: Actuele referentiedata (standaardwaarden).

    Returns:
        De standaardpoort, of None.
    """
    return refdata.standaardwaarden.get(Keuzelijst.AG_LISTENER_POORT)


def derive_cluster_members(
    cluster_type: ClusterType, omgeving: Omgeving | None, vms: Iterable[Vm], refdata: ReferenceData
) -> tuple[Vm, ...]:
    """DR-029: Cluster_members: DBS-servers met het OS van het clustertype in dezelfde omgeving.

    Een cluster bevat OLTP-databases; die staan alleen op een server met DBS in de naam (1.23).
    AG → OS van MSSQL (Windows); InnoDB Cluster → OS van MySQL (Ubuntu), via RD-08.

    Args:
        cluster_type: AG of InnoDB.
        omgeving: Effectieve omgeving van het cluster.
        vms: De VM's die aan het product gekoppeld zijn.
        refdata: Actuele referentiedata.

    Returns:
        De leden, gesorteerd op Server_naam (leeg → VR-013).
    """
    os_codes = {r.os for r in refdata.rdbms_for_cluster_type(cluster_type)}
    return tuple(
        sorted(
            (
                vm
                for vm in vms
                if vm.alias == ServerAlias.DBS and vm.os in os_codes and vm.omgeving == omgeving
            ),
            key=lambda vm: vm.server_naam,
        )
    )
