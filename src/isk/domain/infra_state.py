"""Databases, clusters en loadbalancers van een product: afleiden en overschrijven (AR-1).

Een object bevat codes en namen, geen databasesleutels: een VM staat erin met haar Server_naam
(uniek en vast, FR-040) en een cluster met zijn afleidingssleutel (AR-9). Een cluster heeft geen
eigen gegeven "Database(s)": dat volgt uit het veld Cluster van de databases, één gegeven met
twee weergaven (DR-028, DR-030).
"""

from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any, ClassVar

from isk.domain.codes import ClusterType, DatabaseRol, Omgeving, VeldStatusCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.cluster import (
    derive_ag_listener_naam,
    derive_ag_listener_poort,
    derive_ag_naam,
    derive_ag_omgeving,
    derive_cluster_members,
    derive_clusters,
)
from isk.domain.derivation.database import (
    derive_database_beheer,
    derive_database_naam,
    derive_rdbms_licentie,
    propose_database_server,
)
from isk.domain.derivation.loadbalancer import (
    derive_lb_beheer,
    derive_lb_tier_omgeving,
    derive_lb_vip_naam,
    derive_loadbalancers,
    derive_server_pool,
    derive_server_poort,
    derive_type_lb,
)
from isk.domain.derivation.objects import plan_derived_objects
from isk.domain.model import Database, Vm, availability_group_key
from isk.domain.overrides import (
    Veld,
    accept_proposal,
    apply_choice,
    apply_derivation,
    override,
    revert,
)
from isk.domain.refdata import ReferenceData

type Lijst = tuple[str, ...]
"""Waarde van een lijstveld: Server_namen, gesorteerd."""
type Keuzes = Mapping[str, str | Lijst | None]
"""Per veld de handmatige waarde, of None voor "automatisch"."""


@dataclass(frozen=True)
class ProductBasis:
    """Wat de afleidingen van een product nodig hebben naast de objecten zelf.

    Attributes:
        product_code: Product_code.
        tenant_ap: Tenant-ID van Tenant_AP, of None.
        regelset: Regelset van het product (FR-085).
        refdata: Actuele referentiedata.
        vms: De VM's die aan het product zijn gekoppeld.
        andere_vms: VM's van andere producten waar een database naar verwijst (VR-011).
    """

    product_code: str
    tenant_ap: str | None
    regelset: Regelset
    refdata: ReferenceData
    vms: tuple[Vm, ...] = ()
    andere_vms: tuple[Vm, ...] = ()

    def find_vm(self, server_naam: str | None) -> Vm | None:
        """Zoek een VM op naam.

        Args:
            server_naam: De naam, of None.

        Returns:
            De VM, of None.
        """
        alle = (*self.vms, *self.andere_vms)
        return next((vm for vm in alle if vm.server_naam == server_naam), None)


def omgeving_code(veld: Veld[str]) -> Omgeving:
    """Geef de effectieve omgeving; die is bij elk object altijd gevuld.

    Args:
        veld: Het veld Omgeving.

    Returns:
        De omgeving.
    """
    return Omgeving(veld.waarde or "")


