"""File Shares van een product: tonen, toevoegen en wijzigen (FR-046, A-07).

Koppelen en ontkoppelen staan in `isk.services.sharing`, samen met VM's.
"""

from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import AuditActie, Omgeving, Rol
from isk.domain.validation.findings import Bevinding, fout
from isk.persistence.models import FileShare, FileShareOmgeving, Product
from isk.persistence.repositories.sharing import (
    FILE_SHARE,
    add_link,
    find_by_name,
    linked_objects,
    linked_products,
)
from isk.services.aggregate import (
    change_transaction,
    find_product,
    open_for_change,
    touch_products,
)
from isk.services.audit import AuditDoel, AuditWriter
from isk.services.context import Actor, require_role
from isk.services.errors import NotFoundError, ValidationFailedError
from isk.services.sharing import Gevonden, environments, link_doel, linkable_object, linked_object

MAX_FILE_SHARE = 260


@dataclass(frozen=True)
class FileShareInvoer:
    """Invoer van het File Share-formulier."""

    file_share: str = ""
    omgevingen: tuple[str, ...] = ()


@dataclass(frozen=True)
class FileShareRow:
    """Een File Share in het tabblad File Shares (S-03)."""

    id: int
    file_share: str
    omgevingen: tuple[str, ...]
    producten: tuple[str, ...]
    eigenaar: str


@dataclass(frozen=True)
class FileSharePage:
    """Het tabblad File Shares."""

    product_code: str
    productnaam: str
    versie_teller: int
    rijen: tuple[FileShareRow, ...]


def list_file_shares(factory: sessionmaker[Session], product_code: str) -> FileSharePage:
    """S-03, tabblad File Shares.

    Args:
        factory: Sessiefabriek.
        product_code: Het product.

    Returns:
        De pagina.

    Raises:
        NotFoundError: als het product niet bestaat.
    """
    with factory() as session:
        product = find_product(session, product_code)
        shares: list[FileShare] = linked_objects(session, FILE_SHARE, product.id)
        gekoppeld = linked_products(session, FILE_SHARE, [s.id for s in shares])
        rijen = tuple(
            FileShareRow(
                s.id,
                s.file_share,
                environments(s),
                tuple(sorted(p.product_code for p in gekoppeld[s.id])),
                session.get_one(Product, s.eigenaar_product_id).product_code,
            )
            for s in shares
        )
        return FileSharePage(
            product.product_code, product.productnaam, product.versie_teller, rijen
        )


def get_file_share(
    factory: sessionmaker[Session], product_code: str, file_share_id: int
) -> FileShareInvoer:
    """Geef een File Share als formulierinvoer.

    Args:
        factory: Sessiefabriek.
        product_code: Een product dat de File Share gebruikt.
        file_share_id: De File Share.

    Returns:
        De huidige gegevens.

    Raises:
        NotFoundError: als de File Share niet bij het product hoort.
    """
    with factory() as session:
        share = _share(session, find_product(session, product_code), file_share_id)
        return FileShareInvoer(share.file_share, environments(share))


def existing_file_share(
    factory: sessionmaker[Session], product_code: str, naam: str
) -> Gevonden | None:
    """FR-042, FR-046: zoek de File Share van een ander product die al zo heet.

    Args:
        factory: Sessiefabriek.
        product_code: Het product.
        naam: De ingevoerde File_Share.

    Returns:
        De File Share om te koppelen, of None.
    """
    with factory() as session:
        return linkable_object(
            session, FILE_SHARE, find_product(session, product_code), naam.strip()
        )


def _share(session: Session, product: Product, file_share_id: int) -> FileShare:
    share = linked_object(session, FILE_SHARE, product, file_share_id)
    if not isinstance(share, FileShare):  # pragma: no cover - soort levert altijd een FileShare.
        raise NotFoundError("Deze File Share bestaat niet.")
    return share


