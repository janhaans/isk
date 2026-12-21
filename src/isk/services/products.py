"""Producten aanmaken, wijzigen en raadplegen (FR-001 t/m FR-009, FR-011, S-01 t/m S-03).

In stap 1.3 bestaan alleen de productvelden; de herberekening van VM's, endpoints en andere
objecten (AR-2) en het impactoverzicht daarvan volgen in de stappen 1.4 t/m 1.6.
"""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import Niveau, Omgeving, Rol, VeldStatusCode
from isk.domain.derivation.tenant import (
    normalize_product_code,
)
from isk.domain.overrides import Veld
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, can_save, count_by_level
from isk.persistence.db import transaction
from isk.persistence.models import Gebruiker, IskVersie, Product
from isk.persistence.repositories import product as product_repo
from isk.persistence.repositories.refdata import (
    ProductRefIds,
    load_product_ref_ids,
    load_reference_data,
)
from isk.services.audit import AuditWriter
from isk.services.context import Actor, require_role
from isk.services.errors import ConflictError, NotFoundError, ValidationFailedError
from isk.services.product_state import (
    ProductState,
    ProductWriter,
    apply_input,
    input_findings,
    load_state,
    state_findings,
)

PAGINA_GROOTTE = 50
"""S-01: paginering per 50."""
GEEN_VERSIE = "—"
OTA = frozenset({Omgeving.O, Omgeving.T, Omgeving.A})
P = frozenset({Omgeving.P})


@dataclass(frozen=True)
class ProductInvoer:
    """Invoer van het productformulier (S-02, S-03); codes zoals in de referentiedata."""

    productnaam: str
    product_code: str
    kavel: str | None
    tenant_ap: str | None = None
    kubernetes_cluster_ota: str | None = None
    kubernetes_cluster_p: str | None = None


@dataclass(frozen=True)
class Keuze:
    """Een waarde in een keuzelijst."""

    code: str
    label: str


@dataclass(frozen=True)
class FormOptions:
    """Keuzelijsten van het productformulier (FR-004, FR-005, FR-007)."""

    kavels: tuple[Keuze, ...]
    tenants: tuple[Keuze, ...]
    kubernetes_clusters_ota: tuple[Keuze, ...]
    kubernetes_clusters_p: tuple[Keuze, ...]


@dataclass(frozen=True)
class ProductRow:
    """Regel in het productoverzicht (S-01)."""

    product_code: str
    productnaam: str
    kavel: str
    tenant_ap: str
    versie: str
    waarschuwingen: int
    blokkerend: int


@dataclass(frozen=True)
class ProductPage:
    """Eén pagina van het productoverzicht."""

    rijen: tuple[ProductRow, ...]
    pagina: int
    paginas: int


@dataclass(frozen=True)
class ProductView:
    """Een product met labels, veldstatus en bevindingen (S-03, tabblad Algemeen)."""

    state: ProductState
    kavel: str
    tenant_ap: str
    tenant_ot: str
    kubernetes_cluster_ota: str
    kubernetes_cluster_p: str
    versie: str
    aangemaakt_door: str
    gewijzigd_door: str
    product: Product
    bevindingen: tuple[Bevinding, ...]


@dataclass(frozen=True)
class ImpactRegel:
    """Eén regel van het impactoverzicht: veld, huidige en nieuwe waarde."""

    veld: str
    huidig: str
    nieuw: str


@dataclass(frozen=True)
class Impact:
    """FR-008: wat een wijziging van Product_code, Kavel of Tenant_AP doet."""

    afgeleid_wijzigt: tuple[ImpactRegel, ...]
    overschreven_blijft: tuple[ImpactRegel, ...]
    nieuwe_bevindingen: tuple[Bevinding, ...]


@dataclass(frozen=True)
class UpdateResult:
    """Uitkomst van `update_product`: opgeslagen, of eerst bevestigen (FR-008)."""

    product_code: str
    opgeslagen: bool
    impact: Impact | None = None