@dataclass(frozen=True)
class DatabaseState:
    """De velden van een database (§6.3.7); een nog niet opgeslagen database heeft een id < 0."""

    soort: ClassVar[str] = "database"
    velden: ClassVar[Mapping[str, str]] = {
        "omgeving": "Omgeving",
        "database_naam": "Database_naam",
        "beheer": "Beheer",
        "rdbms_licentie": "RDBMS_licentie",
        "database_server": "Database_server",
        "cluster": "Cluster",
    }
    invoervelden: ClassVar[Mapping[str, str]] = {
        "database_suffix": "Database_suffix",
        "database_rol": "Database_rol",
        "rdbms": "RDBMS",
        "rdbms_versie": "RDBMS_versie",
    }
    vast: ClassVar[tuple[str, ...]] = (
        "database_naam",
        "omgeving",
        "database_rol",
        "database_suffix",
        "rdbms",
    )
    """FR-048, besluit 1.26: wat een database bepaalt, ligt na het opslaan vast."""

    id: int
    database_rol: str
    rdbms: str
    rdbms_versie: str | None = None
    database_suffix: str | None = None
    omgeving: Veld[str] = Veld()
    database_naam: Veld[str] = Veld()
    beheer: Veld[str] = Veld()
    rdbms_licentie: Veld[str] = Veld()
    database_server: Veld[str] = Veld()
    cluster: Veld[str] = Veld()
    reeks: int = 0
    """Dezelfde database in O, T, A en P heeft hetzelfde nummer binnen het product (FR-048)."""

    @property
    def sleutel(self) -> str:
        """Herkent de database binnen het product."""
        return str(self.id)

    @property
    def naam(self) -> str:
        """Leesbare naam."""
        return self.database_naam.waarde or ""

    @property
    def gegevens(self) -> Database:
        """De effectieve waarden zoals de afleidingsregels ze gebruiken (AR-10)."""
        return Database(
            id=self.id,
            omgeving=omgeving_code(self.omgeving),
            database_rol=DatabaseRol(self.database_rol),
            rdbms=self.rdbms,
            database_suffix=self.database_suffix,
            database_naam=self.database_naam.waarde,
        )


@dataclass(frozen=True)
class LoadbalancerState:
    """De velden van een loadbalancer (§6.3.6)."""

    soort: ClassVar[str] = "loadbalancer"
    velden: ClassVar[Mapping[str, str]] = {
        "lb_vip_naam": "LB_VIP_naam",
        "type_lb": "Type_LB",
        "tier": "Tier",
        "omgeving": "Omgeving",
        "beheer": "Beheer",
        "server_poort": "Server_poort",
        "server_pool": "Server_pool",
    }
    invoervelden: ClassVar[Mapping[str, str]] = {"lb_vip": "LB_VIP"}
    vast: ClassVar[tuple[str, ...]] = ("lb_vip_naam", "type_lb", "tier", "omgeving", "beheer")
    """FR-047, besluit 1.32: deze velden volgen altijd uit het product en zijn VM's."""

    sleutel: str
    lb_vip: str | None = None
    lb_vip_naam: Veld[str] = Veld()
    type_lb: Veld[str] = Veld()
    tier: Veld[str] = Veld()
    omgeving: Veld[str] = Veld()
    beheer: Veld[str] = Veld()
    server_poort: Veld[str] = Veld()
    server_pool: Veld[Lijst] = Veld()

    @property
    def naam(self) -> str:
        """Leesbare naam."""
        return self.lb_vip_naam.waarde or ""


@dataclass(frozen=True)
class AvailabilityGroupState:
    """De velden van een AG (§6.3.8); de database volgt uit het veld Cluster (DR-028)."""

    soort: ClassVar[str] = "availability_group"
    velden: ClassVar[Mapping[str, str]] = {
        "ag_naam": "AG_naam",
        "omgeving": "Omgeving",
        "ag_listener_naam": "AG_listener_naam",
        "ag_listener_poort": "AG_listener_poort",
        "cluster_members": "Cluster_members",
    }
    invoervelden: ClassVar[Mapping[str, str]] = {"ag_listener_vip": "AG_listener_VIP"}
    vast: ClassVar[tuple[str, ...]] = ()
    cluster_type: ClassVar[ClusterType] = ClusterType.AG

    sleutel: str
    ag_listener_vip: str | None = None
    ag_naam: Veld[str] = Veld()
    omgeving: Veld[str] = Veld()
    ag_listener_naam: Veld[str] = Veld()
    ag_listener_poort: Veld[str] = Veld()
    cluster_members: Veld[Lijst] = Veld()

    @property
    def naam(self) -> str:
        """Leesbare naam."""
        return self.ag_naam.waarde or ""


@dataclass(frozen=True)
class InnodbClusterState:
    """De velden van een InnoDB Cluster (§6.3.9); het heeft geen eigen naam (A-39)."""

    soort: ClassVar[str] = "innodb_cluster"
    velden: ClassVar[Mapping[str, str]] = {
        "omgeving": "Omgeving",
        "cluster_members": "Cluster_members",
    }
    invoervelden: ClassVar[Mapping[str, str]] = {}
    vast: ClassVar[tuple[str, ...]] = ()
    cluster_type: ClassVar[ClusterType] = ClusterType.INNODB

    sleutel: str
    omgeving: Veld[str] = Veld()
    cluster_members: Veld[Lijst] = Veld()

    @property
    def naam(self) -> str:
        """Leesbare naam zonder product en omgeving."""
        return "InnoDB Cluster"


