"""Databases, clusters en loadbalancers: omzetting tussen ORM-rijen en `InfraState` (§6.3.6-9).

Een Server_naam vervangt in de stand de sleutel van een VM en een afleidingssleutel die van een
cluster (zie `isk.domain.infra_state`). Lijsten staan in `veldstatus` als JSON (§6.4).
"""

import json
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from isk.domain.infra_state import (
    AvailabilityGroupState,
    DatabaseState,
    InfraState,
    InnodbClusterState,
    LoadbalancerState,
    Onderdeel,
)
from isk.domain.overrides import Veld
from isk.persistence import models as orm
from isk.persistence.models import AvailabilityGroup, Database, InnodbCluster, Loadbalancer, Vm
from isk.persistence.repositories.refdata import TYPE_LB
from isk.persistence.repositories.veldstatus import delete_fields, load_rows, store_field, to_field
from isk.persistence.repositories.vm import RefItem, VmRefs, load_choice_list, load_tiers

type InfraRow = Database | Loadbalancer | AvailabilityGroup | InnodbCluster

LIJSTVELDEN = frozenset({"server_pool", "cluster_members"})
SOORTEN: Mapping[str, type[InfraRow]] = {
    "database": Database,
    "loadbalancer": Loadbalancer,
    "availability_group": AvailabilityGroup,
    "innodb_cluster": InnodbCluster,
}
"""ORM-model per soort; de soort is de tabelnaam."""


@dataclass
class InfraRows:
    """De rijen van één product, per soort en per sleutel (zie `Onderdeel.sleutel`)."""

    product_id: int
    per_soort: dict[str, dict[str, Any]] = field(
        default_factory=lambda: {soort: {} for soort in SOORTEN}
    )

    def get(self, soort: str, sleutel: str) -> Any:
        """Geef een rij.

        Args:
            soort: Tabelnaam.
            sleutel: Sleutel van het object.

        Returns:
            De rij, of None.
        """
        return self.per_soort[soort].get(sleutel)

    def key_of(self, soort: str, rij_id: int) -> str | None:
        """Zoek de sleutel van een object bij het id van zijn rij.

        Args:
            soort: Tabelnaam.
            rij_id: Id van de rij.

        Returns:
            De sleutel, of None als het product deze rij niet heeft.
        """
        rijen = self.per_soort.get(soort, {}).items()
        return next((sleutel for sleutel, rij in rijen if rij.id == rij_id), None)


def load_infra_refs(session: Session) -> VmRefs:
    """Laad de referentiewaarden van databases, clusters en loadbalancers.

    Args:
        session: Open sessie.

    Returns:
        De waarden per veld; versies en licenties met hun RDBMS.
    """
    rdbms = session.scalars(select(orm.Rdbms).order_by(orm.Rdbms.volgorde)).all()
    codes = {r.id: r.code for r in rdbms}

    def per_rdbms(model: type[orm.RdbmsVersie] | type[orm.RdbmsLicentie]) -> tuple[RefItem, ...]:
        rijen: Iterable[Any] = session.scalars(select(model).order_by(model.volgorde))
        return tuple(RefItem(r.id, r.code, r.label, r.actief, codes[r.rdbms_id]) for r in rijen)

    lijsten = ("omgeving", "beheer", "database_rol", "server_poort", TYPE_LB)
    return VmRefs(
        {
            **{lijst: load_choice_list(session, lijst) for lijst in lijsten},
            "tier": load_tiers(session),
            "rdbms": tuple(RefItem(r.id, r.code, r.label, r.actief) for r in rdbms),
            "rdbms_versie": per_rdbms(orm.RdbmsVersie),
            "rdbms_licentie": per_rdbms(orm.RdbmsLicentie),
        }
    )


