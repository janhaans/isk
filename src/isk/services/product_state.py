"""Productstand: laden, afleiden, controleren en wegschrijven (FR-001 t/m FR-009, AR-1).

Een `ProductState` bevat de productvelden als codes (kavelcode, tenant-ID, clustercode) met
de veldstatus van de afleidbare velden Tenant_AP (DR-002) en Tenant_OT (DR-003).
"""

from collections.abc import Collection
from dataclasses import dataclass, replace

from sqlalchemy import select
from sqlalchemy.orm import Session

from isk.domain.codes import AuditActie, Omgeving, VeldStatusCode
from isk.domain.derivation.tenant import GEEN, derive_tenant_ap, derive_tenant_ot, resolve_tenant
from isk.domain.overrides import Veld, check_override_drift
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, fout, waarschuwing
from isk.domain.validation.rules import (
    check_kavel,
    check_product_code,
    check_required,
    check_tenant_ap,
    refuse_missing,
)
from isk.persistence.models import Product
from isk.persistence.repositories.product import NewProduct
from isk.persistence.repositories.refdata import ProductRefIds
from isk.persistence.repositories.veldstatus import load_field, store_field
from isk.services.audit import AuditDoel, AuditWriter

ENTITEIT = "product"
MAX_PRODUCTNAAM = 200
CLUSTER_OMGEVINGEN = {
    "kubernetes_cluster_ota": frozenset({Omgeving.O, Omgeving.T, Omgeving.A}),
    "kubernetes_cluster_p": frozenset({Omgeving.P}),
}
"""FR-007: de omgevingen die een gekozen cluster moet bedienen."""


@dataclass(frozen=True)
class ProductState:
    """De productvelden (§6.3.1) als codes, met veldstatus voor de afleidbare velden."""

    productnaam: str
    product_code: str
    kavel: str | None
    tenant_ap: Veld[str]
    tenant_ot: Veld[str]
    kubernetes_cluster_ota: str | None
    kubernetes_cluster_p: str | None

    @classmethod
    def from_input(  # noqa: PLR0913 - de zeven invoervelden van het productformulier.
        cls,
        *,
        productnaam: str,
        product_code: str,
        kavel: str | None,
        tenant_ap: str | None,
        tenant_ot: str | None,
        kubernetes_cluster_ota: str | None,
        kubernetes_cluster_p: str | None,
    ) -> "ProductState":
        """Maak een stand uit formulierinvoer; de tenants zijn de handmatige keuzes.

        Args:
            productnaam: Productnaam (getrimd).
            product_code: Product_code (genormaliseerd).
            kavel: Kavelcode.
            tenant_ap: Gekozen tenant-ID, `GEEN`, of None voor automatisch (DR-002).
            tenant_ot: Gekozen tenant-ID, `GEEN`, of None voor automatisch (DR-003).
            kubernetes_cluster_ota: Clustercode voor O, T en A.
            kubernetes_cluster_p: Clustercode voor P.

        Returns:
            De stand.
        """
        return cls(
            productnaam,
            product_code,
            kavel,
            Veld(waarde=tenant_ap),
            Veld(waarde=tenant_ot),
            kubernetes_cluster_ota,
            kubernetes_cluster_p,
        )


def load_state(session: Session, product: Product, ids: ProductRefIds) -> ProductState:
    """Laad de stand van een opgeslagen product.

    Args:
        session: Open sessie.
        product: Het product.
        ids: Koppeling code ↔ sleutel van de referentiewaarden.

    Returns:
        De stand.
    """
    tenant_ap = ids.tenants.code(product.tenant_ap_id)
    tenant_ot = ids.tenants.code(product.tenant_ot_id)
    return ProductState(
        productnaam=product.productnaam,
        product_code=product.product_code,
        kavel=ids.kavels.code(product.kavel_id),
        tenant_ap=load_field(session, ENTITEIT, product.id, "tenant_ap", tenant_ap),
        tenant_ot=load_field(session, ENTITEIT, product.id, "tenant_ot", tenant_ot),
        kubernetes_cluster_ota=ids.kubernetes_clusters.code(product.kubernetes_cluster_ota_id),
        kubernetes_cluster_p=ids.kubernetes_clusters.code(product.kubernetes_cluster_p_id),
    )


def apply_input(
    oud: ProductState | None, invoer: ProductState, refdata: ReferenceData
) -> ProductState:
    """Verwerk invoer en leid Tenant_AP (DR-002, FR-009) en Tenant_OT (DR-003) af.

    Args:
        oud: De huidige stand, of None bij een nieuw product.
        invoer: De invoer (`ProductState.from_input`).
        refdata: Actuele referentiedata.

    Returns:
        De nieuwe stand.
    """
    tenant_ap = resolve_tenant(
        oud.tenant_ap if oud else Veld(),
        invoer.tenant_ap.waarde,
        derive_tenant_ap(invoer.kavel, refdata),
    )
    tenant_ot = resolve_tenant(
        oud.tenant_ot if oud else Veld(),
        invoer.tenant_ot.waarde,
        derive_tenant_ot(tenant_ap.waarde, refdata),
    )
    return replace(invoer, tenant_ap=tenant_ap, tenant_ot=tenant_ot)


