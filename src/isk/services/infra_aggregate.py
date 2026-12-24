"""Databases, clusters en loadbalancers binnen het productaggregaat (AR-1, AR-2, FR-030).

`recompute_infrastructure` draait in dezelfde transactie als elke wijziging van het product, van
zijn VM's of van een database. Zij maakt afgeleide objecten aan en verwijdert ze.
"""

from collections.abc import Collection, Iterable
from dataclasses import dataclass, replace
from typing import Any

from sqlalchemy.orm import Session

from isk.domain.codes import AuditActie, Niveau
from isk.domain.infra_state import (
    DatabaseState,
    InfraState,
    Onderdeel,
    ProductBasis,
    derive_infrastructure,
    drop_vm,
)
from isk.domain.model import Vm as VmGegevens
from isk.domain.overrides import Veld
from isk.domain.validation.findings import Bevinding
from isk.domain.validation.infra_findings import (
    InfraCheck,
    check_one_database_per_ag,
    object_label,
)
from isk.persistence.models import Product, Vm
from isk.persistence.repositories.infrastructure import (
    InfraRows,
    InfraWriter,
    find_vms,
    load_infra_refs,
    load_infrastructure,
    products_with_server,
)
from isk.persistence.repositories.sharing import linked_vms
from isk.persistence.repositories.vm import VmRefs, load_vm_states
from isk.services.aggregate import touch_products
from isk.services.audit import AuditDoel, AuditWriter
from isk.services.errors import ValidationFailedError
from isk.services.vm_aggregate import VmContext

type Gekozen = Collection[tuple[str, str, str]]
"""Velden die de gebruiker zelf zette: soort, sleutel en veld."""


@dataclass
class InfraContext:
    """Referentiedata voor het werken met databases, clusters en loadbalancers."""

    vm: VmContext
    refs: VmRefs

    @property
    def session(self) -> Session:
        """De open sessie."""
        return self.vm.session

    @classmethod
    def load(cls, vm: VmContext) -> "InfraContext":
        """Laad de referentiewaarden bij een bestaande context.

        Args:
            vm: De context met referentiedata en producten.

        Returns:
            De context.
        """
        return cls(vm, load_infra_refs(vm.session))


@dataclass(frozen=True)
class ProductInfra:
    """De objecten van één product, met alles wat de regels ervoor nodig hebben."""

    product: Product
    rijen: InfraRows
    state: InfraState
    basis: ProductBasis

    def row_id(self, obj: Onderdeel) -> int:
        """Geef de databasesleutel van een opgeslagen object.

        Args:
            obj: Het object.

        Returns:
            De sleutel.
        """
        rij_id: int = self.rijen.get(obj.soort, obj.sleutel).id
        return rij_id


def _vm_facts(context: InfraContext, vms: Iterable[Vm]) -> dict[int, VmGegevens]:
    standen = load_vm_states(context.session, vms, context.vm.refs)
    return {
        vm_id: VmGegevens(vm_id, s.naam, s.omgeving_code, s.tier.waarde, s.os.waarde, s.alias)
        for vm_id, s in standen.items()
    }


def product_basis(
    context: InfraContext, product: Product, vms: Iterable[Vm], andere: Iterable[Vm] = ()
) -> ProductBasis:
    """Verzamel wat de afleidingen van een product nodig hebben.

    Args:
        context: Referentiedata.
        product: Het product.
        vms: De gekoppelde VM's.
        andere: VM's van andere producten waar een database naar verwijst.

    Returns:
        De gegevens.
    """
    (gegevens,) = context.vm.for_new_vm(product).producten
    return ProductBasis(
        product_code=gegevens.product_code,
        tenant_ap=gegevens.tenant_ap,
        regelset=gegevens.regelset,
        refdata=context.vm.refdata,
        vms=tuple(_vm_facts(context, vms).values()),
        andere_vms=tuple(_vm_facts(context, andere).values()),
    )


def load_product_infra(
    context: InfraContext, producten: Collection[Product]
) -> dict[int, ProductInfra]:
    """Laad de objecten van producten.

    Args:
        context: Referentiedata.
        producten: De producten.

    Returns:
        De objecten per product-ID.
    """
    ids = [p.id for p in producten]
    vms = linked_vms(context.session, ids)
    geladen = load_infrastructure(context.session, ids, context.refs)
    servers = {
        db.database_server.waarde
        for _, state in geladen.values()
        for db in state.databases
        if db.database_server.waarde
    }
    genoemd = find_vms(context.session, servers)
    resultaat = {}
    for product in producten:
        rijen, state = geladen[product.id]
        eigen = vms.get(product.id, [])
        namen = {db.database_server.waarde for db in state.databases}
        namen -= {vm.server_naam for vm in eigen}
        andere = [vm for naam, vm in genoemd.items() if naam in namen]
        basis = product_basis(context, product, eigen, andere)
        resultaat[product.id] = ProductInfra(product, rijen, state, basis)
    return resultaat


