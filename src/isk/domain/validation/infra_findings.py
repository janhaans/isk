"""Alle bevindingen van de databases, clusters en loadbalancers van een product (PRD §7.3)."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from functools import partial
from ipaddress import ip_address

from isk.domain.codes import DatabaseRol, VeldStatusCode
from isk.domain.derivation.cluster import check_ag_listener_naam, check_database_cluster
from isk.domain.derivation.database import (
    check_database_server_proposal,
    check_rdbms_licentie,
    propose_database_server,
)
from isk.domain.derivation.loadbalancer import check_type_lb
from isk.domain.infra_state import (
    AfgeleidObject,
    AvailabilityGroupState,
    Cluster,
    DatabaseState,
    InfraState,
    InnodbClusterState,
    LoadbalancerState,
    Onderdeel,
    ProductBasis,
    obsolete_keys,
    omgeving_code,
)
from isk.domain.model import Vm
from isk.domain.overrides import check_override_drift
from isk.domain.validation.findings import Bevinding, fout, onvolledig, waarschuwing
from isk.domain.validation.infrastructure import (
    check_cluster_members,
    check_cluster_placement,
    check_database_cluster_type,
    check_database_naam_omgeving,
    check_database_naam_unique,
    check_database_server,
    check_lb_beheer,
    check_loadbalancer_placement,
    check_server_pool,
)
from isk.domain.validation.rules import (
    check_convention_deviation,
    check_database_suffix,
    check_obsolete_derived_object,
    check_required,
)

GEGENEREERDE_NAMEN = frozenset({"database_naam", "lb_vip_naam", "ag_naam", "ag_listener_naam"})
"""VR-023: namen volgens NC-04 t/m NC-07."""

type Sleutel = tuple[str, str]
"""Soort en sleutel van een object."""


def object_label(obj: Onderdeel, basis: ProductBasis) -> str:
    """Geef de leesbare naam van een object.

    Args:
        obj: Het object.
        basis: Gegevens van het product.

    Returns:
        De naam; een InnoDB Cluster heeft alleen een weergavenaam (A-39).
    """
    if not isinstance(obj, InnodbClusterState):
        return obj.naam
    omgeving = basis.refdata.omgeving_label(omgeving_code(obj.omgeving))
    return f"{obj.naam} {basis.product_code.upper()} {omgeving}"


def object_title(obj: AfgeleidObject, basis: ProductBasis) -> str:
    """Geef de naam van een afgeleid object met zijn soort, bijv. `AG ADA_AG`.

    Args:
        obj: Het object.
        basis: Gegevens van het product.

    Returns:
        De naam.
    """
    label = object_label(obj, basis)
    if isinstance(obj, LoadbalancerState):
        return f"Loadbalancer {label}"
    return f"AG {label}" if isinstance(obj, AvailabilityGroupState) else label


def cluster_title(cluster: Cluster, basis: ProductBasis) -> str:
    """Geef de naam van een cluster met zijn omgeving; een AG heet in A en P hetzelfde (DR-026).

    Args:
        cluster: Het cluster.
        basis: Gegevens van het product.

    Returns:
        Bijv. `AG ADA_AG in Productie`; bij een InnoDB Cluster staat de omgeving al in de naam.
    """
    titel = object_title(cluster, basis)
    if not isinstance(cluster, AvailabilityGroupState):
        return titel
    return f"{titel} in {basis.refdata.omgeving_label(omgeving_code(cluster.omgeving))}"


def check_ip(veldnaam: str, waarde: str | None) -> Bevinding | None:
    """AR-10: een VIP is bij voorkeur een IPv4- of IPv6-adres (§6.3.6, §6.3.8).

    Args:
        veldnaam: v2-veldnaam.
        waarde: Het adres, of None.

    Returns:
        Een waarschuwing, of None.
    """
    if waarde is None:
        return None
    try:
        ip_address(waarde)
    except ValueError:
        melding = f"{veldnaam} {waarde} is geen geldig IPv4- of IPv6-adres."
        return waarschuwing("AR-10", melding, veldnaam.lower())
    return None


@dataclass(frozen=True)
class InfraCheck:
    """Controleert de objecten van één product.

    Attributes:
        state: De afgeleide stand.
        basis: Gegevens van het product.
        labels: Per veld het label per code, voor de melding van VR-015.
    """

    state: InfraState
    basis: ProductBasis
    labels: Mapping[str, Mapping[str, str]]

    def text(self, veld: str, waarde: object) -> str:
        """Geef een waarde zoals een scherm haar toont.

        Args:
            veld: Het veld.
            waarde: Een code, naam, lijst of afleidingssleutel.

        Returns:
            De leesbare tekst.
        """
        if isinstance(waarde, tuple):
            return ", ".join(waarde) or "(leeg)"
        if waarde is None:
            return ""
        if veld == "cluster":
            cluster = next((c for c in self.state.clusters if c.sleutel == waarde), None)
            return object_label(cluster, self.basis) if cluster else "een eigen cluster"
        return self.labels.get(veld, {}).get(str(waarde), str(waarde))

    def _general(self, obj: Onderdeel) -> Iterable[Bevinding | None]:
        """VR-015 en VR-023 voor elk object."""
        for veld, label in obj.velden.items():
            waarde = getattr(obj, veld)
            drift = check_override_drift(waarde, partial(self.text, veld))
            if drift:
                titel = object_label(obj, self.basis)
                yield replace(drift, veld=veld, onderdeel=f"{titel}, {label}")
            if veld in GEGENEREERDE_NAMEN and waarde.status is VeldStatusCode.OVERSCHREVEN:
                yield check_convention_deviation(label, waarde.waarde, waarde.afgeleide_waarde)

    def _database(self, db: DatabaseState) -> Iterable[Bevinding | None]:
        refdata, gegevens = self.basis.refdata, db.gegevens
        andere = (d.gegevens for d in self.state.databases)
        yield check_database_suffix(db.database_suffix)
        yield check_database_naam_unique(gegevens, andere, refdata)
        if db.database_naam.status is VeldStatusCode.OVERSCHREVEN:
            yield check_database_naam_omgeving(gegevens, self.basis.regelset, refdata)
        yield check_rdbms_licentie(db.rdbms, db.rdbms_licentie.waarde, refdata)
        yield check_database_cluster(gegevens, db.cluster.waarde, refdata)
        cluster = next((c for c in self.state.clusters if c.sleutel == db.cluster.waarde), None)
        soort = cluster.cluster_type if cluster else None
        yield check_database_cluster_type(gegevens, soort, refdata)
        server = self.basis.find_vm(db.database_server.waarde)
        eigen = {vm.id for vm in self.basis.vms}
        yield from check_database_server(gegevens, server, eigen, refdata)
        yield from self._missing(db)

    def _missing(self, db: DatabaseState) -> Iterable[Bevinding | None]:
        """VR-016, DR-024: lege verplichte velden van een opgeslagen database (FR-063)."""
        yield from check_required("database", required_values(db))
        if db.database_server.waarde is not None:
            return
        voorstel = propose_database_server(db.gegevens, self.basis.vms, self.basis.refdata)
        yield check_database_server_proposal(db.gegevens, voorstel, self.basis.refdata)
        if voorstel.kandidaten:
            yield onvolledig("VR-016", "Database_server ontbreekt.", "database_server")

    def _loadbalancer(self, lb: LoadbalancerState) -> Iterable[Bevinding | None]:
        refdata = self.basis.refdata
        omgeving = omgeving_code(lb.omgeving)
        yield from check_loadbalancer_placement(lb.naam, lb.tier.waarde, omgeving, refdata)
        yield check_server_pool(lb.naam, list(self._vms(lb.server_pool.waarde)))
        yield check_lb_beheer(lb.beheer.waarde)
        if lb.type_lb.waarde is None:
            yield check_type_lb(self.basis.tenant_ap, refdata)
        yield check_ip("LB_VIP", lb.lb_vip)

    def _vms(self, namen: tuple[str, ...] | None) -> Iterable[Vm]:
        return (vm for vm in map(self.basis.find_vm, namen or ()) if vm is not None)

    def _cluster(self, cluster: Cluster) -> Iterable[Bevinding | None]:
        refdata = self.basis.refdata
        omgeving = omgeving_code(cluster.omgeving)
        # Hoort een database hier helemaal niet, dan staat dat al bij de database zelf.
        databases = [
            db.gegevens
            for db in self.state.databases_in(cluster.sleutel)
            if check_database_cluster_type(db.gegevens, cluster.cluster_type, refdata) is None
        ]
        titel = object_title(cluster, self.basis)
        yield from check_cluster_placement(
            titel, cluster.cluster_type, omgeving, databases, refdata
        )
        leden = cluster.cluster_members.waarde or ()
        yield check_cluster_members(object_label(cluster, self.basis), len(leden))
        if isinstance(cluster, AvailabilityGroupState):
            yield check_ag_listener_naam(cluster.ag_listener_naam.waarde, omgeving, refdata)
            yield check_ip("AG_listener_VIP", cluster.ag_listener_vip)

    def _specific(self, obj: Onderdeel) -> Iterable[Bevinding | None]:
        if isinstance(obj, DatabaseState):
            return self._database(obj)
        if isinstance(obj, LoadbalancerState):
            return self._loadbalancer(obj)
        return self._cluster(obj)

    def findings(self) -> dict[Sleutel, tuple[Bevinding, ...]]:
        """Controleer alle objecten.

        Returns:
            De bevindingen per object, met de naam van het object als onderdeel.
        """
        vervallen = obsolete_keys(self.state, self.basis)
        resultaat = {}
        for obj in self.state.onderdelen:
            gevonden = [*self._specific(obj), *self._general(obj)]
            if not isinstance(obj, DatabaseState) and obj.sleutel in vervallen:
                gevonden.append(check_obsolete_derived_object(object_title(obj, self.basis)))
            label = object_label(obj, self.basis)
            resultaat[(obj.soort, obj.sleutel)] = tuple(
                replace(b, onderdeel=b.onderdeel or label) for b in gevonden if b is not None
            )
        return resultaat


def required_values(db: DatabaseState) -> dict[str, str | None]:
    """FR-063: de verplichte velden van een database, zonder Database_server of Cluster.

    Args:
        db: De database.

    Returns:
        De effectieve waarde per veld.
    """
    return {
        "database_naam": db.database_naam.waarde,
        "database_rol": db.database_rol,
        "rdbms": db.rdbms,
        "rdbms_versie": db.rdbms_versie,
    }


def check_one_database_per_ag(state: InfraState) -> tuple[Bevinding, ...]:
    """AR-10, B-9: een AG bevat precies één database; meer is niet op te slaan.

    Args:
        state: De afgeleide stand.

    Returns:
        Een Fout per AG met meer dan één database.
    """
    fouten = []
    for ag in state.availability_groups:
        namen = [db.naam for db in state.databases_in(ag.sleutel)]
        if len(namen) > 1:
            melding = f"AG {ag.naam} kan maar één database bevatten, niet {' en '.join(namen)}."
            fouten.append(fout("AR-10", melding, "cluster"))
    return tuple(fouten)


def check_suffix_free(db: DatabaseState, andere: Iterable[DatabaseState]) -> Bevinding | None:
    """VR-009, besluit 1.27: elke nieuwe OLTP-database met hetzelfde RDBMS heeft een eigen suffix.

    De namen van een AG en haar listener volgen uit het suffix, niet uit de databasenaam (DR-026,
    DR-027). Met een zelf ingevulde Database_naam zouden er anders twee gelijke AG's ontstaan.

    Args:
        db: De nieuwe database.
        andere: De al opgeslagen databases van het product.

    Returns:
        Een Fout als het suffix, of het ontbreken ervan, al in gebruik is; anders None.
    """
    sleutel = (DatabaseRol.OLTP, db.rdbms, db.database_suffix)
    if db.database_rol != DatabaseRol.OLTP or sleutel not in {
        (d.database_rol, d.rdbms, d.database_suffix) for d in andere
    }:
        return None
    if db.database_suffix is None:
        melding = "Er is al een OLTP-database zonder Database_suffix. Vul een Database_suffix in."
    else:
        melding = (
            f"Er is al een OLTP-database met Database_suffix {db.database_suffix}. "
            "Vul een andere Database_suffix in."
        )
    return fout("VR-009", melding, "database_suffix")