def _list_field(rij: orm.Veldstatus | None, waarde: tuple[str, ...]) -> Veld[tuple[str, ...]]:
    def lijst(tekst: str | None) -> tuple[str, ...] | None:
        return None if tekst is None else tuple(json.loads(tekst))

    if rij is None:
        return Veld(waarde=waarde, afgeleide_waarde=waarde)
    basis = to_field(rij, None)
    return Veld(
        waarde,
        basis.status,
        lijst(basis.afgeleide_waarde),
        lijst(basis.afgeleide_waarde_bij_overschrijving),
    )


def _as_text(veld: Veld[Any]) -> Veld[str]:
    """§6.4: een lijst gaat als JSON naar `veldstatus`."""

    def tekst(waarde: Any) -> str | None:
        return json.dumps(waarde, ensure_ascii=False) if isinstance(waarde, tuple) else waarde

    return Veld(
        tekst(veld.waarde),
        veld.status,
        tekst(veld.afgeleide_waarde),
        tekst(veld.afgeleide_waarde_bij_overschrijving),
    )


@dataclass
class _Reader:
    """Zet de rijen van veel producten om, met alle hulptabellen al geladen."""

    refs: VmRefs
    server_namen: Mapping[int, str]
    statussen: Mapping[str, Mapping[tuple[int, str], orm.Veldstatus]]

    def _code(self, veld: str, rij_id: int | None) -> str | None:
        return next((i.code for i in self.refs.items(veld) if i.id == rij_id), None)

    def _fields(self, soort: str, rij_id: int, waarden: Mapping[str, Any]) -> dict[str, Any]:
        rijen = self.statussen[soort]
        return {
            veld: (_list_field if veld in LIJSTVELDEN else to_field)(
                rijen.get((rij_id, veld)), waarde
            )
            for veld, waarde in waarden.items()
        }

    def database(self, db: Database, cluster: str | None) -> DatabaseState:
        waarden = {
            "omgeving": db.omgeving,
            "database_naam": db.database_naam,
            "beheer": self._code("beheer", db.beheer_id),
            "rdbms_licentie": self._code("rdbms_licentie", db.rdbms_licentie_id),
            "database_server": self.server_namen.get(db.database_server_id or 0),
            "cluster": cluster,
        }
        return DatabaseState(
            id=db.id,
            database_rol=self._code("database_rol", db.database_rol_id) or "",
            rdbms=self._code("rdbms", db.rdbms_id) or "",
            rdbms_versie=self._code("rdbms_versie", db.rdbms_versie_id),
            database_suffix=db.database_suffix,
            reeks=db.reeks,
            **self._fields("database", db.id, waarden),
        )

    def loadbalancer(self, lb: Loadbalancer) -> LoadbalancerState:
        waarden = {
            "lb_vip_naam": lb.lb_vip_naam,
            "type_lb": self._code(TYPE_LB, lb.type_lb_id),
            "tier": self._code("tier", lb.tier_id),
            "omgeving": lb.omgeving,
            "beheer": self._code("beheer", lb.beheer_id),
            "server_poort": self._code("server_poort", lb.server_poort_id),
            "server_pool": _member_names(lb.server_pool),
        }
        velden = self._fields("loadbalancer", lb.id, waarden)
        return LoadbalancerState(lb.afleidingssleutel, lb.lb_vip, **velden)

    def availability_group(self, ag: AvailabilityGroup) -> AvailabilityGroupState:
        waarden = {
            "ag_naam": ag.ag_naam,
            "omgeving": ag.omgeving,
            "ag_listener_naam": ag.ag_listener_naam,
            "ag_listener_poort": str(ag.ag_listener_poort),
            "cluster_members": _member_names(ag.cluster_members),
        }
        velden = self._fields("availability_group", ag.id, waarden)
        return AvailabilityGroupState(ag.afleidingssleutel, ag.ag_listener_vip, **velden)

    def innodb_cluster(self, cluster: InnodbCluster) -> InnodbClusterState:
        waarden = {
            "omgeving": cluster.omgeving,
            "cluster_members": _member_names(cluster.cluster_members),
        }
        velden = self._fields("innodb_cluster", cluster.id, waarden)
        return InnodbClusterState(cluster.afleidingssleutel, **velden)


