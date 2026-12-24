"""Koppelen en ontkoppelen van VM's en File Shares.

FR-042, FR-046, FR-102, FR-103, A-06. Ontkoppelen en "Product verwijderen" gebruiken dezelfde
functie `release_object`.
"""

from dataclasses import dataclass, replace

from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import AuditActie, Omgeving, Rol
from isk.domain.validation.infra_findings import cluster_title
from isk.persistence.models import FileShare, Product, Vm
from isk.persistence.repositories import sharing as repo
from isk.persistence.repositories.infrastructure import products_with_server
from isk.persistence.repositories.sharing import GedeeldObject, Soort
from isk.services.aggregate import (
    change_transaction,
    find_product,
    open_for_change,
    touch_products,
)
from isk.services.audit import AuditDoel, AuditWriter
from isk.services.context import Actor, require_role
from isk.services.errors import ConfirmationError, NotFoundError, ServiceError
from isk.services.infra_aggregate import (
    InfraContext,
    load_product_infra,
    recompute_infrastructure,
    release_vm,
)
from isk.services.vm_aggregate import VmContext, recompute_vms

# De weblaag kent de persistentielaag niet; zij krijgt de soorten van deze service.
VM_SOORT = repo.VM
FILE_SHARE_SOORT = repo.FILE_SHARE

ZOEK_LIMIET = 50
"""Maximaal aantal zoekresultaten bij "Bestaande koppelen"."""


@dataclass(frozen=True)
class Gevonden:
    """Een bestaande VM of File Share (FR-042).

    `gekoppeld` is True als het object al bij het product hoort; dan valt er niets te koppelen.
    """

    id: int
    naam: str
    producten: tuple[str, ...]
    omgevingen: tuple[str, ...]
    gekoppeld: bool = False


@dataclass(frozen=True)
class ReleasePlan:
    """Wat er gebeurt als een product een object loslaat (FR-101, FR-102, FR-103).

    Attributes:
        id: Het object.
        naam: Server_naam of File_Share.
        overige_producten: Product_codes die het object blijven gebruiken; leeg = verwijderen.
        verwijzingen: Databases van andere producten die op een VM staan die verdwijnt (VR-011).
    """

    id: int
    naam: str
    overige_producten: tuple[str, ...]
    verwijzingen: tuple[str, ...] = ()

    @property
    def verdwijnt(self) -> bool:
        """True als geen ander product het object gebruikt."""
        return not self.overige_producten


@dataclass(frozen=True)
class UnlinkPreview:
    """Gegevens voor de bevestigingspagina van ontkoppelen.

    `blokkades` zegt welke databases de VM nog nodig hebben; ontkoppelen kan dan niet.
    """

    product_code: str
    versie_teller: int
    plan: ReleasePlan
    blokkades: tuple[str, ...]


def release_plans(
    session: Session, soort: Soort, product: Product, objecten: list[GedeeldObject]
) -> list[ReleasePlan]:
    """Bepaal per object wat er gebeurt als het product het loslaat.

    Args:
        session: Open sessie.
        soort: VM of File Share.
        product: Het product.
        objecten: Gekoppelde objecten.

    Returns:
        De plannen, in dezelfde volgorde.
    """
    gekoppeld = repo.linked_products(session, soort, [o.id for o in objecten])
    plannen = []
    for obj in objecten:
        overige = [p.product_code for p in gekoppeld.get(obj.id, []) if p.id != product.id]
        verwijzingen = (
            () if overige or soort is not VM_SOORT else _references(session, product, obj)
        )
        plannen.append(ReleasePlan(obj.id, soort.naam(obj), tuple(overige), verwijzingen))
    return plannen


def _references(session: Session, product: Product, obj: GedeeldObject) -> tuple[str, ...]:
    """Databases van andere producten die op deze VM staan; die verwijzing vervalt straks."""
    gevonden = products_with_server(session, obj.id)
    return tuple(
        f"{naam} ({session.get_one(Product, product_id).product_code})"
        for product_id, namen in gevonden.items()
        if product_id != product.id
        for naam in namen
    )


def _blockades(
    session: Session, product: Product, obj: GedeeldObject, plan: ReleasePlan
) -> tuple[str, ...]:
    """FR-042, besluit 1.26: een VM waar een database op staat, is niet los te laten.

    Verdwijnt de VM, dan tellen ook databases van andere producten. Van een cluster moet minstens
    één server overblijven.
    """
    if not isinstance(obj, Vm):
        return ()
    eigen = products_with_server(session, obj.id).get(product.id, [])
    namen = [*eigen, *plan.verwijzingen]
    meldingen = []
    if namen:
        werkwoord, databases = (
            ("staat", "die database") if len(namen) == 1 else ("staan", "die databases")
        )
        meldingen.append(
            f"Op deze VM {werkwoord} {', '.join(namen)}. "
            f"Kies bij {databases} eerst een andere server."
        )
    context = InfraContext.load(VmContext.load(session))
    infra = load_product_infra(context, [product])[product.id]
    meldingen += [
        f"Deze VM is de enige server van {cluster_title(cluster, infra.basis)}. "
        "Geef dat cluster eerst een andere server."
        for cluster in infra.state.clusters
        if cluster.cluster_members.waarde == (obj.server_naam,)
        and infra.state.databases_in(cluster.sleutel)
    ]
    return tuple(meldingen)