def explicitly_none(veld: Veld[str]) -> bool:
    """FR-005: heeft de gebruiker bewust "geen" gekozen?

    Args:
        veld: Tenant_AP of Tenant_OT.

    Returns:
        True bij een handmatig leeg veld.
    """
    return veld.waarde is None and veld.status is VeldStatusCode.OVERSCHREVEN


def missing_input(state: ProductState) -> tuple[Bevinding, ...]:
    """FR-063: de verplichte productvelden die nog leeg zijn, als Fout.

    Args:
        state: De stand na afleiding.

    Returns:
        Een Fout per leeg verplicht veld.
    """
    return refuse_missing(ENTITEIT, _required_values(state))


def _required_values(state: ProductState) -> dict[str, str | None]:
    return {
        "productnaam": state.productnaam,
        "product_code": state.product_code,
        "kavel": state.kavel,
        # Bewust "geen" is ingevuld en dus niet onvolledig (FR-063, besluit 1.10).
        "tenant_ap": GEEN if explicitly_none(state.tenant_ap) else state.tenant_ap.waarde,
    }


def _existing_codes(session: Session, product_id: int | None) -> list[str]:
    statement = select(Product.product_code)
    if product_id is not None:
        statement = statement.where(Product.id != product_id)
    return list(session.scalars(statement))


def _check_productnaam(productnaam: str) -> Bevinding | None:
    if not productnaam:
        return fout("FR-001", "Productnaam is verplicht.", "productnaam")
    if len(productnaam) > MAX_PRODUCTNAAM:
        return fout("FR-001", f"Productnaam is langer dan {MAX_PRODUCTNAAM} tekens.", "productnaam")
    return None


def _check_clusters(state: ProductState, refdata: ReferenceData) -> list[Bevinding]:
    """FR-007: het cluster bestaat (anders Fout) en bedient de omgevingen (anders waarschuwing)."""
    bevindingen = []
    for veld, omgevingen in CLUSTER_OMGEVINGEN.items():
        code = getattr(state, veld)
        cluster = refdata.kubernetes_clusters.get(code) if code else None
        if code and cluster is None:
            bevindingen.append(fout("FR-007", f"Kubernetes-cluster {code} bestaat niet.", veld))
        elif cluster is not None and not omgevingen <= cluster.omgevingen:
            letters = ", ".join(sorted(o.value for o in omgevingen))
            melding = f"Kubernetes-cluster {cluster.naam} bedient niet de omgevingen {letters}."
            bevindingen.append(waarschuwing("FR-007", melding, veld))
    return bevindingen


def _check_tenant_ot(
    nieuw: ProductState, oud: ProductState | None, refdata: ReferenceData
) -> Bevinding | None:
    """DR-003, AR-10: Tenant_OT is te kiezen uit alle actieve tenants."""
    code = nieuw.tenant_ot.waarde
    if code is None or (oud is not None and code == oud.tenant_ot.waarde):
        return None
    tenant = refdata.tenants.get(code)
    if tenant is not None and tenant.actief:
        return None
    return fout("AR-10", f"Tenant_OT {code} bestaat niet of is gedeactiveerd.", "tenant_ot")


def input_findings(
    session: Session,
    refdata: ReferenceData,
    nieuw: ProductState,
    oud: ProductState | None,
    product_id: int | None,
) -> list[Bevinding]:
    """Controleer de invoer van het productformulier; Fouten blokkeren opslaan (AR-10).

    Args:
        session: Open sessie (voor de uniciteit van Product_code).
        refdata: Actuele referentiedata.
        nieuw: De nieuwe stand.
        oud: De huidige stand, of None bij een nieuw product.
        product_id: Het product zelf (uitgesloten bij de uniciteitscontrole).

    Returns:
        De bevindingen van de invoer.
    """
    losse = (
        _check_productnaam(nieuw.productnaam),
        check_kavel(nieuw.kavel, refdata),
        check_tenant_ap(nieuw.tenant_ap.waarde, nieuw.kavel, refdata),
        _check_tenant_ot(nieuw, oud, refdata),
    )
    return [
        *check_product_code(nieuw.product_code, _existing_codes(session, product_id)),
        *(b for b in losse if b is not None),
        # De andere verplichte velden hebben hierboven al hun eigen controle.
        *(b for b in missing_input(nieuw) if b.veld == "tenant_ap"),
        *_check_clusters(nieuw, refdata),
    ]