def _member_names(vms: Iterable[Vm]) -> tuple[str, ...]:
    return tuple(sorted(vm.server_naam for vm in vms))


def load_infrastructure(
    session: Session, product_ids: Collection[int], refs: VmRefs
) -> dict[int, tuple[InfraRows, InfraState]]:
    """Laad de databases, clusters en loadbalancers van veel producten ineens (NFR-001).

    Args:
        session: Open sessie.
        product_ids: De producten.
        refs: Referentiewaarden (`load_infra_refs`).

    Returns:
        Per product de rijen en de stand.
    """

    def rijen(model: Any, *opties: Any) -> list[Any]:
        statement = select(model).where(model.product_id.in_(product_ids)).options(*opties)
        return list(session.scalars(statement.order_by(model.id)))

    per_model: dict[str, list[Any]] = {
        "database": rijen(Database),
        "loadbalancer": rijen(Loadbalancer, selectinload(Loadbalancer.server_pool)),
        "availability_group": rijen(
            AvailabilityGroup, selectinload(AvailabilityGroup.cluster_members)
        ),
        "innodb_cluster": rijen(InnodbCluster, selectinload(InnodbCluster.cluster_members)),
    }
    servers = {db.database_server_id for db in per_model["database"]} - {None}
    namen = session.execute(select(Vm.id, Vm.server_naam).where(Vm.id.in_(servers)))
    reader = _Reader(
        refs,
        {rij.id: rij.server_naam for rij in namen},
        {s: load_rows(session, s, [r.id for r in lijst]) for s, lijst in per_model.items()},
    )
    per_product = {product_id: InfraRows(product_id) for product_id in product_ids}
    for soort, lijst in per_model.items():
        for rij in lijst:
            sleutel = str(rij.id) if soort == "database" else rij.afleidingssleutel
            per_product[rij.product_id].per_soort[soort][sleutel] = rij
    return {product_id: (r, _to_state(r, reader)) for product_id, r in per_product.items()}


def _to_state(rijen: InfraRows, reader: _Reader) -> InfraState:
    ags = rijen.per_soort["availability_group"].values()
    innodb = rijen.per_soort["innodb_cluster"].values()
    clusters = {ag.database_id: ag.afleidingssleutel for ag in ags}
    sleutels = {cluster.id: cluster.afleidingssleutel for cluster in innodb}
    return InfraState(
        tuple(
            reader.database(db, clusters.get(db.id) or sleutels.get(db.innodb_cluster_id))
            for db in rijen.per_soort["database"].values()
        ),
        tuple(reader.loadbalancer(lb) for lb in rijen.per_soort["loadbalancer"].values()),
        tuple(reader.availability_group(ag) for ag in ags),
        tuple(reader.innodb_cluster(cluster) for cluster in innodb),
    )


def find_vms(session: Session, server_namen: Collection[str]) -> dict[str, Vm]:
    """Zoek VM's op naam.

    Args:
        session: Open sessie.
        server_namen: De namen.

    Returns:
        De gevonden VM's per naam.
    """
    vms = session.scalars(select(Vm).where(Vm.server_naam.in_(server_namen)))
    return {vm.server_naam: vm for vm in vms}


def servers_with_alias(session: Session, alias: str, omgeving: str, os: str) -> list[str]:
    """DR-024: zoek de databaseservers van alle producten die in een omgeving passen.

    Args:
        session: Open sessie.
        alias: Rol in de Server_naam, `DBS` of `DBE`.
        omgeving: Omgevingscode.
        os: OS-code.

    Returns:
        De Server_namen, gesorteerd.
    """
    statement = (
        select(Vm.server_naam)
        .join(orm.Os, orm.Os.id == Vm.os_id)
        .where(Vm.alias == alias, Vm.omgeving == omgeving, orm.Os.code == os)
    )
    return list(session.scalars(statement.order_by(Vm.server_naam)))