def _label(refdata: ReferenceData, lijst: str, code: str | None) -> str:
    if code is None:
        return ""
    if lijst == "kavel":
        kavel = refdata.kavels.get(code)
        return kavel.label if kavel else code
    if lijst == "tenant":
        tenant = refdata.tenants.get(code)
        return tenant.label if tenant else code
    cluster = refdata.kubernetes_clusters.get(code)
    return cluster.naam if cluster else code


def form_options(
    factory: sessionmaker[Session], kavel: str | None, huidige_tenant: str | None = None
) -> FormOptions:
    """Geef de keuzelijsten van het productformulier.

    Args:
        factory: Sessiefabriek.
        kavel: De gekozen kavel; bepaalt de tenants (FR-005).
        huidige_tenant: De huidige Tenant_AP; blijft kiesbaar na een kavelwissel (FR-009).

    Returns:
        De keuzelijsten.
    """
    with factory() as session:
        refdata = load_reference_data(session)
    kavels = tuple(
        Keuze(k.code, k.label) for k in refdata.kavels.values() if k.productkavel and k.actief
    )
    tenants = [Keuze(t.tenant_id, t.label) for t in refdata.tenants_for_kavel(kavel or "")]
    if huidige_tenant and all(t.code != huidige_tenant for t in tenants):
        label = _label(refdata, "tenant", huidige_tenant)
        tenants.append(Keuze(huidige_tenant, f"{label} (hoort niet bij deze kavel)"))
    clusters = refdata.kubernetes_clusters.values()
    return FormOptions(
        kavels=kavels,
        tenants=tuple(tenants),
        kubernetes_clusters_ota=tuple(
            Keuze(c.code, c.naam) for c in clusters if c.omgevingen >= OTA
        ),
        kubernetes_clusters_p=tuple(Keuze(c.code, c.naam) for c in clusters if c.omgevingen >= P),
    )


def _versie_text(session: Session, product_id: int) -> str:
    isk = product_repo.get_isk(session, product_id)
    if (isk.laatste_hoofdversie, isk.laatste_subversie) == (0, 0):
        return GEEN_VERSIE
    status = session.scalars(
        select(IskVersie.status)
        .filter_by(isk_id=isk.id)
        .order_by(IskVersie.gepubliceerd_op.desc())
        .limit(1)
    ).first()
    return f"{isk.laatste_hoofdversie}.{isk.laatste_subversie} {status or ''}".strip()