def with_named_servers(
    context: InfraContext, basis: ProductBasis, state: InfraState
) -> ProductBasis:
    """Vul de VM's van andere producten aan waar een database nu naar verwijst (VR-011).

    Args:
        context: Referentiedata.
        basis: Gegevens van het product.
        state: De stand met de nieuwe keuzes.

    Returns:
        De aangevulde gegevens.
    """
    namen = {db.database_server.waarde for db in state.databases if db.database_server.waarde}
    onbekend = [naam for naam in namen if basis.find_vm(naam) is None]
    andere = _vm_facts(context, find_vms(context.session, onbekend).values())
    return replace(basis, andere_vms=(*basis.andere_vms, *andere.values()))


def infra_check(context: InfraContext, state: InfraState, basis: ProductBasis) -> InfraCheck:
    """Maak de controle van een stand.

    Args:
        context: Referentiedata.
        state: De afgeleide stand.
        basis: Gegevens van het product.

    Returns:
        De controle; `findings()` geeft de bevindingen per object.
    """
    return InfraCheck(state, basis, context.refs.labels())


def infra_findings(context: InfraContext, infra: ProductInfra) -> tuple[Bevinding, ...]:
    """Geef alle bevindingen van de opgeslagen objecten van een product.

    Args:
        context: Referentiedata.
        infra: De objecten.

    Returns:
        De bevindingen.
    """
    per_object = infra_check(context, infra.state, infra.basis).findings()
    return tuple(b for lijst in per_object.values() for b in lijst)


def refuse_unstorable(context: InfraContext, state: InfraState, basis: ProductBasis) -> None:
    """AR-10: weiger dubbele namen en een AG met meer dan één database.

    Args:
        context: Referentiedata.
        state: De afgeleide stand.
        basis: Gegevens van het product.

    Raises:
        ValidationFailedError: bij minstens één Fout.
    """
    per_object = infra_check(context, state, basis).findings()
    fouten = [b for lijst in per_object.values() for b in lijst if b.niveau is Niveau.FOUT]
    fouten += check_one_database_per_ag(state)
    if fouten:
        uniek = {b.melding: b for b in fouten}  # twee gelijke namen geven twee keer dezelfde fout
        raise ValidationFailedError(tuple(uniek.values()))


@dataclass
class _Saver:
    """Vergelijkt de oude en nieuwe stand en schrijft de verschillen met auditregels."""

    context: InfraContext
    audit: AuditWriter
    infra: ProductInfra
    nieuw: InfraState
    gekozen: Gekozen

    def _doel(self, obj: Onderdeel, basis: ProductBasis) -> AuditDoel:
        product = self.infra.product
        rij_id = self.infra.row_id(obj)
        label = object_label(obj, basis)
        return AuditDoel(obj.soort, rij_id, label, product.id, product.product_code)

    def _audit_view(self, obj: Onderdeel, state: InfraState) -> Any:
        """AR-9: de afleidingssleutel is intern; de audit trail toont de naam van het cluster."""
        if not isinstance(obj, DatabaseState):
            return obj
        cluster = next((c for c in state.clusters if c.sleutel == obj.cluster.waarde), None)
        naam = object_label(cluster, self.infra.basis) if cluster else None
        return replace(obj, cluster=replace(obj.cluster, waarde=naam))

    def _record(self, obj: Onderdeel, oud: Onderdeel | None) -> None:
        doel = self._doel(obj, self.infra.basis)
        if oud is None:
            automatisch = not isinstance(obj, DatabaseState)
            self.audit.record(
                AuditActie.AANMAKEN,
                doel,
                nieuwe_waarde=doel.entiteit_label,
                automatisch=automatisch,
            )
        voor = self._audit_view(oud, self.infra.state) if oud else _Leeg()
        gekozen = {v for s, k, v in self.gekozen if (s, k) == (obj.soort, obj.sleutel)}
        velden = (*obj.invoervelden, *obj.velden)
        na = self._audit_view(obj, self.nieuw)
        self.audit.record_changes(doel, velden, voor, na, gekozen=gekozen)

    def _delete(self, writer: InfraWriter, soort: str) -> None:
        for oud in self.infra.state.onderdelen:
            if oud.soort != soort or self.nieuw.find(soort, oud.sleutel):
                continue
            doel = self._doel(oud, self.infra.basis)
            automatisch = (soort, oud.sleutel, "") not in self.gekozen
            self.audit.record(
                AuditActie.VERWIJDEREN,
                doel,
                oude_waarde=doel.entiteit_label,
                automatisch=automatisch,
            )
            writer.delete(oud)

    def run(self) -> None:
        """Schrijf in een volgorde waarin elke verwijzing al of nog bestaat."""
        gebruiker_id = self.audit.actor.gebruiker_id
        session = self.context.session
        writer = InfraWriter(session, self.infra.rijen, self.context.refs, gebruiker_id)
        vms = find_vms(session, _server_names(self.nieuw))
        nieuw = self.nieuw
        volgorde: tuple[Onderdeel, ...] = (
            *nieuw.innodb_clusters,
            *nieuw.databases,
            *nieuw.loadbalancers,
            *nieuw.availability_groups,
        )
        for obj in volgorde:
            oud = self.infra.state.find(obj.soort, obj.sleutel)
            if obj != oud:
                writer.write(obj, vms)
            if self._audit_view(obj, nieuw) != (oud and self._audit_view(oud, self.infra.state)):
                self._record(obj, oud)
        writer.link_ag_databases(nieuw)
        for soort in ("loadbalancer", "availability_group", "database", "innodb_cluster"):
            self._delete(writer, soort)


