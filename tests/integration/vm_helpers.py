"""Hulpfuncties voor de tests van VM's en File Shares."""

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import Omgeving
from isk.persistence.models import AuditLog, FileShare, Vm
from isk.services.context import Actor
from isk.services.file_shares import FileShareInvoer, add_file_share
from isk.services.products import ProductInvoer, create_product, get_product
from isk.services.sharing import FILE_SHARE_SOORT, VM_SOORT, link_object
from isk.services.vms import VmInvoer, VmRow, add_vm, list_vms

type Fabriek = sessionmaker[Session]

ADA = ProductInvoer("Test ADA", "tstada", "ALGEMEEN", "10000083")
DEL = ProductInvoer("Test gedeeld", "tstdel", "ALGEMEEN", "10000083")
UZI = ProductInvoer("Test UZI", "tstuzi", "UZI", "10000111")
SHARE = "\\\\test-fs01\\gedeeld"


def teller(factory: Fabriek, code: str) -> int:
    return get_product(factory, code).product.versie_teller


def maak(factory: Fabriek, actor: Actor, *producten: ProductInvoer) -> None:
    for product in producten:
        create_product(factory, actor, product)


def vm(factory: Fabriek, actor: Actor, code: str, naam: str, **velden: object) -> int:
    """Voeg een VM toe en geef haar ID; verplichte velden zonder afleiding krijgen een waarde."""
    basis = {"beheer": "MANAGED", "os_versie": "22.04" if naam.startswith("LX") else "2022"}
    invoer = VmInvoer(server_naam=naam, **{**basis, **velden})  # type: ignore[arg-type]
    return add_vm(factory, actor, code, invoer, versie_teller=teller(factory, code)).id


def share(factory: Fabriek, actor: Actor, code: str, naam: str = SHARE) -> int:
    """Voeg een File Share toe en geef zijn ID."""
    invoer = FileShareInvoer(naam, ("O", "P"))
    add_file_share(factory, actor, code, invoer, versie_teller=teller(factory, code))
    with factory() as session:
        return session.scalars(select(FileShare.id).filter_by(file_share=naam)).one()


def deel_vm(factory: Fabriek, actor: Actor, code: str, vm_id: int) -> None:
    link_object(factory, actor, VM_SOORT, code, vm_id, versie_teller=teller(factory, code))


def deel_share(factory: Fabriek, actor: Actor, code: str, share_id: int) -> None:
    link_object(
        factory, actor, FILE_SHARE_SOORT, code, share_id, versie_teller=teller(factory, code)
    )


def rij(factory: Fabriek, code: str, omgeving: str, naam: str) -> VmRow:
    rijen = list_vms(factory, code, Omgeving(omgeving)).rijen
    return next(r for r in rijen if r.state.naam == naam)


def vm_namen(factory: Fabriek) -> set[str]:
    with factory() as session:
        return set(session.scalars(select(Vm.server_naam)))


def audit(factory: Fabriek, entiteit: str) -> list[AuditLog]:
    with factory() as session:
        return list(
            session.scalars(
                select(AuditLog).filter_by(entiteit_type=entiteit).order_by(AuditLog.id)
            )
        )