def products_with_server(session: Session, vm_id: int) -> dict[int, list[str]]:
    """Zoek de producten met een database die op een VM staat (VR-011).

    Args:
        session: Open sessie.
        vm_id: De VM.

    Returns:
        Per product-ID de namen van de databases.
    """
    rijen = session.execute(
        select(Database.product_id, Database.database_naam)
        .where(Database.database_server_id == vm_id)
        .order_by(Database.database_naam)
    )
    resultaat: dict[int, list[str]] = defaultdict(list)
    for product_id, naam in rijen:
        resultaat[product_id].append(naam or "")
    return resultaat


@dataclass
class InfraWriter:
    """Schrijft objecten van één product weg, inclusief veldstatus (zonder audit).

    Attributes:
        session: Open sessie binnen een transactie.
        rijen: De rijen van het product; nieuwe rijen komen erbij.
        refs: Referentiewaarden.
        gebruiker_id: Wie de wijziging veroorzaakte.
    """

    session: Session
    rijen: InfraRows
    refs: VmRefs
    gebruiker_id: int

    def _id(self, veld: str, code: str | None, ouder: str | None = None) -> int | None:
        return self.refs.id(veld, code, ouder)

    def _database_columns(self, rij: Database, db: DatabaseState, vms: Mapping[str, Vm]) -> None:
        server = vms.get(db.database_server.waarde or "")
        innodb = self.rijen.get("innodb_cluster", db.cluster.waarde or "")
        waarden = {
            "database_suffix": db.database_suffix,
            "database_naam": db.database_naam.waarde,
            "database_rol_id": self._id("database_rol", db.database_rol),
            "omgeving": db.omgeving.waarde,
            "beheer_id": self._id("beheer", db.beheer.waarde),
            "rdbms_id": self._id("rdbms", db.rdbms),
            "rdbms_versie_id": self._id("rdbms_versie", db.rdbms_versie, db.rdbms),
            "rdbms_licentie_id": self._id("rdbms_licentie", db.rdbms_licentie.waarde, db.rdbms),
            "database_server_id": server.id if server else None,
            "innodb_cluster_id": innodb.id if innodb else None,
            "reeks": db.reeks,
        }
        _set_columns(rij, waarden)

    def _loadbalancer_columns(
        self, rij: Loadbalancer, lb: LoadbalancerState, vms: Mapping[str, Vm]
    ) -> None:
        waarden = {
            "lb_vip_naam": lb.naam,
            "lb_vip": lb.lb_vip,
            "type_lb_id": self._id(TYPE_LB, lb.type_lb.waarde),
            "tier_id": self._id("tier", lb.tier.waarde),
            "omgeving": lb.omgeving.waarde,
            "beheer_id": self._id("beheer", lb.beheer.waarde),
            "server_poort_id": self._id("server_poort", lb.server_poort.waarde),
            "server_pool": [vms[naam] for naam in lb.server_pool.waarde or ()],
        }
        _set_columns(rij, waarden)

    def _ag_columns(
        self, rij: AvailabilityGroup, ag: AvailabilityGroupState, vms: Mapping[str, Vm]
    ) -> None:
        waarden = {
            "ag_naam": ag.naam,
            "omgeving": ag.omgeving.waarde,
            "ag_listener_naam": ag.ag_listener_naam.waarde,
            "ag_listener_vip": ag.ag_listener_vip,
            "ag_listener_poort": int(ag.ag_listener_poort.waarde or 0),
            "cluster_members": [vms[naam] for naam in ag.cluster_members.waarde or ()],
        }
        _set_columns(rij, waarden)

    def write(self, obj: Onderdeel, vms: Mapping[str, Vm]) -> Any:
        """Schrijf een object naar zijn (eventueel nieuwe) rij en `veldstatus`.

        De koppeling van een AG met haar database gaat apart (`link_ag_databases`).

        Args:
            obj: Het gecontroleerde object.
            vms: De genoemde VM's per naam.

        Returns:
            De rij; bij een nieuwe database staat zij nog niet onder haar sleutel in `rijen`.
        """
        rij = self.rijen.get(obj.soort, obj.sleutel)
        if rij is None:
            rij = SOORTEN[obj.soort](product_id=self.rijen.product_id)
        if isinstance(obj, DatabaseState):
            self._database_columns(rij, obj, vms)
        elif isinstance(obj, LoadbalancerState):
            self._loadbalancer_columns(rij, obj, vms)
        elif isinstance(obj, AvailabilityGroupState):
            self._ag_columns(rij, obj, vms)
        else:
            leden = [vms[naam] for naam in obj.cluster_members.waarde or ()]
            _set_columns(rij, {"omgeving": obj.omgeving.waarde, "cluster_members": leden})
        if not isinstance(obj, DatabaseState):
            rij.afleidingssleutel = obj.sleutel
        rij.gewijzigd_door = self.gebruiker_id
        self.session.add(rij)
        self.session.flush()
        sleutel = str(rij.id) if isinstance(obj, DatabaseState) else obj.sleutel
        self.rijen.per_soort[obj.soort][sleutel] = rij
        for veld in obj.velden:
            tekst = _as_text(getattr(obj, veld))
            store_field(
                self.session, obj.soort, rij.id, veld, tekst, gebruiker_id=self.gebruiker_id
            )
        return rij

    def link_ag_databases(self, state: InfraState) -> None:
        """Zet de database van elke AG; eerst loslaten, want een database staat in één AG (B-9).

        Args:
            state: De nieuwe stand.
        """
        nieuw = {db.cluster.waarde: db.id for db in state.databases}
        ags = self.rijen.per_soort["availability_group"]
        gewijzigd = {s: rij for s, rij in ags.items() if rij.database_id != nieuw.get(s)}
        for rij in gewijzigd.values():
            rij.database_id = None
        self.session.flush()
        for sleutel, rij in gewijzigd.items():
            rij.database_id = nieuw.get(sleutel)
        self.session.flush()

    def delete(self, obj: Onderdeel) -> None:
        """Verwijder een object met zijn veldstatussen en koppelingen.

        Args:
            obj: Het object.
        """
        rij = self.rijen.per_soort[obj.soort].pop(obj.sleutel)
        delete_fields(self.session, obj.soort, rij.id)
        self.session.delete(rij)
        self.session.flush()


