"""VM's binnen het productaggregaat: eigenaar laden, wegschrijven en herberekenen (AR-1, AR-2).

De herberekening van een product raakt alleen VM's waarvan dat product eigenaar is (A-06).
"""

from collections.abc import Collection, Iterable
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from isk.domain.codes import AuditActie
from isk.domain.conventions.regelset import Regelset
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding
from isk.domain.vm_state import Eigenaar, VmState, check_vm, derive_from_owner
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
    """Referentiedata en eigenaar-producten voor het werken met VM's in één sessie."""

    session: Session
    refdata: ReferenceData
    product_ids: ProductRefIds
    refs: VmRefs
    _eigenaren: dict[int, Eigenaar] = field(default_factory=dict)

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

    def eigenaar(self, product_id: int) -> Eigenaar:
        """Geef het eigenaar-product met zijn eigen regelset (FR-085), één keer geladen.

        Args:
            product_id: Het product.

        Returns:
            De gegevens voor de VM-afleidingen.
        """
        if product_id not in self._eigenaren:
            product = self.session.get_one(Product, product_id)
            self._eigenaren[product_id] = self.eigenaar_from(
                product, load_regelset(self.session, product_id)
            )
        return self._eigenaren[product_id]

    def eigenaar_from(self, product: Product, regelset: Regelset) -> Eigenaar:
        """Maak de eigenaargegevens uit een productrij.

        Args:
            product: Het product.
            regelset: Zijn regelset.

        Returns:
            De gegevens voor de VM-afleidingen.
        """
        return Eigenaar(
            kavel=self.product_ids.kavels.code(product.kavel_id),
            tenant_ap=self.product_ids.tenants.code(product.tenant_ap_id),
            tenant_ot=self.product_ids.tenants.code(product.tenant_ot_id),
            regelset=regelset,
        )

    def check(self, state: VmState, eigenaar: Eigenaar) -> tuple[Bevinding, ...]:
        """Controleer een VM (zie `check_vm`).

        Args:
            state: De VM.
            eigenaar: Het eigenaar-product.

        Returns:
            De bevindingen.
        """
        return check_vm(
            state, eigenaar, self.refdata, self.refs.labels(), self.refs.os_per_versie()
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
    audit.record_changes(doel, handmatig, oud or VmState(), nieuw, gekozen=gekozen)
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


def owned_vms(session: Session, product_id: int) -> list[Vm]:
    """Geef de VM's waarvan een product eigenaar is (A-06).

    Args:
        session: Open sessie.
        product_id: Het product.

    Returns:
        De VM's, op Server_naam.
    """
    statement = select(Vm).filter_by(eigenaar_product_id=product_id).order_by(Vm.server_naam)
    return list(session.scalars(statement))


def recompute_vms(
    context: VmContext, audit: AuditWriter, product: Product, vms: Iterable[Vm]
) -> None:
    """AR-1, AR-2, FR-103: herbereken Tenant en AD_domain van VM's met dit product als eigenaar.

    Alleen de afleidingen die van het product afhangen; gewijzigde referentiedata werkt niet
    vanzelf door in de andere velden (A-13). Producten die een gewijzigde VM delen, krijgen
    een nieuwe `versie_teller`.

    Args:
        context: Context, geladen ná de wijziging van het product.
        audit: De auditschrijver van de handeling die de oorzaak is (FR-136).
        product: Het eigenaar-product.
        vms: De VM's.
    """
    rijen = list(vms)
    if not rijen:
        return
    eigenaar = context.eigenaar(product.id)
    standen = load_vm_states(context.session, rijen, context.refs)
    gewijzigd = []
    for vm in rijen:
        oud = standen[vm.id]
        nieuw = derive_from_owner(oud, eigenaar)
        if nieuw != oud:
            store_vm(context, audit, vm, doel_product=product, oud=oud, nieuw=nieuw)
            gewijzigd.append(vm.id)
    gedeeld = linked_products(context.session, VM, gewijzigd)
    geraakt = {p.id: p for producten in gedeeld.values() for p in producten}
    touch_products(context.session, geraakt.values(), audit.actor.gebruiker_id)


def vm_findings(context: VmContext, vms: Iterable[Vm]) -> dict[int, tuple[Bevinding, ...]]:
    """Geef de bevindingen per VM, beoordeeld tegen het eigenaar-product (VR-007).

    Args:
        context: Referentiedata en eigenaren.
        vms: De VM's.

    Returns:
        De bevindingen per VM-ID.
    """
    rijen = list(vms)
    standen = load_vm_states(context.session, rijen, context.refs)
    return {
        vm.id: context.check(standen[vm.id], context.eigenaar(vm.eigenaar_product_id))
        for vm in rijen
    }
