"""VM's van een product: tonen, toevoegen, wijzigen en terugzetten (FR-020 t/m FR-028, FR-040+).

Het formulier wordt bij elke relevante keuze opnieuw opgebouwd met `vm_form`: het voorstel
(DR-005), de afgeleide waarden en de versies bij het OS komen dan uit dezelfde regels als bij
het opslaan (FR-023, FR-056).
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import AuditActie, Niveau, Omgeving, Rol, VeldStatusCode
from isk.domain.conventions.server_name import normalize_server_name
from isk.domain.derivation.vm import (
    ServerNameProposal,
    platform_for_os,
    propose_server_name,
)
from isk.domain.overrides import Veld
from isk.domain.validation.findings import Bevinding, can_save, fout
from isk.domain.vm_state import (
    VM_AFGELEID,
    Eigenaar,
    VmState,
    current_choices,
    derive_vm,
    resolve_server_naam,
    settle_name_choices,
    vm_waits_for,
)
from isk.persistence.models import Product, Vm
from isk.persistence.repositories.sharing import (
    VM,
    add_link,
    find_by_name,
    linked_objects,
    linked_products,
)
from isk.persistence.repositories.vm import RefItem, VmRefs, load_vm_states
from isk.services.aggregate import (
    change_transaction,
    find_product,
    open_for_change,
    touch_products,
)
from isk.services.audit import AuditWriter
from isk.services.choices import Keuze, item_label, to_choices
from isk.services.context import Actor, require_role
from isk.services.errors import NotFoundError, ServiceError, ValidationFailedError
from isk.services.sharing import link_doel, linked_object
from isk.services.vm_aggregate import VmContext, store_vm, vm_findings

MAX_LENGTE = {"server_naam": 30, "vlan": 100, "ad_domain": 10}
"""Kolomlengtes uit §6.3.4."""
VELDNAMEN = {**VM_AFGELEID, "server_naam": "Server_naam", "vlan": "VLAN", "beheer": "Beheer"}
AFLEIDBARE_VELDEN = VM_AFGELEID
"""Velden met de keuze automatisch of handmatig, voor het formulier (FR-024)."""
KEUZEVELDEN = ("omgeving", "tier", "os", "tier_block_storage", "tenant", "beheer")
"""Velden waarvan de handmatige waarde uit een referentielijst komt."""


@dataclass(frozen=True)
class VmInvoer:
    """Invoer van het VM-formulier; bij afleidbare velden betekent None "automatisch".

    Attributes:
        server_naam: De naam.
        alias: Keuze voor het voorstel (rol, RD-06).
        gekozen_omgeving: Omgeving van het tabblad; geldt zolang de gebruiker geen omgeving
            kiest en de naam er geen oplevert (DR-007).
        keuzes: Handmatige waarde per veld uit `VM_AFGELEID`.
        beheer: Beheer (Q-10: geen standaardwaarde).
        os_versie: OS_versie.
        vlan: VLAN.
    """

    server_naam: str = ""
    alias: str | None = None
    gekozen_omgeving: str = Omgeving.O.value
    keuzes: Mapping[str, str | None] | None = None
    beheer: str | None = None
    os_versie: str | None = None
    vlan: str | None = None

    def keuze(self, veld: str) -> str | None:
        """Geef de handmatige waarde van een afleidbaar veld.

        Args:
            veld: Het veld.

        Returns:
            De waarde, of None voor automatisch.
        """
        return (self.keuzes or {}).get(veld)


@dataclass(frozen=True)
class VmRow:
    """Een VM in het tabblad VM's (S-03)."""

    id: int
    state: VmState
    labels: Mapping[str, str]
    producten: tuple[str, ...]
    eigenaar: str
    wacht_op: Mapping[str, str]
    bevindingen: tuple[Bevinding, ...]


@dataclass(frozen=True)
class VmPage:
    """Het tabblad VM's van één omgeving."""

    product_code: str
    productnaam: str
    versie_teller: int
    omgeving: Omgeving
    aantallen: Mapping[str, int]
    rijen: tuple[VmRow, ...]