type Cluster = AvailabilityGroupState | InnodbClusterState
type AfgeleidObject = LoadbalancerState | AvailabilityGroupState | InnodbClusterState
type Onderdeel = DatabaseState | AfgeleidObject


@dataclass(frozen=True)
class InfraState:
    """De databases, clusters en loadbalancers van één product."""

    databases: tuple[DatabaseState, ...] = ()
    loadbalancers: tuple[LoadbalancerState, ...] = ()
    availability_groups: tuple[AvailabilityGroupState, ...] = ()
    innodb_clusters: tuple[InnodbClusterState, ...] = ()

    @property
    def clusters(self) -> tuple[Cluster, ...]:
        """De AG's en InnoDB Clusters."""
        return (*self.availability_groups, *self.innodb_clusters)

    @property
    def onderdelen(self) -> tuple[Onderdeel, ...]:
        """Alle objecten."""
        return (*self.databases, *self.loadbalancers, *self.clusters)

    def find(self, soort: str, sleutel: str) -> Onderdeel | None:
        """Zoek een object.

        Args:
            soort: Tabelnaam, bijv. `loadbalancer`.
            sleutel: Database-id als tekst, of de afleidingssleutel.

        Returns:
            Het object, of None.
        """
        gevonden = (o for o in self.onderdelen if o.soort == soort and o.sleutel == sleutel)
        return next(gevonden, None)

    def databases_in(self, sleutel: str) -> tuple[DatabaseState, ...]:
        """DR-028, DR-030: de databases waarvan het (effectieve) cluster dit cluster is.

        Args:
            sleutel: Afleidingssleutel van het cluster.

        Returns:
            De databases.
        """
        return tuple(db for db in self.databases if db.cluster.waarde == sleutel)

    def with_object(self, nieuw: Onderdeel) -> "InfraState":
        """Vervang een object door een nieuwe versie met dezelfde sleutel.

        Args:
            nieuw: Het gewijzigde object.

        Returns:
            De nieuwe stand.
        """
        return self.map(
            lambda o: nieuw if (o.soort, o.sleutel) == (nieuw.soort, nieuw.sleutel) else o
        )

    def map(self, bewerk: Callable[[Any], Any]) -> "InfraState":
        """Pas een functie toe op elk object.

        Args:
            bewerk: Geeft een object van dezelfde soort terug.

        Returns:
            De nieuwe stand.
        """
        return InfraState(
            tuple(bewerk(o) for o in self.databases),
            tuple(bewerk(o) for o in self.loadbalancers),
            tuple(bewerk(o) for o in self.availability_groups),
            tuple(bewerk(o) for o in self.innodb_clusters),
        )


def with_fields[O: Onderdeel](obj: O, velden: Mapping[str, Any]) -> O:
    """Vervang velden waarvan de naam pas tijdens het draaien bekend is.

    Args:
        obj: Het object.
        velden: De nieuwe waarde per veldnaam.

    Returns:
        Het gewijzigde object.
    """
    return replace(obj, **velden)


def _derive[O: Onderdeel](obj: O, **afgeleid: str | Lijst | None) -> O:
    """AR-1 stap 4: verwerk de afgeleide waarde van een aantal velden."""
    velden = {v: apply_derivation(getattr(obj, v), w) for v, w in afgeleid.items()}
    return with_fields(obj, velden)


def _names(vms: Iterable[Vm]) -> Lijst:
    return tuple(vm.server_naam for vm in vms)