def state_findings(refdata: ReferenceData, state: ProductState) -> list[Bevinding]:
    """De bevindingen van een opgeslagen product (VR-001 t/m VR-003, VR-015, VR-016, FR-007).

    Args:
        refdata: Actuele referentiedata.
        state: De stand.

    Returns:
        De bevindingen.
    """

    def tenant(code: object) -> str:
        gevonden = refdata.tenants.get(str(code))
        return gevonden.label if gevonden else str(code)

    drift = (
        (naam, check_override_drift(veld, tenant))
        for naam, veld in (("Tenant_AP", state.tenant_ap), ("Tenant_OT", state.tenant_ot))
    )
    losse = (
        check_kavel(state.kavel, refdata),
        check_tenant_ap(state.tenant_ap.waarde, state.kavel, refdata),
        *(replace(b, veld=naam.lower(), onderdeel=naam) for naam, b in drift if b is not None),
    )
    return [
        *check_product_code(state.product_code, ()),
        *(b for b in losse if b is not None),
        *_check_clusters(state, refdata),
        *check_required(ENTITEIT, _required_values(state)),
    ]


AUDIT_VELDEN = (
    "productnaam",
    "product_code",
    "kavel",
    "tenant_ap",
    "tenant_ot",
    "kubernetes_cluster_ota",
    "kubernetes_cluster_p",
)
"""Velden die in de audit trail met hun code worden vastgelegd (FR-134)."""


@dataclass
class ProductWriter:
    """Schrijft een productstand weg met veldstatus en auditregels (AR-1 stap 4 en 5)."""

    session: Session
    audit: AuditWriter
    ids: ProductRefIds
    gekozen: Collection[str] = ()
    """Tenantvelden die de gebruiker zelf koos of terugzette; die zijn niet automatisch."""

    @staticmethod
    def new_product(state: ProductState, ids: ProductRefIds) -> NewProduct:
        """Zet een afgeleide stand om naar de gegevens voor een nieuw product.

        Args:
            state: De afgeleide stand (invoer is al gecontroleerd).
            ids: Koppeling code ↔ sleutel.

        Returns:
            De gegevens voor `create_product` van de repository.
        """
        kavel_id = ids.kavels.id(state.kavel)
        if kavel_id is None:  # pragma: no cover - VR-002 heeft dit al geweigerd.
            raise ValueError("Kavel ontbreekt na controle.")
        return NewProduct(
            productnaam=state.productnaam,
            product_code=state.product_code,
            kavel_id=kavel_id,
            tenant_ap_id=ids.tenants.id(state.tenant_ap.waarde),
            tenant_ot_id=ids.tenants.id(state.tenant_ot.waarde),
            kubernetes_cluster_ota_id=ids.kubernetes_clusters.id(state.kubernetes_cluster_ota),
            kubernetes_cluster_p_id=ids.kubernetes_clusters.id(state.kubernetes_cluster_p),
        )

    def _doel(self, product: Product) -> AuditDoel:
        label = f"{product.product_code} — {product.productnaam}"
        return AuditDoel(ENTITEIT, product.id, label, product.id, product.product_code)

    def _columns(self, product: Product, state: ProductState) -> None:
        product.productnaam = state.productnaam
        product.product_code = state.product_code
        product.kavel_id = self.ids.kavels.id(state.kavel) or product.kavel_id
        product.tenant_ap_id = self.ids.tenants.id(state.tenant_ap.waarde)
        product.tenant_ot_id = self.ids.tenants.id(state.tenant_ot.waarde)
        product.kubernetes_cluster_ota_id = self.ids.kubernetes_clusters.id(
            state.kubernetes_cluster_ota
        )
        product.kubernetes_cluster_p_id = self.ids.kubernetes_clusters.id(
            state.kubernetes_cluster_p
        )
        product.gewijzigd_door = self.audit.actor.gebruiker_id

    def _fields(self, product: Product, state: ProductState) -> None:
        for veld in ("tenant_ap", "tenant_ot"):
            store_field(
                self.session,
                ENTITEIT,
                product.id,
                veld,
                getattr(state, veld),
                gebruiker_id=self.audit.actor.gebruiker_id,
            )

    def create(self, product: Product, state: ProductState) -> None:
        """Leg de veldstatus van een nieuw product vast en het aanmaken in de audit trail.

        Args:
            product: Het zojuist ingevoegde product (met alle kolommen, zie `new_product`).
            state: De afgeleide stand.
        """
        self._fields(product, state)
        doel = self._doel(product)
        self.audit.record(AuditActie.AANMAKEN, doel, nieuwe_waarde=product.product_code)
        leeg = ProductState("", "", None, Veld(), Veld(), None, None)
        # Alleen de afleidbare velden: de overige invoer hoort bij het aanmaken zelf.
        velden = [v for v in ("tenant_ap", "tenant_ot") if v not in self.gekozen]
        self.audit.record_changes(doel, velden, leeg, state)

    def update(self, product: Product, oud: ProductState, nieuw: ProductState) -> None:
        """Schrijf de gewijzigde velden en leg elke wijziging vast (FR-134, FR-136).

        Args:
            product: Het product.
            oud: De stand vóór de wijziging.
            nieuw: De nieuwe stand.
        """
        self._columns(product, nieuw)
        self.session.flush()
        self._fields(product, nieuw)
        self.audit.record_changes(
            self._doel(product), AUDIT_VELDEN, oud, nieuw, gekozen=self.gekozen
        )
