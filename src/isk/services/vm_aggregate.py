"""VM's binnen het productaggregaat: producten laden, wegschrijven en herberekenen (AR-1, AR-2).

Tenant en AD_domain volgen uit alle producten op de VM; geen product is eigenaar (A-06).
"""

from collections.abc import Collection, Iterable
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from isk.domain.codes import AuditActie
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding
from isk.domain.vm_state import VmProduct, VmProducten, VmState, check_vm, derive_from_products
from isk.persistence.models import Product, Vm
from isk.persistence.repositories.refdata import (
    ProductRefIds,
    load_product_ref_ids,
    load_reference_data,
)
from isk.persistence.repositories.regelset import load_regelset
from isk.persistence.repositories.sharing import VM, linked_products
from isk.persistence.repositories.veldstatus import store_field
from isk.persistence.repositories.vm import (
    ENTITEIT,
    VELDEN_MET_STATUS,
    VmRefs,
    apply_vm_state,
    load_vm_refs,
    load_vm_states,
)
from isk.services.aggregate import touch_products
from isk.services.audit import AuditDoel, AuditWriter

AUDIT_VELDEN = (*VELDEN_MET_STATUS, "beheer", "os_versie", "vlan", "platform", "alias")
SYSTEEMVELDEN = frozenset({"platform", "alias"})
"""DR-007: gevuld door de applicatie, dus in de audit trail automatisch."""


@dataclass
class VmContext:
    """Referentiedata en producten voor het werken met VM's in één sessie."""

    session: Session
    refdata: ReferenceData
    product_ids: ProductRefIds
    refs: VmRefs
    _producten: dict[int, VmProduct] = field(default_factory=dict)

    @classmethod
    def load(cls, session: Session) -> "VmContext":
        """Laad de actuele referentiedata.

        Args:
            session: Open sessie.

        Returns:
            De context.
        """
        return cls(
            session,
            load_reference_data(session),
            load_product_ref_ids(session),
            load_vm_refs(session),
        )

    def _product(self, product: Product) -> VmProduct:
        """Een product met zijn eigen regelset (FR-085), één keer geladen."""
        if product.id not in self._producten:
            self._producten[product.id] = VmProduct(
                product_code=product.product_code,
                kavel=self.product_ids.kavels.code(product.kavel_id),
                tenant_ap=self.product_ids.tenants.code(product.tenant_ap_id),
                tenant_ot=self.product_ids.tenants.code(product.tenant_ot_id),
                regelset=load_regelset(self.session, product.id),
            )
        return self._producten[product.id]

    def for_new_vm(self, product: Product) -> VmProducten:
        """Geef de producten van een VM die nog wordt toegevoegd: alleen dit product.

        Args:
            product: Het product.

        Returns:
            De gegevens voor de VM-afleidingen.
        """
        return VmProducten((self._product(product),))

    def producten(self, vm_ids: Collection[int]) -> dict[int, VmProducten]:
        """Geef per VM de producten die erop draaien.

        Args:
            vm_ids: De VM's.

        Returns:
            De gegevens voor de VM-afleidingen per VM-ID.
        """
        gekoppeld = linked_products(self.session, VM, vm_ids)
        return {
            vm_id: VmProducten(tuple(self._product(p) for p in producten))
            for vm_id, producten in gekoppeld.items()
        }

    def check(self, state: VmState, producten: VmProducten) -> tuple[Bevinding, ...]:
        """Controleer een VM (zie `check_vm`).

        Args:
            state: De VM.
            producten: De producten op de VM.

        Returns:
            De bevindingen.
        """
        return check_vm(
            state, producten, self.refdata, self.refs.labels(), self.refs.os_per_versie()
        )


def vm_doel(vm: Vm, product: Product) -> AuditDoel:
    """Maak het auditdoel van een VM.

    Args:
        vm: De VM.
        product: Het product van waaruit de wijziging gebeurt.

    Returns:
        Het doel.
    """
    return AuditDoel(ENTITEIT, vm.id, vm.server_naam, product.id, product.product_code)