def release_object(  # noqa: PLR0913 - context, object en product horen bij de handeling.
    context: VmContext,
    audit: AuditWriter,
    soort: Soort,
    product: Product,
    obj: GedeeldObject,
    *,
    product_verdwijnt: bool = False,
) -> None:
    """FR-102, FR-103: verwijder de koppeling, en het object als niemand het nog gebruikt.

    De aanroeper legt de handeling zelf vast in de audit trail; alleen de herberekening van een
    VM die blijft en van de clusters en loadbalancers van het product schrijft hier auditregels.

    Args:
        context: Referentiedata en producten.
        audit: De auditschrijver van de handeling.
        soort: VM of File Share.
        product: Het product dat het object loslaat.
        obj: Het object.
        product_verdwijnt: True als het product zelf wordt verwijderd; zijn eigen clusters en
            loadbalancers hoeven dan niet meer te worden bijgewerkt.
    """
    session = context.session
    repo.remove_link(session, soort, product.id, obj.id)
    overige = repo.linked_products(session, soort, [obj.id]).get(obj.id, [])
    if isinstance(obj, Vm):
        loslater = None if product_verdwijnt else product
        release_vm(context, audit, loslater, obj, verdwijnt=not overige)
    if not overige:
        repo.delete_object(session, soort, obj.id)
        return
    if isinstance(obj, Vm):
        recompute_vms(context, audit, overige[0], [obj])


def linked_object(
    session: Session, soort: Soort, product: Product, object_id: int
) -> GedeeldObject:
    """Geef een object dat aan het product is gekoppeld.

    Args:
        session: Open sessie.
        soort: VM of File Share.
        product: Het product.
        object_id: Het object.

    Returns:
        Het object.

    Raises:
        NotFoundError: als het object niet bestaat of niet bij het product hoort.
    """
    obj = repo.get_object(session, soort, object_id)
    if obj is None or not repo.is_linked(session, soort, product.id, object_id):
        raise NotFoundError(f"Deze {soort.label} hoort niet bij product {product.product_code}.")
    return obj


def link_doel(soort: Soort, naam: str, object_id: int, product: Product) -> AuditDoel:
    """FR-134: (ont)koppelen is het aanmaken of verwijderen van een koppeling.

    Args:
        soort: VM of File Share.
        naam: Naam van het object.
        object_id: Het object.
        product: Het product.

    Returns:
        Het auditdoel met de koppeltabel als entiteittype.
    """
    label = f"{product.product_code} ↔ {naam}"
    return AuditDoel(
        soort.koppeling.__tablename__, object_id, label, product.id, product.product_code
    )


def environments(obj: GedeeldObject) -> tuple[str, ...]:
    """Geef de omgevingen van een object: één bij een VM, één of meer bij een File Share.

    Args:
        obj: De VM of File Share.

    Returns:
        De omgevingscodes, in de volgorde O, T, A, P.
    """
    if isinstance(obj, FileShare):
        gekozen = {o.omgeving for o in obj.omgevingen}
        return tuple(o.value for o in Omgeving if o.value in gekozen)
    return (obj.omgeving,)


def _found(session: Session, soort: Soort, objecten: list[GedeeldObject]) -> tuple[Gevonden, ...]:
    gekoppeld = repo.linked_products(session, soort, [o.id for o in objecten])
    return tuple(
        Gevonden(
            o.id,
            soort.naam(o),
            tuple(p.product_code for p in gekoppeld.get(o.id, [])),
            environments(o),
        )
        for o in objecten
    )


def existing_object(session: Session, soort: Soort, product: Product, naam: str) -> Gevonden | None:
    """FR-042: zoek het bestaande object met precies deze naam.

    Args:
        session: Open sessie.
        soort: VM of File Share.
        product: Het product.
        naam: De naam die de gebruiker wil toevoegen.

    Returns:
        Het object, met of het al aan het product is gekoppeld; None als de naam vrij is.
    """
    obj = repo.find_by_name(session, soort, naam) if naam else None
    if obj is None:
        return None
    gekoppeld = repo.is_linked(session, soort, product.id, obj.id)
    return replace(_found(session, soort, [obj])[0], gekoppeld=gekoppeld)