def _refuse_errors(
    session: Session, naam: str, omgevingen: Collection[str], file_share_id: int | None
) -> None:
    fouten: list[Bevinding] = []
    if not naam:
        fouten.append(fout("FR-046", "File_Share is verplicht.", "file_share"))
    elif len(naam) > MAX_FILE_SHARE:
        melding = f"File_Share is langer dan {MAX_FILE_SHARE} tekens."
        fouten.append(fout("FR-046", melding, "file_share"))
    else:
        bestaand = find_by_name(session, FILE_SHARE, naam)
        if bestaand is not None and bestaand.id != file_share_id:
            fouten.append(fout("FR-046", f"File_Share {naam} bestaat al.", "file_share"))
    if not omgevingen:
        fouten.append(fout("FR-046", "Kies minstens één omgeving.", "omgeving"))
    elif set(omgevingen) - {o.value for o in Omgeving}:
        fouten.append(fout("FR-046", "Onbekende omgeving.", "omgeving"))
    if fouten:
        raise ValidationFailedError(fouten)


def _set_environments(share: FileShare, gekozen: Collection[str]) -> None:
    share.omgevingen = [o for o in share.omgevingen if o.omgeving in gekozen]
    aanwezig = {o.omgeving for o in share.omgevingen}
    share.omgevingen.extend(
        FileShareOmgeving(omgeving=o.value)
        for o in Omgeving
        if o.value in gekozen and o.value not in aanwezig
    )


def _doel(share: FileShare, product: Product) -> AuditDoel:
    return AuditDoel(
        FILE_SHARE.entiteit, share.id, share.file_share, product.id, product.product_code
    )


def add_file_share(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    invoer: FileShareInvoer,
    *,
    versie_teller: int,
) -> str:
    """FR-046: voeg een File Share toe; het product wordt eigenaar (A-06).

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        invoer: De invoer.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De File_Share.

    Raises:
        ValidationFailedError: bij een lege of dubbele naam of zonder omgeving.
        ConflictError: als het product intussen is gewijzigd.
    """
    require_role(actor, Rol.INVOERDER)
    naam = invoer.file_share.strip()
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        _refuse_errors(session, naam, invoer.omgevingen, None)
        share = FileShare(
            file_share=naam, eigenaar_product_id=product.id, gewijzigd_door=actor.gebruiker_id
        )
        _set_environments(share, invoer.omgevingen)
        session.add(share)
        session.flush()
        add_link(session, FILE_SHARE, product.id, share.id, actor.gebruiker_id)
        audit = AuditWriter(session, actor)
        audit.record(AuditActie.AANMAKEN, _doel(share, product), nieuwe_waarde=naam)
        audit.record(
            AuditActie.WIJZIGEN,
            _doel(share, product),
            veld="omgeving",
            nieuwe_waarde=", ".join(environments(share)),
        )
        doel = link_doel(FILE_SHARE, naam, share.id, product)
        audit.record(AuditActie.AANMAKEN, doel, nieuwe_waarde=naam)
        touch_products(session, [product], actor.gebruiker_id)
        return naam


def update_file_share(  # noqa: PLR0913 - File Share, invoer en versie_teller horen bij elkaar.
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    file_share_id: int,
    invoer: FileShareInvoer,
    *,
    versie_teller: int,
) -> str:
    """FR-046: wijzig naam of omgevingen; dat geldt voor alle gekoppelde producten (A-07).

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Een product dat de File Share gebruikt.
        file_share_id: De File Share.
        invoer: De invoer.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De File_Share.

    Raises:
        NotFoundError: als de File Share niet bij het product hoort.
        ValidationFailedError: bij een lege of dubbele naam of zonder omgeving.
        ConflictError: als het product intussen is gewijzigd.
    """
    require_role(actor, Rol.INVOERDER)
    naam = invoer.file_share.strip()
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        share = _share(session, product, file_share_id)
        _refuse_errors(session, naam, invoer.omgevingen, file_share_id)
        oud = {"file_share": share.file_share, "omgeving": ", ".join(environments(share))}
        share.file_share = naam
        _set_environments(share, invoer.omgevingen)
        nieuw = {"file_share": naam, "omgeving": ", ".join(environments(share))}
        if oud == nieuw:
            return naam
        share.gewijzigd_door = actor.gebruiker_id
        session.flush()
        audit = AuditWriter(session, actor)
        for veld, waarde in nieuw.items():
            if waarde != oud[veld]:
                audit.record(
                    AuditActie.WIJZIGEN,
                    _doel(share, product),
                    veld=veld,
                    oude_waarde=oud[veld],
                    nieuwe_waarde=waarde,
                )
        producten = linked_products(session, FILE_SHARE, [share.id])[share.id]
        touch_products(session, producten, actor.gebruiker_id)
        return naam