@dataclass(frozen=True)
class VmForm:
    """Alles wat het VM-formulier toont.

    `versies_van` is het label van het OS waarvan de lijst OS_versie de versies toont, of None
    zolang het OS onbekend is.
    """

    product_code: str
    versie_teller: int
    vm_id: int | None
    invoer: VmInvoer
    keuzelijsten: Mapping[str, tuple[Keuze, ...]]
    voorstel: ServerNameProposal
    state: VmState
    labels: Mapping[str, str]
    afgeleid: Mapping[str, str]
    wacht_op: Mapping[str, str]
    bevindingen: tuple[Bevinding, ...]
    producten: tuple[str, ...]
    versies_van: str | None


@dataclass(frozen=True)
class RevertPreview:
    """Gegevens voor de bevestiging van "Terugzetten naar afgeleide waarde" (US-02.04)."""

    naam: str
    veld: str
    veldnaam: str
    huidig: str
    afgeleid: str
    versie_teller: int
    omgeving: str


@dataclass(frozen=True)
class SavedVm:
    """Uitkomst van opslaan."""

    id: int
    server_naam: str
    omgeving: str


def _label(refs: VmRefs, veld: str, code: str | None, ouder: str | None = None) -> str:
    item = refs.find(veld, code, ouder)
    return item_label(item) if item else code or ""


def _labels(refs: VmRefs, state: VmState) -> dict[str, str]:
    velden: dict[str, Veld[str]] = {v: getattr(state, v) for v in VM_AFGELEID}
    return {
        **{naam: _label(refs, naam, veld.waarde) for naam, veld in velden.items()},
        "beheer": _label(refs, "beheer", state.beheer),
        "os_versie": _label(refs, "os_versie", state.os_versie, state.os.waarde),
    }


def list_vms(factory: sessionmaker[Session], product_code: str, omgeving: Omgeving) -> VmPage:
    """S-03, tabblad VM's: de VM's van een product in één omgeving.

    Args:
        factory: Sessiefabriek.
        product_code: Het product.
        omgeving: Het sub-tabblad.

    Returns:
        De pagina.

    Raises:
        NotFoundError: als het product niet bestaat.
    """
    with factory() as session:
        product = find_product(session, product_code)
        context = VmContext.load(session)
        alle: list[Vm] = linked_objects(session, VM, product.id)
        vms = [v for v in alle if v.omgeving == omgeving]
        standen = load_vm_states(session, vms, context.refs)
        bevindingen = vm_findings(context, vms)
        gekoppeld = linked_products(session, VM, standen)
        rijen = tuple(
            VmRow(
                id=vm.id,
                state=standen[vm.id],
                labels=_labels(context.refs, standen[vm.id]),
                producten=tuple(sorted(p.product_code for p in gekoppeld[vm.id])),
                eigenaar=session.get_one(Product, vm.eigenaar_product_id).product_code,
                wacht_op=vm_waits_for(standen[vm.id], context.eigenaar(vm.eigenaar_product_id)),
                bevindingen=bevindingen[vm.id],
            )
            for vm in vms
        )
        return VmPage(
            product.product_code,
            product.productnaam,
            product.versie_teller,
            omgeving,
            {o.value: sum(1 for v in alle if v.omgeving == o) for o in Omgeving},
            rijen,
        )


def _propose(
    context: VmContext, eigenaar: Eigenaar, invoer: VmInvoer, huidig: VmState | None
) -> ServerNameProposal:
    """DR-005: voorstel uit OS en Omgeving: de keuze, anders de naam, anders het tabblad."""
    eigen_naam = huidig.naam if huidig else None
    basis = VmState(server_naam=Veld(waarde=invoer.server_naam))
    tabblad = invoer.gekozen_omgeving
    keuzes = invoer.keuzes or {}
    effectief = derive_vm(basis, keuzes, eigenaar, context.refdata, tabblad=tabblad)
    os = effectief.os.waarde
    platform = platform_for_os(os, context.refdata)
    if os and platform is None:
        melding = f"OS {_label(context.refs, 'os', os)} heeft geen platform (RD-10)"
        return ServerNameProposal(None, melding)
    namen = set(context.session.scalars(select(Vm.server_naam))) - {eigen_naam}
    return propose_server_name(
        platform,
        invoer.alias,
        effectief.omgeving_code,
        eigenaar.kavel,
        bestaande_namen=namen,
        regelset=eigenaar.regelset,
    )