def _set_columns(rij: Any, waarden: Mapping[str, Any]) -> None:
    for kolom, waarde in waarden.items():
        setattr(rij, kolom, waarde)


def object_ids(session: Session, product_id: int) -> dict[str, list[int]]:
    """FR-101: geef de databasesleutels van de objecten van een product, per soort.

    Args:
        session: Open sessie.
        product_id: Het product.

    Returns:
        De sleutels per soort.
    """
    return {
        soort: list(session.scalars(select(model.id).where(model.product_id == product_id)))
        for soort, model in SOORTEN.items()
    }


def delete_infrastructure(session: Session, product_id: int) -> None:
    """FR-100, §6.5: verwijder veldstatussen, loadbalancers, clusters en databases van een product.

    Clusterleden en Server_pool verdwijnen met hun eigenaar (`ON DELETE CASCADE`).

    Args:
        session: Open sessie binnen een transactie.
        product_id: Het product.
    """
    for soort, ids in object_ids(session, product_id).items():
        session.execute(
            delete(orm.Veldstatus).where(
                orm.Veldstatus.entiteit_type == soort, orm.Veldstatus.entiteit_id.in_(ids)
            )
        )
    for model in (Loadbalancer, AvailabilityGroup, Database, InnodbCluster):
        session.execute(delete(model).where(model.product_id == product_id))