class _Leeg:
    """Stand vóór het aanmaken: elk veld is leeg en automatisch."""

    def __getattr__(self, naam: str) -> Veld[str] | None:
        return Veld()


def _server_names(state: InfraState) -> set[str]:
    namen = {db.database_server.waarde for db in state.databases if db.database_server.waarde}
    for lb in state.loadbalancers:
        namen.update(lb.server_pool.waarde or ())
    for cluster in state.clusters:
        namen.update(cluster.cluster_members.waarde or ())
    return {naam for naam in namen if naam}


def save_infrastructure(
    context: InfraContext,
    audit: AuditWriter,
    infra: ProductInfra,
    nieuw: InfraState,
    gekozen: Gekozen = (),
) -> None:
    """Schrijf een nieuwe, afgeleide en gecontroleerde stand weg (AR-1 stap 3 t/m 5).

    Args:
        context: Referentiedata.
        audit: De auditschrijver van deze gebruikershandeling.
        infra: De opgeslagen objecten.
        nieuw: De nieuwe stand.
        gekozen: Velden die de gebruiker zelf zette of terugzette; een leeg veld staat voor het
            verwijderen van het hele object.
    """
    _Saver(context, audit, infra, nieuw, gekozen).run()


def recompute_infrastructure(
    context: InfraContext, audit: AuditWriter, producten: Collection[Product]
) -> None:
    """AR-1, AR-2, FR-030: herbereken de objecten van producten na een wijziging elders.

    Args:
        context: Context, geladen ná de wijziging.
        audit: De auditschrijver van de handeling die de oorzaak is (FR-136).
        producten: De producten waarvan het product zelf of een VM is gewijzigd.

    Raises:
        ValidationFailedError: als een naam dubbel zou worden (VR-010).
    """
    for infra in load_product_infra(context, producten).values():
        nieuw = derive_infrastructure(infra.state, infra.basis)
        refuse_unstorable(context, nieuw, infra.basis)
        save_infrastructure(context, audit, infra, nieuw)


def release_vm(
    context: VmContext, audit: AuditWriter, product: Product | None, vm: Vm, *, verdwijnt: bool
) -> None:
    """FR-042: werk de objecten bij als een product een VM loslaat.

    Verdwijnt de VM, dan vervalt ook een verwijzing vanuit een database van een ander product.

    Args:
        context: Context; de koppeling tussen product en VM is al weg.
        audit: De auditschrijver van de handeling.
        product: Het product dat de VM loslaat, of None als dat zelf wordt verwijderd.
        vm: De VM.
        verdwijnt: True als de VM daarna wordt verwijderd.
    """
    producten = {product.id: product} if product else {}
    if verdwijnt:
        for product_id in products_with_server(context.session, vm.id):
            producten[product_id] = context.session.get_one(Product, product_id)
    if not producten:
        return
    infra_context = InfraContext.load(context)
    for infra in load_product_infra(infra_context, list(producten.values())).values():
        zonder = drop_vm(infra.state, vm.server_naam, verdwijnt=verdwijnt)
        nieuw = derive_infrastructure(zonder, infra.basis)
        save_infrastructure(infra_context, audit, infra, nieuw)
    andere = [p for p in producten.values() if p is not product]
    touch_products(context.session, andere, audit.actor.gebruiker_id)


def insert_databases(
    context: InfraContext,
    infra: ProductInfra,
    databases: Iterable[DatabaseState],
    gebruiker_id: int,
) -> tuple[DatabaseState, ...]:
    """Voeg gecontroleerde databases toe, zodat hun id's bekend zijn voor de AG's (AR-9).

    Args:
        context: Referentiedata.
        infra: De opgeslagen objecten; de nieuwe rijen komen erbij.
        databases: De afgeleide databases met een voorlopig id.
        gebruiker_id: Wie ze toevoegt.

    Returns:
        De databases met hun id; `save_infrastructure` legt clusters en auditregels vast.
    """
    lijst = tuple(databases)
    vms = find_vms(context.session, _server_names(InfraState(lijst)))
    writer = InfraWriter(context.session, infra.rijen, context.refs, gebruiker_id)
    return tuple(replace(db, id=writer.write(db, vms).id, cluster=Veld()) for db in lijst)