def _derive_database_server(db: DatabaseState, basis: ProductBasis) -> Veld[str]:
    """DR-024, FR-023: vul de enige kandidaat in; daarna wijzigt de waarde niet meer vanzelf."""
    voorstel = propose_database_server(db.gegevens, basis.vms, basis.refdata)
    if not voorstel.van_toepassing:
        return Veld()  # FR-049: een OLTP-database in A of P heeft geen Database_server.
    naam = voorstel.voorstel.server_naam if voorstel.voorstel else None
    if db.database_server.status is VeldStatusCode.AUTOMATISCH and naam:
        return accept_proposal(db.database_server, naam)
    return apply_derivation(db.database_server, naam)


def _derive_database(db: DatabaseState, basis: ProductBasis) -> DatabaseState:
    """DR-020, DR-022, DR-023, DR-024 met de effectieve omgeving (DR-021, AR-10)."""
    omgeving = omgeving_code(db.omgeving)
    nieuw = _derive(
        db,
        database_naam=derive_database_naam(
            basis.product_code,
            db.gegevens.database_rol,
            db.database_suffix,
            omgeving,
            basis.regelset,
        ),
        beheer=derive_database_beheer().value,
        rdbms_licentie=derive_rdbms_licentie(db.rdbms, basis.refdata),
    )
    return replace(nieuw, database_server=_derive_database_server(nieuw, basis))


def _derive_loadbalancer(lb: LoadbalancerState, basis: ProductBasis) -> LoadbalancerState:
    """DR-015 t/m DR-019; de sleutel bevat de omgeving en tier van het aanmaken (AR-9)."""
    _, letter, tier = lb.sleutel.split(":")
    omgeving = Omgeving(letter)
    naam = derive_lb_vip_naam(basis.product_code, omgeving, tier, basis.regelset)
    nieuw = _derive(lb, lb_vip_naam=naam)
    uit_naam = derive_lb_tier_omgeving(nieuw.naam, basis.regelset) or (tier, omgeving)
    nieuw = _derive(
        nieuw,
        tier=uit_naam[0],
        omgeving=uit_naam[1].value,
        type_lb=derive_type_lb(basis.tenant_ap, basis.refdata),
        beheer=derive_lb_beheer().value,
        server_poort=derive_server_poort(basis.refdata),
    )
    pool = derive_server_pool(nieuw.tier.waarde, omgeving_code(nieuw.omgeving), basis.vms)
    return _derive(nieuw, server_pool=_names(pool))


def _derive_members[C: Cluster](cluster: C, basis: ProductBasis) -> C:
    """DR-029."""
    omgeving = omgeving_code(cluster.omgeving)
    leden = derive_cluster_members(cluster.cluster_type, omgeving, basis.vms, basis.refdata)
    return _derive(cluster, cluster_members=_names(leden))


def _derive_ag(
    ag: AvailabilityGroupState, databases: Collection[DatabaseState], basis: ProductBasis
) -> AvailabilityGroupState:
    """DR-026 t/m DR-029.

    De omgeving volgt uit de database waarvoor de AG is aangemaakt, de suffix in de namen uit de
    database die erin staat. Is er geen van beide meer, dan blijft alles staan (FR-030).
    """
    eigen = next((db for db in databases if availability_group_key(db.id) == ag.sleutel), None)
    bron = next((db for db in databases if db.cluster.waarde == ag.sleutel), eigen)
    geldt = eigen is not None and eigen.cluster.afgeleide_waarde == ag.sleutel
    if eigen is not None and geldt:
        ag = _derive(ag, omgeving=derive_ag_omgeving(eigen.gegevens).value)
    if bron is not None:
        code, suffix, regelset = basis.product_code, bron.database_suffix, basis.regelset
        omgeving = omgeving_code(ag.omgeving)
        ag = _derive(
            ag,
            ag_naam=derive_ag_naam(code, suffix, regelset),
            ag_listener_naam=derive_ag_listener_naam(code, suffix, omgeving, regelset),
        )
    ag = _derive(ag, ag_listener_poort=derive_ag_listener_poort(basis.refdata))
    return _derive_members(ag, basis)


def _derive_innodb(cluster: InnodbClusterState, basis: ProductBasis) -> InnodbClusterState:
    """DR-029, DR-030; de sleutel bevat de omgeving van het aanmaken (AR-9)."""
    omgeving = cluster.sleutel.rpartition(":")[2]
    return _derive_members(_derive(cluster, omgeving=omgeving), basis)