def _choice_errors(refs: VmRefs, invoer: VmInvoer, huidig: VmState | None) -> list[Bevinding]:
    """AR-10: een handmatige waarde is een bestaande, actieve (of al gekozen) referentiewaarde."""
    fouten = []
    for veld in KEUZEVELDEN:
        code = invoer.beheer if veld == "beheer" else invoer.keuze(veld)
        if code is None:
            continue
        item = refs.find(veld, code)
        oud = getattr(huidig, veld) if huidig else None
        oude_code = oud.waarde if isinstance(oud, Veld) else oud
        if item is None or not (item.actief or code == oude_code):
            melding = f"{VELDNAMEN[veld]} {code} bestaat niet of is gedeactiveerd."
            fouten.append(fout("AR-10", melding, veld))
    return fouten


def _text_errors(session: Session, invoer: VmInvoer, vm_id: int | None) -> list[Bevinding]:
    naam = invoer.server_naam
    teksten = {"server_naam": naam, "vlan": invoer.vlan, "ad_domain": invoer.keuze("ad_domain")}
    fouten = [
        fout("AR-10", f"{VELDNAMEN[veld]} is langer dan {MAX_LENGTE[veld]} tekens.", veld)
        for veld, tekst in teksten.items()
        if len(tekst or "") > MAX_LENGTE[veld]
    ]
    if not naam:
        return [*fouten, fout("FR-040", "Server_naam is verplicht.", "server_naam")]
    bestaand = find_by_name(session, VM, naam)
    if bestaand is not None and bestaand.id != vm_id:
        melding = f"Server_naam {naam} bestaat al. Gebruik 'Bestaande VM koppelen' om te delen."
        fouten.append(fout("FR-040", melding, "server_naam"))
    return fouten


def _os_version_errors(
    refs: VmRefs, invoer: VmInvoer, state: VmState, huidig: VmState | None
) -> list[Bevinding]:
    if invoer.os_versie is None:
        return []
    item = refs.find("os_versie", invoer.os_versie, state.os.waarde)
    if item is None:
        melding = f"OS_versie {invoer.os_versie} bestaat niet."
        return [fout("AR-10", melding, "os_versie")]
    if not item.actief and (huidig is None or huidig.os_versie != invoer.os_versie):
        return [fout("AR-10", f"OS_versie {item.label} is gedeactiveerd.", "os_versie")]
    return []


def _settled(
    context: VmContext, eigenaar: Eigenaar, invoer: VmInvoer, huidig: VmState | None
) -> VmInvoer:
    keuzes = settle_name_choices(
        huidig, invoer.server_naam, invoer.keuzes or {}, eigenaar.regelset, context.refdata
    )
    return replace(invoer, keuzes=keuzes)


def _derive(
    context: VmContext, eigenaar: Eigenaar, invoer: VmInvoer, huidig: VmState | None
) -> tuple[VmState, ServerNameProposal]:
    basis = huidig or VmState()
    voorstel = _propose(context, eigenaar, invoer, huidig)
    met_invoer = replace(
        basis,
        server_naam=resolve_server_naam(
            basis.server_naam, invoer.server_naam, voorstel.server_naam
        ),
        beheer=invoer.beheer,
        os_versie=invoer.os_versie,
        vlan=invoer.vlan,
    )
    tabblad = huidig.omgeving.waarde if huidig else invoer.gekozen_omgeving
    keuzes = invoer.keuzes or {}
    state = derive_vm(met_invoer, keuzes, eigenaar, context.refdata, tabblad=tabblad)
    return state, voorstel


def _checked_state(
    context: VmContext,
    eigenaar: Eigenaar,
    invoer: VmInvoer,
    huidig: VmState | None,
    vm_id: int | None,
) -> VmState:
    """Leid af en controleer; Fouten weigeren het opslaan (FR-060)."""
    fouten = [
        *_choice_errors(context.refs, invoer, huidig),
        *_text_errors(context.session, invoer, vm_id),
    ]
    if fouten:
        # Eerst formeel geldige invoer (AR-10); daarna pas de regels.
        raise ValidationFailedError(fouten)
    invoer = _settled(context, eigenaar, invoer, huidig)
    state, _ = _derive(context, eigenaar, invoer, huidig)
    fouten = [
        *_os_version_errors(context.refs, invoer, state, huidig),
        *(b for b in context.check(state, eigenaar) if b.niveau is Niveau.FOUT),
    ]
    if state.tier_block_storage.waarde is None:
        melding = "Tier_block_storage heeft geen standaardwaarde; kies een waarde."
        fouten.append(fout("DR-010", melding, "tier_block_storage"))
    if not can_save(fouten):
        raise ValidationFailedError(fouten)
    return state