def store_vm(  # noqa: PLR0913 - rij, product en beide standen horen bij elkaar.
    context: VmContext,
    audit: AuditWriter,
    vm: Vm,
    *,
    doel_product: Product,
    oud: VmState | None,
    nieuw: VmState,
    gekozen: Collection[str] = (),
) -> None:
    """Schrijf een VM weg met veldstatus en auditregels (AR-1 stap 4 en 5).

    Args:
        context: Referentiedata.
        audit: De auditschrijver van deze gebruikershandeling.
        vm: De (nieuwe of bestaande) rij.
        doel_product: Het product in de auditregels.
        oud: De stand vóór de wijziging, of None bij een nieuwe VM.
        nieuw: De nieuwe, gecontroleerde stand.
        gekozen: Velden die de gebruiker zelf zette of terugzette.
    """
    session = context.session
    apply_vm_state(vm, nieuw, context.refs)
    vm.gewijzigd_door = audit.actor.gebruiker_id
    session.add(vm)
    session.flush()
    for veld in VELDEN_MET_STATUS:
        store_field(
            session,
            ENTITEIT,
            vm.id,
            veld,
            getattr(nieuw, veld),
            gebruiker_id=audit.actor.gebruiker_id,
        )
    doel = vm_doel(vm, doel_product)
    if oud is None:
        audit.record(AuditActie.AANMAKEN, doel, nieuwe_waarde=nieuw.naam)
    handmatig = [v for v in AUDIT_VELDEN if v not in SYSTEEMVELDEN]
    audit.record_changes(
        doel, handmatig, oud or VmState(), nieuw, gekozen={*gekozen, "server_naam"}
    )
    _audit_system_fields(audit, doel, oud or VmState(), nieuw)


def _audit_system_fields(audit: AuditWriter, doel: AuditDoel, oud: VmState, nieuw: VmState) -> None:
    for veld in sorted(SYSTEEMVELDEN):
        voor, na = getattr(oud, veld), getattr(nieuw, veld)
        if voor != na:
            audit.record(
                AuditActie.WIJZIGEN,
                doel,
                veld=veld,
                oude_waarde=voor,
                nieuwe_waarde=na,
                automatisch=True,
            )


def recompute_vms(
    context: VmContext, audit: AuditWriter, product: Product, vms: Iterable[Vm]
) -> None:
    """AR-1, AR-2, FR-103: herbereken Tenant en AD_domain van VM's waarvan een product is gewijzigd.

    Ook na koppelen of ontkoppelen. Alleen de afleidingen die van producten afhangen; gewijzigde
    referentiedata werkt niet vanzelf door in de andere velden (A-13). Producten die een
    gewijzigde VM delen, krijgen een nieuwe `versie_teller`.

    Args:
        context: Context, geladen ná de wijziging van het product.
        audit: De auditschrijver van de handeling die de oorzaak is (FR-136).
        product: Het product in de auditregels.
        vms: De VM's.
    """
    rijen = list(vms)
    if not rijen:
        return
    producten_per_vm = context.producten([vm.id for vm in rijen])
    standen = load_vm_states(context.session, rijen, context.refs)
    gewijzigd = []
    for vm in rijen:
        oud = standen[vm.id]
        nieuw = derive_from_products(oud, producten_per_vm[vm.id])
        if nieuw != oud:
            store_vm(context, audit, vm, doel_product=product, oud=oud, nieuw=nieuw)
            gewijzigd.append(vm.id)
    gedeeld = linked_products(context.session, VM, gewijzigd)
    geraakt = {p.id: p for producten in gedeeld.values() for p in producten}
    touch_products(context.session, geraakt.values(), audit.actor.gebruiker_id)


def vm_findings(context: VmContext, vms: Iterable[Vm]) -> dict[int, tuple[Bevinding, ...]]:
    """Geef de bevindingen per VM, beoordeeld tegen de producten op die VM.

    Args:
        context: Referentiedata en producten.
        vms: De VM's.

    Returns:
        De bevindingen per VM-ID.
    """
    rijen = list(vms)
    standen = load_vm_states(context.session, rijen, context.refs)
    producten = context.producten(list(standen))
    return {vm_id: context.check(stand, producten[vm_id]) for vm_id, stand in standen.items()}