def _wanted(state: InfraState, basis: ProductBasis) -> frozenset[str]:
    """FR-030: de afleidingssleutels waarvan de aanmaakvoorwaarde nu geldt.

    Een cluster hoort er alleen te zijn als er ook echt een database in staat (DR-025).
    """
    plan = derive_clusters((db.gegevens for db in state.databases), basis.refdata)
    clusters = [ag.afleidingssleutel for ag in plan.availability_groups]
    clusters += [cluster.afleidingssleutel for cluster in plan.innodb_clusters]
    lbs = derive_loadbalancers(basis.product_code, basis.vms, basis.regelset)
    return frozenset(
        [sleutel for sleutel in clusters if state.databases_in(sleutel)]
        + [lb.afleidingssleutel for lb in lbs]
    )


def obsolete_keys(state: InfraState, basis: ProductBasis) -> frozenset[str]:
    """VR-018: de afgeleide objecten waarvan de aanmaakvoorwaarde niet meer geldt.

    Args:
        state: De afgeleide stand.
        basis: Gegevens van het product.

    Returns:
        De afleidingssleutels.
    """
    aanwezig = {o.sleutel for o in (*state.loadbalancers, *state.clusters)}
    return frozenset(aanwezig - _wanted(state, basis))


def _has_manual_data(obj: AfgeleidObject, databases: Iterable[DatabaseState]) -> bool:
    """FR-030: een Live-veld, een overschrijving of een handmatig gekozen database (DR-030)."""
    overschreven = VeldStatusCode.OVERSCHREVEN
    return (
        any(getattr(obj, veld).status is overschreven for veld in obj.velden)
        or any(getattr(obj, veld) is not None for veld in obj.invoervelden)
        or any(
            db.cluster.waarde == obj.sleutel and db.cluster.status is overschreven
            for db in databases
        )
    )


def _plan[O: AfgeleidObject](
    soort: Callable[[str], O],
    prefix: str,
    bestaand: tuple[O, ...],
    state: InfraState,
    gewenst: Iterable[str],
) -> tuple[O, ...]:
    """FR-030: voeg ontbrekende objecten toe en laat vervallen objecten weg."""
    plan = plan_derived_objects(
        (sleutel for sleutel in gewenst if sleutel.startswith(prefix)),
        {o.sleutel: _has_manual_data(o, state.databases) for o in bestaand},
    )
    blijft = [o for o in bestaand if o.sleutel not in plan.verwijderen]
    return (*blijft, *(soort(sleutel) for sleutel in plan.aanmaken))


def derive_infrastructure(state: InfraState, basis: ProductBasis) -> InfraState:
    """AR-1: herbereken alle databases, clusters en loadbalancers van een product.

    Args:
        state: De huidige stand, met de handmatige keuzes al verwerkt.
        basis: Gegevens van het product.

    Returns:
        De nieuwe stand; overschreven velden blijven staan (FR-026).
    """
    databases = tuple(_derive_database(db, basis) for db in state.databases)
    clusters = derive_clusters((db.gegevens for db in databases), basis.refdata)
    databases = tuple(
        replace(db, cluster=apply_derivation(db.cluster, clusters.cluster_key_for(db.id)))
        for db in databases
    )
    state = replace(state, databases=databases)
    gewenst = _wanted(state, basis)
    ags = _plan(AvailabilityGroupState, "AG:", state.availability_groups, state, gewenst)
    innodb = _plan(InnodbClusterState, "INNODB:", state.innodb_clusters, state, gewenst)
    lbs = _plan(LoadbalancerState, "LB:", state.loadbalancers, state, gewenst)
    return InfraState(
        databases,
        tuple(_derive_loadbalancer(lb, basis) for lb in lbs),
        tuple(_derive_ag(ag, databases, basis) for ag in ags),
        tuple(_derive_innodb(cluster, basis) for cluster in innodb),
    )