def _normalize(invoer: VmInvoer) -> VmInvoer:
    omgevingen = {o.value for o in Omgeving}
    return replace(
        invoer,
        server_naam=normalize_server_name(invoer.server_naam),
        vlan=(invoer.vlan or "").strip() or None,
        gekozen_omgeving=(
            invoer.gekozen_omgeving if invoer.gekozen_omgeving in omgevingen else Omgeving.O.value
        ),
    )


def _invoer_from(state: VmState) -> VmInvoer:
    return VmInvoer(
        server_naam=state.naam,
        alias=state.alias,
        gekozen_omgeving=state.omgeving.waarde or Omgeving.O.value,
        keuzes=current_choices(state),
        beheer=state.beheer,
        os_versie=state.os_versie,
        vlan=state.vlan,
    )


def _os_versions(refs: VmRefs, os: str | None, huidig: VmState | None) -> list[RefItem]:
    """FR-056: alleen de versies van het OS (besluit 1.6).

    Een al opgeslagen versie van een ander OS blijft zichtbaar; anders zou een andere wijziging
    haar ongemerkt wissen. Is het OS onbekend, dan staan alle versies er, met hun OS erbij.
    """
    alle = refs.items("os_versie")
    eigen = [i for i in alle if i.ouder == os]
    if os is None:
        overig = list(alle)
    elif huidig and huidig.os_versie not in {i.code for i in eigen}:
        opgeslagen = refs.find("os_versie", huidig.os_versie, huidig.os.waarde)
        overig = [opgeslagen] if opgeslagen else []
    else:
        overig = []
    return eigen + [replace(i, label=f"{i.label} ({_label(refs, 'os', i.ouder)})") for i in overig]


def _choice_lists(
    context: VmContext, os: str | None, huidig: VmState | None
) -> dict[str, tuple[Keuze, ...]]:
    refs = context.refs

    def huidige_code(veld: str) -> str | None:
        waarde = getattr(huidig, veld) if huidig else None
        return waarde.waarde if isinstance(waarde, Veld) else waarde

    lijsten = {
        veld: to_choices(refs.items(veld), huidige_code(veld)) for veld in (*KEUZEVELDEN, "alias")
    }
    versies = _os_versions(refs, os, huidig)
    return {
        **lijsten,
        "os_versie": to_choices(versies, huidige_code("os_versie")),
    }


def vm_form(  # noqa: PLR0913 - invoer, VM en "overnemen" bepalen samen het formulier.
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    invoer: VmInvoer | None,
    vm_id: int | None = None,
    *,
    overnemen: bool = False,
) -> VmForm:
    """Bouw het VM-formulier op: voorstel, afgeleide waarden, keuzelijsten en bevindingen.

    Er wordt niets opgeslagen. Afgeleide waarden worden getoond voor de ingevoerde naam, of voor
    het voorstel zolang er nog geen naam is.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        invoer: De invoer tot nu toe, of None voor de opgeslagen VM.
        vm_id: De VM bij wijzigen, of None bij toevoegen.
        overnemen: True als de gebruiker het voorstel overneemt (FR-023).

    Returns:
        Het formulier.

    Raises:
        NotFoundError: als het product of de VM niet bestaat.
    """
    require_role(actor, Rol.INVOERDER)
    with factory() as session:
        product = find_product(session, product_code)
        context = VmContext.load(session)
        vm, huidig, eigenaar = _current(context, product, vm_id)
        invoer = _normalize(invoer or (_invoer_from(huidig) if huidig else VmInvoer()))
        ongeldig = {b.veld for b in _choice_errors(context.refs, invoer, huidig)}
        keuzes = {v: None if v in ongeldig else k for v, k in (invoer.keuzes or {}).items()}
        invoer = replace(invoer, keuzes=keuzes)
        voorstel = _propose(context, eigenaar, invoer, huidig)
        if overnemen and voorstel.server_naam:
            invoer = replace(invoer, server_naam=voorstel.server_naam)
        if invoer.server_naam:
            invoer = _settled(context, eigenaar, invoer, huidig)
        met_naam = replace(invoer, server_naam=invoer.server_naam or voorstel.server_naam or "")
        state, _ = _derive(context, eigenaar, met_naam, huidig)
        keuzelijsten = _choice_lists(context, state.os.waarde, huidig)
        if invoer.os_versie not in {k.code for k in keuzelijsten["os_versie"]}:
            # De eerder gekozen versie past niet meer bij het OS: opnieuw kiezen.
            invoer, state = replace(invoer, os_versie=None), replace(state, os_versie=None)
        gekoppeld = linked_products(session, VM, [vm.id]) if vm else {}
        afgeleid = {
            v: _label(context.refs, v, getattr(state, v).afgeleide_waarde) for v in VM_AFGELEID
        }
        if not afgeleid["omgeving"]:  # DR-007: dan geldt de omgeving van het tabblad.
            afgeleid["omgeving"] = _label(context.refs, "omgeving", invoer.gekozen_omgeving)
        return VmForm(
            product_code=product.product_code,
            versie_teller=product.versie_teller,
            vm_id=vm_id,
            invoer=invoer,
            keuzelijsten=keuzelijsten,
            voorstel=voorstel,
            state=state,
            labels=_labels(context.refs, state),
            afgeleid=afgeleid,
            wacht_op=vm_waits_for(state, eigenaar) if met_naam.server_naam else {},
            bevindingen=_name_findings(context, state, eigenaar) if invoer.server_naam else (),
            producten=tuple(p.product_code for ps in gekoppeld.values() for p in ps),
            versies_van=_label(context.refs, "os", state.os.waarde) or None,
        )


