"""Gedeelde objecten (VM, File Share) en hun koppelingen met producten (FR-042, FR-046, A-06)."""

from collections import defaultdict
from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from isk.persistence.models import FileShare, Product, ProductFileShare, ProductVm, Vm
from isk.persistence.repositories.veldstatus import delete_fields

type GedeeldObject = Vm | FileShare
type Koppeling = ProductVm | ProductFileShare


@dataclass(frozen=True)
class Soort:
    """Een soort gedeeld object: tabel, koppeltabel en naamkolom.

    Attributes:
        entiteit: Tabelnaam, ook het entiteittype in veldstatus en audit.
        label: Naam voor weergave, enkelvoud.
        meervoud: Naam voor weergave, meervoud.
        model: Het ORM-model.
        koppeling: Het ORM-model van de koppeltabel; de tabelnaam is het entiteittype.
    """

    entiteit: str
    label: str
    meervoud: str
    model: type[Vm] | type[FileShare]
    koppeling: type[ProductVm] | type[ProductFileShare]

    @property
    def naam_kolom(self) -> Any:
        """De kolom met de unieke naam."""
        return Vm.server_naam if self.model is Vm else FileShare.file_share

    @property
    def object_kolom(self) -> Any:
        """De kolom van de koppeltabel die naar het object verwijst."""
        return ProductVm.vm_id if self.model is Vm else ProductFileShare.file_share_id

    def naam(self, obj: GedeeldObject) -> str:
        """Geef de leesbare naam van een object.

        Args:
            obj: De VM of File Share.

        Returns:
            Server_naam of File_Share.
        """
        return obj.server_naam if isinstance(obj, Vm) else obj.file_share


VM = Soort("vm", "VM", "VM's", Vm, ProductVm)
FILE_SHARE = Soort("file_share", "File Share", "File Shares", FileShare, ProductFileShare)
SOORTEN = (VM, FILE_SHARE)


def linked_objects(session: Session, soort: Soort, product_id: int) -> list[Any]:
    """Geef de aan een product gekoppelde objecten, op naam.

    Args:
        session: Open sessie.
        soort: VM of File Share.
        product_id: Het product.

    Returns:
        De objecten.
    """
    return list(
        session.scalars(
            select(soort.model)
            .join(soort.koppeling, soort.object_kolom == soort.model.id)
            .where(soort.koppeling.product_id == product_id)
            .order_by(soort.naam_kolom)
        )
    )


def linked_vms(session: Session, product_ids: Collection[int]) -> dict[int, list[Vm]]:
    """Geef de VM's van veel producten in één query (NFR-001).

    Args:
        session: Open sessie.
        product_ids: De producten.

    Returns:
        De VM's per product-ID, op Server_naam.
    """
    rijen = session.execute(
        select(ProductVm.product_id, Vm)
        .join(Vm, Vm.id == ProductVm.vm_id)
        .where(ProductVm.product_id.in_(product_ids))
        .order_by(Vm.server_naam)
    )
    resultaat: dict[int, list[Vm]] = defaultdict(list)
    for product_id, vm in rijen:
        resultaat[product_id].append(vm)
    return resultaat


def linked_products(
    session: Session, soort: Soort, object_ids: Collection[int]
) -> dict[int, list[Product]]:
    """Geef per object de gekoppelde producten, het langst gekoppelde eerst (FR-103).

    Args:
        session: Open sessie.
        soort: VM of File Share.
        object_ids: De objecten.

    Returns:
        De producten per object-ID.
    """
    rijen = session.execute(
        select(soort.object_kolom, Product)
        .join(Product, Product.id == soort.koppeling.product_id)
        .where(soort.object_kolom.in_(object_ids))
        .order_by(soort.koppeling.gekoppeld_op, Product.id)
    )
    resultaat: dict[int, list[Product]] = defaultdict(list)
    for object_id, product in rijen:
        resultaat[object_id].append(product)
    return resultaat


def get_object(session: Session, soort: Soort, object_id: int) -> GedeeldObject | None:
    """Geef een object op ID.

    Args:
        session: Open sessie.
        soort: VM of File Share.
        object_id: Het object.

    Returns:
        Het object, of None.
    """
    model: Any = soort.model
    gevonden: GedeeldObject | None = session.get(model, object_id)
    return gevonden


def find_by_name(session: Session, soort: Soort, naam: str) -> GedeeldObject | None:
    """Zoek een object op zijn unieke naam (File_Share: hoofdletterongevoelig, §6.3.5).

    Args:
        session: Open sessie.
        soort: VM of File Share.
        naam: De naam.

    Returns:
        Het object, of None.
    """
    statement: Any = select(soort.model).where(soort.naam_kolom == naam)
    gevonden: GedeeldObject | None = session.scalars(statement).one_or_none()
    return gevonden


def search_unlinked(
    session: Session, soort: Soort, product_id: int, zoekterm: str, limiet: int
) -> list[Any]:
    """FR-042: zoek objecten van andere producten op (een deel van) de naam.

    Args:
        session: Open sessie.
        soort: VM of File Share.
        product_id: Het product; al gekoppelde objecten vallen af.
        zoekterm: Deel van de naam.
        limiet: Maximaal aantal resultaten.

    Returns:
        De objecten, op naam.
    """
    eigen = select(soort.object_kolom).where(soort.koppeling.product_id == product_id)
    return list(
        session.scalars(
            select(soort.model)
            .where(
                soort.naam_kolom.icontains(zoekterm, autoescape=True),
                soort.model.id.not_in(eigen),
            )
            .order_by(soort.naam_kolom)
            .limit(limiet)
        )
    )


def is_linked(session: Session, soort: Soort, product_id: int, object_id: int) -> bool:
    """Geef aan of een object aan een product is gekoppeld.

    Args:
        session: Open sessie.
        soort: VM of File Share.
        product_id: Het product.
        object_id: Het object.

    Returns:
        True als de koppeling bestaat.
    """
    return session.get(soort.koppeling, (product_id, object_id)) is not None


def add_link(
    session: Session, soort: Soort, product_id: int, object_id: int, gebruiker_id: int
) -> None:
    """Koppel een object aan een product.

    Args:
        session: Open sessie binnen een transactie.
        soort: VM of File Share.
        product_id: Het product.
        object_id: Het object.
        gebruiker_id: Wie de koppeling maakt.
    """
    koppeling: Koppeling
    if soort.koppeling is ProductVm:
        koppeling = ProductVm(product_id=product_id, vm_id=object_id, gekoppeld_door=gebruiker_id)
    else:
        koppeling = ProductFileShare(
            product_id=product_id, file_share_id=object_id, gekoppeld_door=gebruiker_id
        )
    session.add(koppeling)
    session.flush()


def remove_link(session: Session, soort: Soort, product_id: int, object_id: int) -> None:
    """Verwijder de koppeling tussen een product en een object.

    Args:
        session: Open sessie binnen een transactie.
        soort: VM of File Share.
        product_id: Het product.
        object_id: Het object.
    """
    session.execute(
        delete(soort.koppeling).where(
            soort.koppeling.product_id == product_id, soort.object_kolom == object_id
        )
    )


def delete_object(session: Session, soort: Soort, object_id: int) -> None:
    """Verwijder een object zonder koppelingen, met zijn veldstatussen (§6.4, FR-102).

    Args:
        session: Open sessie binnen een transactie.
        soort: VM of File Share.
        object_id: Het object.
    """
    delete_fields(session, soort.entiteit, object_id)
    session.execute(delete(soort.model).where(soort.model.id == object_id))