def apply_choices[O: Onderdeel](obj: O, keuzes: Keuzes) -> O:
    """AR-3, AR-4: verwerk de handmatige keuzes uit een formulier.

    Args:
        obj: Het object.
        keuzes: Per veld de handmatige waarde, of None voor automatisch.

    Returns:
        Het object met de keuzes; de afleiding volgt met `derive_infrastructure`.
    """
    return with_fields(obj, {v: apply_choice(getattr(obj, v), w) for v, w in keuzes.items()})


def choose_database_server(huidig: Veld[str], keuze: str | None) -> Veld[str]:
    """DR-024, FR-023: verwerk de keuze van een Database_server.

    Args:
        huidig: Het huidige veld.
        keuze: De gekozen Server_naam, of None voor automatisch.

    Returns:
        Het veld; een leeg automatisch veld krijgt bij het afleiden het voorstel.
    """
    if keuze is None:
        return Veld()
    if huidig.waarde == keuze and huidig.status is VeldStatusCode.VOORSTEL_OVERGENOMEN:
        return huidig
    return apply_choice(huidig, keuze)


def _place(db: DatabaseState, sleutel: str | None) -> DatabaseState:
    """Zet een database in een cluster (of in geen); de afgeleide plaats is geen overschrijving."""
    if db.cluster.waarde == sleutel:
        return db
    if sleutel is not None and db.cluster.afgeleide_waarde == sleutel:
        return replace(db, cluster=revert(db.cluster))
    return replace(db, cluster=override(db.cluster, sleutel))


def assign_databases(state: InfraState, sleutel: str, database_ids: Collection[int]) -> InfraState:
    """DR-028, DR-030: bepaal welke databases in een cluster staan.

    Dit is een overschrijving van het veld Cluster van elke toegevoegde of verwijderde database.

    Args:
        state: De stand.
        sleutel: Afleidingssleutel van het cluster.
        database_ids: De databases die erin horen te staan.

    Returns:
        De nieuwe stand.
    """

    def plaats(db: DatabaseState) -> DatabaseState:
        if db.id in database_ids:
            return _place(db, sleutel)
        return _place(db, None) if db.cluster.waarde == sleutel else db

    return replace(state, databases=tuple(plaats(db) for db in state.databases))


def choose_cluster(db: DatabaseState, sleutel: str | None) -> DatabaseState:
    """DR-025: kies een ander cluster voor een database, of bewust geen (None).

    Args:
        db: De database.
        sleutel: Afleidingssleutel van het cluster, of None.

    Returns:
        De database.
    """
    return _place(db, sleutel)


def drop_vm(state: InfraState, server_naam: str, *, verdwijnt: bool) -> InfraState:
    """FR-042: haal een ontkoppelde VM uit de zelf samengestelde lijsten van het product.

    Server_pool en Cluster_members bestaan uit VM's van het product (DR-019, DR-029). Een
    Database_server mag een VM van een ander product zijn (VR-011) en blijft dus staan, tenzij de
    VM zelf verdwijnt.

    Args:
        state: De stand.
        server_naam: De VM.
        verdwijnt: True als de VM wordt verwijderd.

    Returns:
        De nieuwe stand.
    """

    def zonder(obj: Onderdeel) -> Onderdeel:
        if isinstance(obj, DatabaseState):
            weg = verdwijnt and obj.database_server.waarde == server_naam
            return replace(obj, database_server=Veld()) if weg else obj
        veldnaam = "server_pool" if isinstance(obj, LoadbalancerState) else "cluster_members"
        veld: Veld[Lijst] = getattr(obj, veldnaam)
        lijst = tuple(n for n in veld.waarde or () if n != server_naam)
        return with_fields(obj, {veldnaam: replace(veld, waarde=lijst)})

    return state.map(zonder)


def revert_field(state: InfraState, obj: Onderdeel, veld: str) -> InfraState:
    """AR-4: zet één veld terug; de actuele waarde volgt met `derive_infrastructure`.

    Args:
        state: De stand.
        obj: Het object.
        veld: Het overschreven veld.

    Returns:
        De nieuwe stand.
    """
    waarde: Veld[Any] = Veld() if veld == "database_server" else revert(getattr(obj, veld))
    return state.with_object(with_fields(obj, {veld: waarde}))