def _name_findings(context: VmContext, state: VmState, eigenaar: Eigenaar) -> tuple[Bevinding, ...]:
    # Tijdens het invullen is "ontbreekt" (VR-016) nog geen nuttige melding.
    return tuple(b for b in context.check(state, eigenaar) if b.regel != "VR-016")


def _current(
    context: VmContext, product: Product, vm_id: int | None
) -> tuple[Vm | None, VmState | None, Eigenaar]:
    """Laad de VM (of niets bij toevoegen) met haar eigenaar-product (A-06)."""
    if vm_id is None:
        return None, None, context.eigenaar(product.id)
    vm = linked_object(context.session, VM, product, vm_id)
    if not isinstance(vm, Vm):  # pragma: no cover - soort VM levert altijd een Vm.
        raise NotFoundError("Deze VM bestaat niet.")
    state = load_vm_states(context.session, [vm], context.refs)[vm.id]
    return vm, state, context.eigenaar(vm.eigenaar_product_id)


def add_vm(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    invoer: VmInvoer,
    *,
    versie_teller: int,
) -> SavedVm:
    """FR-040, FR-041: voeg een VM toe; het product wordt eigenaar (A-06).

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        invoer: De invoer.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De opgeslagen VM.

    Raises:
        ValidationFailedError: bij bevindingen van niveau Fout.
        ConflictError: als het product intussen is gewijzigd.
    """
    require_role(actor, Rol.INVOERDER)
    invoer = _normalize(invoer)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        context = VmContext.load(session)
        state = _checked_state(context, context.eigenaar(product.id), invoer, None, None)
        vm = Vm(eigenaar_product_id=product.id)
        audit = AuditWriter(session, actor)
        store_vm(context, audit, vm, doel_product=product, oud=None, nieuw=state)
        add_link(session, VM, product.id, vm.id, actor.gebruiker_id)
        doel = link_doel(VM, vm.server_naam, vm.id, product)
        audit.record(AuditActie.AANMAKEN, doel, nieuwe_waarde=vm.server_naam)
        touch_products(session, [product], actor.gebruiker_id)
        return SavedVm(vm.id, vm.server_naam, vm.omgeving)


def _save_existing(
    context: VmContext,
    audit: AuditWriter,
    product: Product,
    vm: Vm,
    standen: tuple[VmState, VmState],
) -> None:
    oud, nieuw = standen
    if oud == nieuw:
        return
    voor, na = current_choices(oud), current_choices(nieuw)
    gekozen = {v for v in VM_AFGELEID if voor[v] != na[v]}
    store_vm(context, audit, vm, doel_product=product, oud=oud, nieuw=nieuw, gekozen=gekozen)
    producten = linked_products(context.session, VM, [vm.id])[vm.id]
    touch_products(context.session, producten, audit.actor.gebruiker_id)


