"""Producten aanmaken, wijzigen en raadplegen (FR-001 t/m FR-009, FR-011, S-01 t/m S-03).

Een wijziging van Product_code, Kavel of een tenant werkt door in de VM's, databases, clusters en
loadbalancers van het product (AR-2); Kubernetes en endpoints volgen in stap 1.6.
"""

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import Niveau, Omgeving, Rol, VeldStatusCode
from isk.domain.derivation.tenant import GEEN, normalize_product_code
from isk.domain.infra_state import derive_infrastructure
from isk.domain.overrides import Veld
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, can_save, count_by_level
from isk.domain.validation.infra_findings import object_label
from isk.domain.vm_state import VM_AFGELEID, VmProducten, derive_from_products
from isk.persistence.models import Gebruiker, IskVersie, Product
from isk.persistence.repositories import product as product_repo
from isk.persistence.repositories.refdata import (
    ProductRefIds,
    load_product_ref_ids,
    load_reference_data,
)
from isk.persistence.repositories.sharing import linked_vms
from isk.persistence.repositories.vm import load_vm_states
from isk.services.aggregate import change_transaction, find_product, open_for_change
from isk.services.audit import AuditWriter
from isk.services.choices import Keuze
from isk.services.context import Actor, require_role
from isk.services.errors import NotFoundError, ServiceError, ValidationFailedError
from isk.services.infra_aggregate import (
    InfraContext,
    infra_check,
    infra_findings,
    load_product_infra,
    recompute_infrastructure,
    refuse_unstorable,
)
from isk.services.product_state import (
    ProductState,
    ProductWriter,
    apply_input,
    explicitly_none,
    input_findings,
    load_state,
    missing_input,
    state_findings,
)
from isk.services.vm_aggregate import VmContext, recompute_vms, vm_findings

PAGINA_GROOTTE = 50
"""S-01: paginering per 50."""
GEEN_KEUZE = Keuze(GEEN, "geen")
"""Bewust geen tenant (besluit 1.10)."""
PRODUCT_AFHANKELIJK = frozenset(
    {"database_naam", "lb_vip_naam", "type_lb", "ag_naam", "ag_listener_naam"}
)
"""AR-2: velden van databases, clusters en loadbalancers die van productvelden afhangen."""
OTA = frozenset({Omgeving.O, Omgeving.T, Omgeving.A})
P = frozenset({Omgeving.P})
TENANTVELDEN = {"tenant_ap": "Tenant_AP", "tenant_ot": "Tenant_OT"}
"""Afgeleide productvelden die zijn terug te zetten (FR-027), met hun v2-naam."""


@dataclass(frozen=True)
class ProductInvoer:
    """Invoer van het productformulier (S-02, S-03); codes zoals in de referentiedata.

    Bij Tenant_AP en Tenant_OT betekent None automatisch (DR-002, DR-003) en `GEEN` bewust geen.
    """

    productnaam: str
    product_code: str
    kavel: str | None
    tenant_ap: str | None = None
    kubernetes_cluster_ota: str | None = None
    kubernetes_cluster_p: str | None = None
    tenant_ot: str | None = None


@dataclass(frozen=True)
class FormOptions:
    """Keuzelijsten van het productformulier (FR-004, FR-005, FR-007).

    `automatisch` is per tenantveld de automatische keuze, of None als die er (nog) niet is;
    `ontbreekt` zijn de verplichte velden die nog leeg zijn (FR-063).
    """

    kavels: tuple[Keuze, ...]
    tenants: tuple[Keuze, ...]
    tenants_ot: tuple[Keuze, ...]
    kubernetes_clusters_ota: tuple[Keuze, ...]
    kubernetes_clusters_p: tuple[Keuze, ...]
    automatisch: Mapping[str, Keuze | None]
    ontbreekt: tuple[Bevinding, ...]


@dataclass(frozen=True)
class ProductRow:
    """Regel in het productoverzicht (S-01)."""

    product_code: str
    productnaam: str
    kavel: str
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