def list_products(factory: sessionmaker[Session], pagina: int = 1) -> ProductPage:
    """S-01: het productoverzicht, op Product_code, per 50.

    Args:
        factory: Sessiefabriek.
        pagina: Paginanummer, vanaf 1.

    Returns:
        De gevraagde pagina (begrensd tot de bestaande pagina's).
    """
    with factory() as session:
        refdata, ids = load_reference_data(session), load_product_ref_ids(session)
        totaal = session.scalar(select(func.count()).select_from(Product)) or 0
        paginas = max(1, -(-totaal // PAGINA_GROOTTE))
        pagina = min(max(1, pagina), paginas)
        producten = session.scalars(
            select(Product)
            .order_by(Product.product_code)
            .offset((pagina - 1) * PAGINA_GROOTTE)
            .limit(PAGINA_GROOTTE)
        )
        rijen = tuple(_row(session, refdata, ids, p) for p in producten)
    return ProductPage(rijen, pagina, paginas)


def _row(
    session: Session, refdata: ReferenceData, ids: ProductRefIds, product: Product
) -> ProductRow:
    state = load_state(session, product, ids)
    bevindingen = state_findings(refdata, state)
    return ProductRow(
        product_code=state.product_code,
        productnaam=state.productnaam,
        kavel=_label(refdata, "kavel", state.kavel),
        tenant_ap=state.tenant_ap.waarde or "",
        versie=_versie_text(session, product.id),
        waarschuwingen=count_by_level(bevindingen, Niveau.WAARSCHUWING),
        blokkerend=count_by_level(bevindingen, Niveau.FOUT)
        + count_by_level(bevindingen, Niveau.ONVOLLEDIG),
    )


def _get(session: Session, product_code: str) -> Product:
    product = product_repo.get_by_code(session, normalize_product_code(product_code))
    if product is None:
        raise NotFoundError(f"Product {product_code} bestaat niet.")
    return product


def _user_name(session: Session, gebruiker_id: int | None) -> str:
    gebruiker = session.get(Gebruiker, gebruiker_id) if gebruiker_id else None
    return gebruiker.weergavenaam if gebruiker else ""


def get_product(factory: sessionmaker[Session], product_code: str) -> ProductView:
    """S-03: een product met labels, veldstatus en bevindingen.

    Args:
        factory: Sessiefabriek.
        product_code: De Product_code.

    Returns:
        Het product.

    Raises:
        NotFoundError: als het product niet bestaat.
    """
    with factory() as session:
        refdata, ids = load_reference_data(session), load_product_ref_ids(session)
        product = _get(session, product_code)
        state = load_state(session, product, ids)
        return ProductView(
            state=state,
            kavel=_label(refdata, "kavel", state.kavel),
            tenant_ap=_label(refdata, "tenant", state.tenant_ap.waarde),
            tenant_ot=_label(refdata, "tenant", state.tenant_ot.waarde),
            kubernetes_cluster_ota=_label(refdata, "cluster", state.kubernetes_cluster_ota),
            kubernetes_cluster_p=_label(refdata, "cluster", state.kubernetes_cluster_p),
            versie=_versie_text(session, product.id),
            aangemaakt_door=_user_name(session, product.aangemaakt_door),
            gewijzigd_door=_user_name(session, product.gewijzigd_door),
            product=product,
            bevindingen=tuple(state_findings(refdata, state)),
        )


def create_product(factory: sessionmaker[Session], actor: Actor, invoer: ProductInvoer) -> str:
    """FR-001 t/m FR-007: maak een product aan met ISK en regelset (FR-002).

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        invoer: De ingevoerde gegevens.

    Returns:
        De genormaliseerde Product_code.

    Raises:
        NotAuthorizedError: als de gebruiker geen Invoerder is.
        ValidationFailedError: bij bevindingen van niveau Fout (FR-060).
    """
    require_role(actor, Rol.INVOERDER)
    with transaction(factory) as session:
        refdata, ids = load_reference_data(session), load_product_ref_ids(session)
        nieuw = apply_input(None, invoer_to_state(invoer), refdata)
        _refuse_errors(input_findings(session, refdata, nieuw, None, None))
        product = product_repo.create_product(
            session, ProductWriter.new_product(nieuw, ids), actor.gebruiker_id
        )
        gekozen = invoer.tenant_ap is not None
        writer = ProductWriter(session, AuditWriter(session, actor), ids, tenant_gekozen=gekozen)
        writer.create(product, nieuw)
        return nieuw.product_code


def invoer_to_state(invoer: ProductInvoer) -> ProductState:
    """Zet formulierinvoer om naar een (nog niet afgeleide) productstand.

    Args:
        invoer: De invoer.

    Returns:
        De stand met de gekozen waarden; Tenant_OT wordt later afgeleid.
    """
    return ProductState.from_input(
        productnaam=invoer.productnaam.strip(),
        product_code=normalize_product_code(invoer.product_code),
        kavel=invoer.kavel or None,
        tenant_ap=invoer.tenant_ap or None,
        kubernetes_cluster_ota=invoer.kubernetes_cluster_ota or None,
        kubernetes_cluster_p=invoer.kubernetes_cluster_p or None,
    )


def _refuse_errors(bevindingen: list[Bevinding]) -> None:
    if not can_save(bevindingen):
        raise ValidationFailedError([b for b in bevindingen if b.niveau is Niveau.FOUT])


def _field_impact(
    refdata: ReferenceData, naam: str, voor: Veld[str], na: Veld[str]
) -> tuple[ImpactRegel | None, ImpactRegel | None]:
    huidig = _label(refdata, "tenant", voor.waarde)
    if na.status is VeldStatusCode.AUTOMATISCH:
        if na.waarde == voor.waarde:
            return None, None
        return ImpactRegel(naam, huidig, _label(refdata, "tenant", na.waarde)), None
    if na.afgeleide_waarde in {voor.afgeleide_waarde, na.waarde}:
        return None, None
    nieuw_afgeleid = _label(refdata, "tenant", na.afgeleide_waarde) or "(leeg)"
    return None, ImpactRegel(naam, huidig, f"afgeleid wordt {nieuw_afgeleid}")


def _impact(
    refdata: ReferenceData, oud: ProductState, nieuw: ProductState, *, tenant_gekozen: bool
) -> Impact | None:
    gewijzigd = (oud.product_code, oud.kavel, oud.tenant_ap.waarde) != (
        nieuw.product_code,
        nieuw.kavel,
        nieuw.tenant_ap.waarde,
    )
    if not gewijzigd:
        return None
    # Een Tenant_AP die de gebruiker zelf koos, is de wijziging zelf en geen gevolg ervan.
    regels = [_field_impact(refdata, "Tenant_OT", oud.tenant_ot, nieuw.tenant_ot)]
    if not tenant_gekozen:
        regels.insert(0, _field_impact(refdata, "Tenant_AP", oud.tenant_ap, nieuw.tenant_ap))
    oude = {b.melding for b in state_findings(refdata, oud)}
    return Impact(
        afgeleid_wijzigt=tuple(a for a, _ in regels if a is not None),
        overschreven_blijft=tuple(b for _, b in regels if b is not None),
        nieuwe_bevindingen=tuple(
            b for b in state_findings(refdata, nieuw) if b.melding not in oude
        ),
    )


def update_product(  # noqa: PLR0913 - versie_teller en bevestiging horen bij de handeling.
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    invoer: ProductInvoer,
    *,
    versie_teller: int,
    bevestigd: bool,
) -> UpdateResult:
    """Wijzig een product (S-03) met impactoverzicht (FR-008) en optimistic locking (NFR-021).

    Wijzigen Product_code, Kavel of Tenant_AP en is er nog niet bevestigd, dan wordt niets
    opgeslagen en komt het impactoverzicht terug.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: De huidige Product_code.
        invoer: De nieuwe gegevens.
        versie_teller: De `versie_teller` waarop het formulier is gebaseerd.
        bevestigd: True als de gebruiker het impactoverzicht heeft bevestigd.

    Returns:
        De uitkomst.

    Raises:
        NotAuthorizedError: als de gebruiker geen Invoerder is.
        NotFoundError: als het product niet bestaat.
        ConflictError: als het product intussen is gewijzigd.
        ValidationFailedError: bij bevindingen van niveau Fout.
    """
    require_role(actor, Rol.INVOERDER)
    with transaction(factory) as session:
        refdata, ids = load_reference_data(session), load_product_ref_ids(session)
        product = _get(session, product_code)
        if product.versie_teller != versie_teller:
            raise ConflictError
        oud = load_state(session, product, ids)
        nieuw = apply_input(oud, invoer_to_state(invoer), refdata)
        _refuse_errors(input_findings(session, refdata, nieuw, oud, product.id))
        gekozen = (invoer.tenant_ap or None) != oud.tenant_ap.waarde
        impact = _impact(refdata, oud, nieuw, tenant_gekozen=gekozen)
        if impact is not None and not bevestigd:
            return UpdateResult(oud.product_code, opgeslagen=False, impact=impact)
        writer = ProductWriter(session, AuditWriter(session, actor), ids, tenant_gekozen=gekozen)
        writer.update(product, oud, nieuw)
        return UpdateResult(nieuw.product_code, opgeslagen=True, impact=impact)