def update_vm(  # noqa: PLR0913 - VM, invoer en versie_teller horen bij de handeling.
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    vm_id: int,
    invoer: VmInvoer,
    *,
    versie_teller: int,
) -> SavedVm:
    """FR-024, FR-028: wijzig een VM; de afleidingen volgen het eigenaar-product.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Een product dat de VM gebruikt.
        vm_id: De VM.
        invoer: De invoer.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De opgeslagen VM.

    Raises:
        NotFoundError: als de VM niet bij het product hoort.
        ValidationFailedError: bij bevindingen van niveau Fout.
        ConflictError: als het product intussen is gewijzigd.
    """
    require_role(actor, Rol.INVOERDER)
    invoer = _normalize(invoer)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        context = VmContext.load(session)
        vm, oud, eigenaar = _current(context, product, vm_id)
        assert vm is not None and oud is not None
        nieuw = _checked_state(context, eigenaar, invoer, oud, vm_id)
        _save_existing(context, AuditWriter(session, actor), product, vm, (oud, nieuw))
        return SavedVm(vm.id, vm.server_naam, vm.omgeving)


def _reverted(context: VmContext, eigenaar: Eigenaar, oud: VmState, veld: str) -> VmState:
    """AR-4: de stand na terugzetten van één veld, met de actuele afgeleide waarde (FR-027)."""
    if veld not in VM_AFGELEID:
        raise NotFoundError("Dit veld heeft geen afgeleide waarde.")
    keuzes = {**current_choices(oud), veld: None}
    tabblad = oud.omgeving.waarde
    return derive_vm(oud, keuzes, eigenaar, context.refdata, tabblad=tabblad)


def _check_revertable(oud: VmState, nieuw: VmState, veld: str) -> None:
    if getattr(oud, veld).status is VeldStatusCode.AUTOMATISCH:
        raise ServiceError(f"{VM_AFGELEID[veld]} is al automatisch.")
    if getattr(nieuw, veld).status is not VeldStatusCode.AUTOMATISCH:
        raise ServiceError(
            f"{VM_AFGELEID[veld]} is niet uit Server_naam af te leiden; de waarde blijft staan."
        )


def revert_preview(
    factory: sessionmaker[Session], actor: Actor, product_code: str, vm_id: int, veld: str
) -> RevertPreview:
    """US-02.04: toon de huidige en de afgeleide waarde vóór het terugzetten.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Een product dat de VM gebruikt.
        vm_id: De VM.
        veld: Het overschreven veld.

    Returns:
        De gegevens voor de bevestiging.

    Raises:
        NotFoundError: bij een onbekende VM of een veld zonder afleiding.
        ServiceError: als er niets terug te zetten is.
    """
    require_role(actor, Rol.INVOERDER)
    with factory() as session:
        product = find_product(session, product_code)
        context = VmContext.load(session)
        vm, oud, eigenaar = _current(context, product, vm_id)
        assert vm is not None and oud is not None
        nieuw = _reverted(context, eigenaar, oud, veld)
        _check_revertable(oud, nieuw, veld)
        return RevertPreview(
            naam=vm.server_naam,
            veld=veld,
            veldnaam=VM_AFGELEID[veld],
            huidig=_labels(context.refs, oud)[veld],
            afgeleid=_labels(context.refs, nieuw)[veld],
            versie_teller=product.versie_teller,
            omgeving=vm.omgeving,
        )


def revert_vm_field(  # noqa: PLR0913 - VM, veld en versie_teller horen bij de handeling.
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    vm_id: int,
    veld: str,
    *,
    versie_teller: int,
) -> SavedVm:
    """FR-027, AR-4: zet een overschreven veld terug naar de actuele afgeleide waarde.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Een product dat de VM gebruikt.
        vm_id: De VM.
        veld: Het overschreven veld.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De opgeslagen VM.

    Raises:
        NotFoundError: bij een onbekende VM of een veld zonder afleiding.
        ServiceError: als er niets terug te zetten is.
        ConflictError: als het product intussen is gewijzigd.
    """
    require_role(actor, Rol.INVOERDER)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        context = VmContext.load(session)
        vm, oud, eigenaar = _current(context, product, vm_id)
        assert vm is not None and oud is not None
        nieuw = _reverted(context, eigenaar, oud, veld)
        _check_revertable(oud, nieuw, veld)
        _save_existing(context, AuditWriter(session, actor), product, vm, (oud, nieuw))
        return SavedVm(vm.id, vm.server_naam, vm.omgeving)