def _tenant_text(refdata: ReferenceData, state: ProductState, veld: str) -> str:
    """De tenant als tekst; "geen" als dat bewust is gekozen, leeg als hij nog ontbreekt."""
    waarde: Veld[str] = getattr(state, veld)
    if waarde.waarde is not None:
        return _label(refdata, "tenant", waarde.waarde)
    # Zonder Tenant_AP is er ook geen Tenant_OT af te leiden (DR-003).
    return "geen" if explicitly_none(waarde) or explicitly_none(state.tenant_ap) else ""


def _automatic_tenants(refdata: ReferenceData, state: ProductState) -> dict[str, Keuze | None]:
    """FR-005, FR-006: de automatische Tenant_AP en Tenant_OT, voor zover al bekend."""

    def keuze(veld: Veld[str]) -> Keuze | None:
        code = veld.afgeleide_waarde
        return Keuze(code, _label(refdata, "tenant", code)) if code else None

    ot = keuze(state.tenant_ot)
    if ot is None and explicitly_none(state.tenant_ap):
        ot = GEEN_KEUZE
    return {"tenant_ap": keuze(state.tenant_ap), "tenant_ot": ot}


def _preferred(keuzes: Iterable[tuple[Keuze, bool]], toelichting: str) -> tuple[Keuze, ...]:
    """Zet de passende keuzes vooraan en geef de overige een toelichting (AR-10)."""
    lijst = list(keuzes)
    overig = (Keuze(k.code, f"{k.label} ({toelichting})") for k, past in lijst if not past)
    return (*(k for k, past in lijst if past), *overig)


def _tenant_options(
    refdata: ReferenceData, kavel: str | None, huidige_tenant: str | None
) -> tuple[Keuze, ...]:
    if kavel is None:
        # Zonder kavel is nog niet te zeggen welke tenants passen (FR-005).
        return (
            (Keuze(huidige_tenant, _label(refdata, "tenant", huidige_tenant)),)
            if huidige_tenant
            else ()
        )
    passend = {t.tenant_id for t in refdata.tenants_for_kavel(kavel)}
    tenants = [
        t for _, t in sorted(refdata.tenants.items()) if t.actief or t.tenant_id == huidige_tenant
    ]
    return _preferred(
        ((Keuze(t.tenant_id, t.label), t.tenant_id in passend) for t in tenants),
        "hoort niet bij deze kavel",
    )


def form_options(
    factory: sessionmaker[Session], invoer: ProductInvoer, huidige_tenant: str | None = None
) -> FormOptions:
    """Geef de keuzelijsten van het productformulier: eerst wat past, dan de rest (AR-10).

    Waarden die volgens de regels niet passen, blijven kiesbaar met een toelichting; opslaan
    geeft dan een waarschuwing.

    Args:
        factory: Sessiefabriek.
        invoer: De invoer tot nu toe; de kavel bepaalt de tenants (FR-005).
        huidige_tenant: De huidige Tenant_AP; blijft kiesbaar na een kavelwissel (FR-009).

    Returns:
        De keuzelijsten.
    """
    with factory() as session:
        refdata = load_reference_data(session)
    kavel = invoer.kavel
    state = apply_input(None, invoer_to_state(invoer), refdata)
    kavels = [k for k in refdata.kavels.values() if k.actief or k.code == kavel]
    clusters = refdata.kubernetes_clusters.values()
    return FormOptions(
        kavels=_preferred(
            ((Keuze(k.code, k.label), k.productkavel) for k in kavels), "geen productkavel"
        ),
        tenants=(GEEN_KEUZE, *_tenant_options(refdata, kavel, huidige_tenant)),
        tenants_ot=(
            GEEN_KEUZE,
            *(Keuze(t.tenant_id, t.label) for t in refdata.tenants.values() if t.actief),
        ),
        automatisch=_automatic_tenants(refdata, state),
        ontbreekt=missing_input(state),
        kubernetes_clusters_ota=_preferred(
            ((Keuze(c.code, c.naam), c.omgevingen >= OTA) for c in clusters),
            "bedient niet O, T en A",
        ),
        kubernetes_clusters_p=_preferred(
            ((Keuze(c.code, c.naam), c.omgevingen >= P) for c in clusters), "bedient niet P"
        ),
    )