def search_objects(
    factory: sessionmaker[Session], actor: Actor, soort: Soort, product_code: str, zoekterm: str
) -> tuple[Gevonden, ...]:
    """FR-042: zoek bestaande objecten die nog niet aan het product zijn gekoppeld.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        soort: VM of File Share.
        product_code: Het product.
        zoekterm: Deel van de naam; leeg geeft geen resultaten.

    Returns:
        Maximaal `ZOEK_LIMIET` resultaten.
    """
    require_role(actor, Rol.INVOERDER)
    zoekterm = zoekterm.strip()
    with factory() as session:
        product = find_product(session, product_code)
        if not zoekterm:
            return ()
        objecten = repo.search_unlinked(session, soort, product.id, zoekterm, ZOEK_LIMIET)
        return _found(session, soort, objecten)


def link_object(  # noqa: PLR0913 - product, object en versie_teller horen bij de handeling.
    factory: sessionmaker[Session],
    actor: Actor,
    soort: Soort,
    product_code: str,
    object_id: int,
    *,
    versie_teller: int,
) -> Gevonden:
    """FR-042, FR-046: koppel een bestaande VM of File Share.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        soort: VM of File Share.
        product_code: Het product.
        object_id: Het object.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        Het gekoppelde object.

    Raises:
        NotFoundError: als het product of object niet bestaat.
        ServiceError: als het object al is gekoppeld.
    """
    require_role(actor, Rol.INVOERDER)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        obj = repo.get_object(session, soort, object_id)
        if obj is None:
            raise NotFoundError(f"Deze {soort.label} bestaat niet.")
        naam = soort.naam(obj)
        if repo.is_linked(session, soort, product.id, object_id):
            raise ServiceError(f"{naam} is al gekoppeld aan {product.product_code}.")
        repo.add_link(session, soort, product.id, object_id, actor.gebruiker_id)
        doel = link_doel(soort, naam, object_id, product)
        audit = AuditWriter(session, actor)
        audit.record(AuditActie.AANMAKEN, doel, nieuwe_waarde=naam)
        if isinstance(obj, Vm):
            context = VmContext.load(session)
            recompute_vms(context, audit, product, [obj])
            recompute_infrastructure(InfraContext.load(context), audit, [product])
        touch_products(session, [product], actor.gebruiker_id)
        return _found(session, soort, [obj])[0]


def unlink_preview(
    factory: sessionmaker[Session], actor: Actor, soort: Soort, product_code: str, object_id: int
) -> UnlinkPreview:
    """FR-042: laat zien wat ontkoppelen doet, vóór de bevestiging.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        soort: VM of File Share.
        product_code: Het product.
        object_id: Het object.

    Returns:
        De gegevens voor de bevestigingspagina.
    """
    require_role(actor, Rol.INVOERDER)
    with factory() as session:
        product = find_product(session, product_code)
        obj = linked_object(session, soort, product, object_id)
        plan = release_plans(session, soort, product, [obj])[0]
        blokkades = _blockades(session, product, obj, plan)
        return UnlinkPreview(product.product_code, product.versie_teller, plan, blokkades)


def unlink_object(  # noqa: PLR0913 - bevestiging en versie_teller horen bij de handeling.
    factory: sessionmaker[Session],
    actor: Actor,
    soort: Soort,
    product_code: str,
    object_id: int,
    *,
    versie_teller: int,
    verwijderen_bevestigd: bool,
) -> ReleasePlan:
    """FR-042: ontkoppel; verwijder het object alleen als niemand het nog gebruikt.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        soort: VM of File Share.
        product_code: Het product.
        object_id: Het object.
        versie_teller: De stand van het product op het scherm (NFR-021).
        verwijderen_bevestigd: True als de gebruiker het verwijderen van het object bevestigde.

    Returns:
        Wat er is gebeurd.

    Raises:
        ServiceError: als er nog een database op de VM staat.
        ConfirmationError: als het object zou verdwijnen zonder bevestiging.
    """
    require_role(actor, Rol.INVOERDER)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        obj = linked_object(session, soort, product, object_id)
        plan = release_plans(session, soort, product, [obj])[0]
        blokkades = _blockades(session, product, obj, plan)
        if blokkades:
            raise ServiceError(" ".join(blokkades))
        if plan.verdwijnt and not verwijderen_bevestigd:
            raise ConfirmationError(
                f"Geen ander product gebruikt {plan.naam}; bevestig dat de {soort.label} "
                "wordt verwijderd."
            )
        audit = AuditWriter(session, actor)
        audit.record(
            AuditActie.VERWIJDEREN,
            link_doel(soort, plan.naam, object_id, product),
            oude_waarde=plan.naam,
        )
        if plan.verdwijnt:
            object_doel = AuditDoel(
                soort.entiteit, object_id, plan.naam, product.id, product.product_code
            )
            audit.record(AuditActie.VERWIJDEREN, object_doel, oude_waarde=plan.naam)
        release_object(VmContext.load(session), audit, soort, product, obj)
        touch_products(session, [product], actor.gebruiker_id)
        return plan