def _versie_text(session: Session, product_id: int) -> str:
    isk = product_repo.get_isk(session, product_id)
    if (isk.laatste_hoofdversie, isk.laatste_subversie) == (0, 0):
        return ""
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
        ).all()
        per_product = _object_findings(VmContext.load(session), producten)
        rijen = tuple(_row(session, refdata, ids, p, per_product.get(p.id, ())) for p in producten)
    return ProductPage(rijen, pagina, paginas)


def _object_findings(
    context: VmContext, producten: Collection[Product]
) -> dict[int, tuple[Bevinding, ...]]:
    """De bevindingen van alle objecten per product; een gedeelde VM telt bij elk product mee."""
    infra_context = InfraContext.load(context)
    infra = load_product_infra(infra_context, producten)
    vms = linked_vms(context.session, list(infra))
    uniek = {vm.id: vm for lijst in vms.values() for vm in lijst}
    per_vm = vm_findings(context, uniek.values())
    return {
        product_id: (
            *(b for vm in vms.get(product_id, ()) for b in per_vm[vm.id]),
            *infra_findings(infra_context, objecten),
        )
        for product_id, objecten in infra.items()
    }


def _row(
    session: Session,
    refdata: ReferenceData,
    ids: ProductRefIds,
    product: Product,
    van_objecten: tuple[Bevinding, ...],
) -> ProductRow:
    state = load_state(session, product, ids)
    bevindingen = [*state_findings(refdata, state), *van_objecten]
    return ProductRow(
        product_code=state.product_code,
        productnaam=state.productnaam,
        kavel=_label(refdata, "kavel", state.kavel),
        versie=_versie_text(session, product.id),
        waarschuwingen=count_by_level(bevindingen, Niveau.WAARSCHUWING),
        blokkerend=count_by_level(bevindingen, Niveau.FOUT)
        + count_by_level(bevindingen, Niveau.ONVOLLEDIG),
    )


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
        product = find_product(session, product_code)
        state = load_state(session, product, ids)
        van_objecten = _object_findings(VmContext.load(session), [product])
        return ProductView(
            state=state,
            kavel=_label(refdata, "kavel", state.kavel),
            tenant_ap=_tenant_text(refdata, state, "tenant_ap"),
            tenant_ot=_tenant_text(refdata, state, "tenant_ot"),
            kubernetes_cluster_ota=_label(refdata, "cluster", state.kubernetes_cluster_ota),
            kubernetes_cluster_p=_label(refdata, "cluster", state.kubernetes_cluster_p),
            versie=_versie_text(session, product.id),
            aangemaakt_door=_user_name(session, product.aangemaakt_door),
            gewijzigd_door=_user_name(session, product.gewijzigd_door),
            product=product,
            bevindingen=(*state_findings(refdata, state), *van_objecten.get(product.id, ())),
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
    with change_transaction(factory) as session:
        refdata, ids = load_reference_data(session), load_product_ref_ids(session)
        nieuw = apply_input(None, invoer_to_state(invoer), refdata)
        _refuse_errors(input_findings(session, refdata, nieuw, None, None))
        product = product_repo.create_product(
            session, ProductWriter.new_product(nieuw, ids), actor.gebruiker_id
        )
        gekozen = {v for v in TENANTVELDEN if getattr(invoer, v) is not None}
        writer = ProductWriter(session, AuditWriter(session, actor), ids, gekozen=gekozen)
        writer.create(product, nieuw)
        return nieuw.product_code


def invoer_to_state(invoer: ProductInvoer) -> ProductState:
    """Zet formulierinvoer om naar een (nog niet afgeleide) productstand.

    Args:
        invoer: De invoer.

    Returns:
        De stand met de gekozen waarden; `apply_input` leidt daarna af.
    """
    return ProductState.from_input(
        productnaam=invoer.productnaam.strip(),
        product_code=normalize_product_code(invoer.product_code),
        kavel=invoer.kavel or None,
        tenant_ap=invoer.tenant_ap or None,
        tenant_ot=invoer.tenant_ot or None,
        kubernetes_cluster_ota=invoer.kubernetes_cluster_ota or None,
        kubernetes_cluster_p=invoer.kubernetes_cluster_p or None,
    )


def _refuse_errors(bevindingen: list[Bevinding]) -> None:
    if not can_save(bevindingen):
        raise ValidationFailedError([b for b in bevindingen if b.niveau is Niveau.FOUT])


def normalize_input(invoer: ProductInvoer) -> ProductInvoer:
    """S-02: toon de Product_code zoals hij wordt opgeslagen (DR-001).

    Args:
        invoer: De invoer tot nu toe.

    Returns:
        De invoer met genormaliseerde Product_code.
    """
    return replace(invoer, product_code=normalize_product_code(invoer.product_code))


type Label = Callable[[str | None], str]


def _field_impact(
    label: Label, naam: str, voor: Veld[str], na: Veld[str]
) -> tuple[ImpactRegel | None, ImpactRegel | None]:
    huidig = label(voor.waarde)
    if na.status is VeldStatusCode.AUTOMATISCH:
        if na.waarde == voor.waarde:
            return None, None
        return ImpactRegel(naam, huidig, label(na.waarde)), None
    if na.afgeleide_waarde in {voor.afgeleide_waarde, na.waarde}:
        return None, None
    nieuw_afgeleid = label(na.afgeleide_waarde) or "(leeg)"
    return None, ImpactRegel(naam, huidig, f"afgeleid wordt {nieuw_afgeleid}")


@dataclass(frozen=True)
class ObjectImpact:
    """Gevolgen van een productwijziging voor de objecten van het product (AR-2)."""

    regels: tuple[tuple[ImpactRegel | None, ImpactRegel | None], ...]
    oude_bevindingen: tuple[Bevinding, ...]
    nieuwe_bevindingen: tuple[Bevinding, ...]


def _vm_impact(context: VmContext, product: Product, nieuw: ProductState) -> ObjectImpact:
    """Bereken in het geheugen wat Tenant en AD_domain van de VM's worden (FR-008)."""

    def gewijzigd(producten: VmProducten) -> VmProducten:
        return VmProducten(
            tuple(
                replace(
                    p,
                    product_code=nieuw.product_code,
                    kavel=nieuw.kavel,
                    tenant_ap=nieuw.tenant_ap.waarde,
                    tenant_ot=nieuw.tenant_ot.waarde,
                )
                if p.product_code == product.product_code
                else p
                for p in producten.producten
            )
        )

    vms = linked_vms(context.session, [product.id]).get(product.id, [])
    standen = load_vm_states(context.session, vms, context.refs)
    producten_per_vm = context.producten(list(standen))
    labels = context.refs.labels()
    regels: list[tuple[ImpactRegel | None, ImpactRegel | None]] = []
    oude: list[Bevinding] = []
    nieuwe: list[Bevinding] = []
    for vm_id, voor in standen.items():
        producten_oud = producten_per_vm[vm_id]
        producten_nieuw = gewijzigd(producten_oud)
        na = derive_from_products(voor, producten_nieuw)
        for veld in ("tenant", "ad_domain"):
            naam = f"{VM_AFGELEID[veld]} van {voor.naam}"
            label = _code_label(labels.get(veld, {}))
            regels.append(_field_impact(label, naam, getattr(voor, veld), getattr(na, veld)))
        oude.extend(context.check(voor, producten_oud))
        nieuwe.extend(context.check(na, producten_nieuw))
    return ObjectImpact(tuple(regels), tuple(oude), tuple(nieuwe))


def _infra_impact(context: InfraContext, product: Product, nieuw: ProductState) -> ObjectImpact:
    """Bereken in het geheugen de nieuwe namen en Type_LB (FR-008); weiger dubbele namen."""
    infra = load_product_infra(context, [product])[product.id]
    basis = replace(infra.basis, product_code=nieuw.product_code, tenant_ap=nieuw.tenant_ap.waarde)
    state = derive_infrastructure(infra.state, basis)
    refuse_unstorable(context, state, basis)
    label = _code_label(context.refs.labels()["type_lb"])
    regels = [
        _field_impact(
            label,
            f"{voor.velden[veld]} van {object_label(voor, infra.basis)}",
            getattr(voor, veld),
            getattr(na, veld),
        )
        for voor in infra.state.onderdelen
        if (na := state.find(voor.soort, voor.sleutel)) is not None
        for veld in voor.velden
        if veld in PRODUCT_AFHANKELIJK
    ]
    nieuwe = (b for lijst in infra_check(context, state, basis).findings().values() for b in lijst)
    return ObjectImpact(tuple(regels), infra_findings(context, infra), tuple(nieuwe))


def _code_label(labels: Mapping[str, str]) -> Label:
    return lambda code: labels.get(code, code) if code else ""


def _impact(
    refdata: ReferenceData,
    oud: ProductState,
    nieuw: ProductState,
    objecten: Sequence[ObjectImpact],
    *,
    tenant_gekozen: bool,
) -> Impact | None:
    gewijzigd = (oud.product_code, oud.kavel, oud.tenant_ap.waarde) != (
        nieuw.product_code,
        nieuw.kavel,
        nieuw.tenant_ap.waarde,
    )
    if not gewijzigd:
        return None

    # Een Tenant_AP die de gebruiker zelf koos, is de wijziging zelf en geen gevolg ervan.
    def tenant(code: str | None) -> str:
        return _label(refdata, "tenant", code)

    regels = [_field_impact(tenant, "Tenant_OT", oud.tenant_ot, nieuw.tenant_ot)]
    regels += [regel for deel in objecten for regel in deel.regels]
    if not tenant_gekozen:
        regels.insert(0, _field_impact(tenant, "Tenant_AP", oud.tenant_ap, nieuw.tenant_ap))
    oude_objecten = [b for deel in objecten for b in deel.oude_bevindingen]
    nieuwe_objecten = [b for deel in objecten for b in deel.nieuwe_bevindingen]
    oude = {(b.onderdeel, b.melding) for b in (*state_findings(refdata, oud), *oude_objecten)}
    alle_nieuwe = (*state_findings(refdata, nieuw), *nieuwe_objecten)
    return Impact(
        afgeleid_wijzigt=tuple(a for a, _ in regels if a is not None),
        overschreven_blijft=tuple(b for _, b in regels if b is not None),
        nieuwe_bevindingen=tuple(b for b in alle_nieuwe if (b.onderdeel, b.melding) not in oude),
    )


def _chosen_tenants(invoer: ProductInvoer, oud: ProductState, nieuw: ProductState) -> set[str]:
    """Welke tenantvelden heeft de gebruiker zelf gezet of teruggezet?"""
    gekozen = set()
    for veld in TENANTVELDEN:
        voor, na = getattr(oud, veld), getattr(nieuw, veld)
        zelf_gezet = getattr(invoer, veld) is not None and voor.waarde != na.waarde
        if zelf_gezet or voor.status != na.status:
            gekozen.add(veld)
    return gekozen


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
    with change_transaction(factory) as session:
        refdata, ids = load_reference_data(session), load_product_ref_ids(session)
        product = open_for_change(session, product_code, versie_teller)
        oud = load_state(session, product, ids)
        nieuw = apply_input(oud, invoer_to_state(invoer), refdata)
        _refuse_errors(input_findings(session, refdata, nieuw, oud, product.id))
        gekozen = _chosen_tenants(invoer, oud, nieuw)
        context = VmContext.load(session)
        gevolgen = (
            _vm_impact(context, product, nieuw),
            _infra_impact(InfraContext.load(context), product, nieuw),
        )
        impact = _impact(refdata, oud, nieuw, gevolgen, tenant_gekozen="tenant_ap" in gekozen)
        if impact is not None and not bevestigd:
            return UpdateResult(oud.product_code, opgeslagen=False, impact=impact)
        audit = AuditWriter(session, actor)
        ProductWriter(session, audit, ids, gekozen=gekozen).update(product, oud, nieuw)
        # AR-1: herbereken in dezelfde transactie, ook de VM's die het product deelt (A-06).
        eigen_vms = linked_vms(session, [product.id]).get(product.id, [])
        context = VmContext.load(session)
        recompute_vms(context, audit, product, eigen_vms)
        recompute_infrastructure(InfraContext.load(context), audit, [product])
        return UpdateResult(nieuw.product_code, opgeslagen=True, impact=impact)


def current_input(state: ProductState) -> ProductInvoer:
    """Geef de opgeslagen productgegevens als formulierinvoer.

    Args:
        state: De productstand.

    Returns:
        De invoer; de tenants alleen als die handmatig zijn overschreven.
    """

    def keuze(veld: Veld[str]) -> str | None:
        if veld.status is VeldStatusCode.AUTOMATISCH:
            return None
        return veld.waarde or GEEN

    return ProductInvoer(
        productnaam=state.productnaam,
        product_code=state.product_code,
        kavel=state.kavel,
        tenant_ap=keuze(state.tenant_ap),
        kubernetes_cluster_ota=state.kubernetes_cluster_ota,
        kubernetes_cluster_p=state.kubernetes_cluster_p,
        tenant_ot=keuze(state.tenant_ot),
    )


@dataclass(frozen=True)
class TenantRevert:
    """Gegevens voor de bevestiging van het terugzetten van een tenantveld (US-02.04)."""

    naam: str
    veld: str
    veldnaam: str
    huidig: str
    afgeleid: str
    versie_teller: int


def _reverted_input(state: ProductState, veld: str) -> ProductInvoer:
    invoer = current_input(state)
    if veld == "tenant_ap":
        return replace(invoer, tenant_ap=None)
    return replace(invoer, tenant_ot=None)


def tenant_revert_preview(
    factory: sessionmaker[Session], actor: Actor, product_code: str, veld: str
) -> TenantRevert:
    """FR-027: toon de huidige en de afgeleide waarde van een overschreven tenantveld.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        veld: `tenant_ap` of `tenant_ot`.

    Returns:
        De gegevens voor de bevestiging.

    Raises:
        NotFoundError: als het product niet bestaat of het veld niet is af te leiden.
        ServiceError: als het veld al automatisch is.
    """
    require_role(actor, Rol.INVOERDER)
    if veld not in TENANTVELDEN:
        raise NotFoundError("Dit veld heeft geen afgeleide waarde.")
    with factory() as session:
        refdata, ids = load_reference_data(session), load_product_ref_ids(session)
        product = find_product(session, product_code)
        state = load_state(session, product, ids)
        huidig: Veld[str] = getattr(state, veld)
        if huidig.status is VeldStatusCode.AUTOMATISCH:
            raise ServiceError(f"{TENANTVELDEN[veld]} is al automatisch.")
        nieuw = apply_input(state, invoer_to_state(_reverted_input(state, veld)), refdata)
        return TenantRevert(
            product.product_code,
            veld,
            TENANTVELDEN[veld],
            _tenant_text(refdata, state, veld),
            _tenant_text(refdata, nieuw, veld),
            product.versie_teller,
        )


def revert_tenant(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    veld: str,
    *,
    versie_teller: int,
) -> None:
    """FR-027, AR-4: zet Tenant_AP of Tenant_OT terug en herbereken wat ervan afhangt.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        veld: `tenant_ap` of `tenant_ot`.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Raises:
        NotFoundError: als het product niet bestaat of het veld niet is af te leiden.
        ServiceError: als het veld al automatisch is.
        ConflictError: als het product intussen is gewijzigd.
    """
    tenant_revert_preview(factory, actor, product_code, veld)
    # `update_product` controleert de versie_teller, dus een tussentijdse wijziging valt op.
    invoer = _reverted_input(get_product(factory, product_code).state, veld)
    update_product(
        factory, actor, product_code, invoer, versie_teller=versie_teller, bevestigd=True
    )
