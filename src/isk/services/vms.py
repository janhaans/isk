"""VM's van een product: tonen, toevoegen, wijzigen en terugzetten (FR-020 t/m FR-028, FR-040+).

Het formulier wordt bij elke relevante keuze opnieuw opgebouwd met `vm_form`: Server_naam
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
    ServerNameDerivation,
    derive_alias,
    derive_alias_from_tier,
    derive_server_naam,
    derive_volgnummer,
    normalize_volgnummer,
    platform_for_os,
)
from isk.domain.overrides import Veld
from isk.domain.validation.findings import Bevinding, can_save, fout
from isk.domain.validation.rules import refuse_missing, refuse_tier
from isk.domain.vm_state import (
    VM_AFGELEID,
    VmProducten,
    VmState,
    current_choices,
    derive_vm,
    fixed_fields,
    keep_fixed,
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
from isk.services.infra_aggregate import InfraContext, recompute_infrastructure
from isk.services.sharing import Gevonden, existing_object, link_doel, linked_object
from isk.services.tables import TierTable, tables_per_tier
from isk.services.vm_aggregate import VmContext, store_vm, vm_findings

MAX_LENGTE = {"server_naam": 30, "vlan": 100, "ad_domain": 255}
"""Kolomlengtes uit §6.3.4."""
VELDNAMEN = {**VM_AFGELEID, "server_naam": "Server_naam", "vlan": "VLAN", "beheer": "Beheer"}
AFLEIDBARE_VELDEN = VM_AFGELEID
"""Velden met de keuze automatisch of handmatig, voor het formulier (FR-024)."""
NAAMDELEN = {"os": "OS", "tier": "Tier", "volgnummer": "Volgnummer"}
"""Wat de gebruiker invult om een Server_naam samen te stellen (DR-005)."""
KEUZEVELDEN = ("omgeving", "tier", "os", "tier_block_storage", "tenant", "beheer")
"""Velden waarvan de handmatige waarde uit een referentielijst komt."""


@dataclass(frozen=True)
class VmInvoer:
    """Invoer van het VM-formulier; bij afleidbare velden betekent None "automatisch".

    Attributes:
        server_naam: Zelf getypte naam; leeg bij een nieuwe VM betekent samengesteld (DR-005).
        volgnummer: Handmatig volgnummer voor de samengestelde naam (DR-005).
        gewijzigd: Het veld dat de gebruiker het laatst koos, als het formulier zichzelf
            bijwerkt; na een getypte Server_naam volgt de Tier uit die naam (DR-006).
        gekozen_omgeving: Omgeving van het tabblad; geldt zolang de gebruiker geen omgeving
            kiest en de naam er geen oplevert (DR-007).
        keuzes: Handmatige waarde per veld uit `VM_AFGELEID`.
        beheer: Beheer (Q-10: geen standaardwaarde).
        os_versie: OS_versie.
        vlan: VLAN.
    """

    server_naam: str = ""
    volgnummer: str | None = None
    gewijzigd: str | None = None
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

    @property
    def tabellen(self) -> tuple[TierTable[VmRow], ...]:
        """De VM's in een tabel per Tier (S-03, besluit 1.30)."""
        return tables_per_tier(self.rijen, lambda r: (r.state.tier.waarde, r.labels["tier"]))


@dataclass(frozen=True)
class VmForm:
    """Alles wat het VM-formulier toont.

    `naam` is de getypte of anders de samengestelde Server_naam;
    `opbouw` is leeg bij een bestaande VM, want haar naam wijzigt niet vanzelf (DR-005).
    `automatisch` is per veld de waarde die geldt zolang de gebruiker niets anders kiest.
    `ontbreekt` zijn de verplichte velden die nog leeg zijn (FR-063). `vast` zijn de velden van
    een opgeslagen VM die niet meer te wijzigen zijn (FR-040); `terug_te_zetten` die met een
    opgeslagen handmatige waarde (FR-027).
    `bestaand` is de VM die al zo heet: van een ander product, dus te koppelen, of al van dit
    product (FR-042).
    """

    product_code: str
    versie_teller: int
    vm_id: int | None
    invoer: VmInvoer
    keuzelijsten: Mapping[str, tuple[Keuze, ...]]
    opbouw: ServerNameDerivation
    naam: str
    state: VmState
    labels: Mapping[str, str]
    automatisch: Mapping[str, Keuze | None]
    wacht_op: Mapping[str, str]
    ontbreekt: tuple[Bevinding, ...]
    bevindingen: tuple[Bevinding, ...]
    producten: tuple[str, ...]
    vast: frozenset[str]
    terug_te_zetten: frozenset[str]
    bestaand: Gevonden | None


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
        "alias": _label(refs, "alias", state.alias),
        "beheer": _label(refs, "beheer", state.beheer),
        "os_versie": _label(refs, "os_versie", state.os_versie, state.os.waarde),
    }


def _automatic(refs: VmRefs, state: VmState, tabblad: str) -> dict[str, Keuze | None]:
    codes = {v: getattr(state, v).afgeleide_waarde for v in VM_AFGELEID}
    codes["omgeving"] = codes["omgeving"] or tabblad  # DR-007
    return {v: Keuze(code, _label(refs, v, code)) if code else None for v, code in codes.items()}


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
        gekoppeld = context.producten(list(standen))
        rijen = tuple(
            VmRow(
                id=vm.id,
                state=standen[vm.id],
                labels=_labels(context.refs, standen[vm.id]),
                producten=tuple(sorted(gekoppeld[vm.id].codes)),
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


def _compose_name(
    context: VmContext, producten: VmProducten, invoer: VmInvoer, huidig: VmState | None
) -> ServerNameDerivation:
    """DR-005: stel de naam van een nieuwe VM samen uit de effectieve OS en Omgeving."""
    if huidig is not None:
        return ServerNameDerivation()
    basis = VmState(server_naam=Veld(waarde=invoer.server_naam))
    tabblad = invoer.gekozen_omgeving
    keuzes = invoer.keuzes or {}
    effectief = derive_vm(basis, keuzes, producten, context.refdata, tabblad=tabblad)
    os = effectief.os.waarde
    platform = platform_for_os(os, context.refdata)
    if os and platform is None:
        melding = f"OS {_label(context.refs, 'os', os)} heeft geen platform in de referentiedata"
        return ServerNameDerivation(melding=melding)
    tier = invoer.keuze("tier")
    alias = derive_alias_from_tier(tier, context.refdata)
    if tier and alias is None:
        melding = f"Tier {_label(context.refs, 'tier', tier)} heeft geen rol in de referentiedata"
        return ServerNameDerivation(melding=melding)
    cijfers = producten.regelset.server_naam.volgnummer_cijfers
    opbouw = derive_server_naam(
        platform,
        alias,
        effectief.omgeving_code,
        producten.producten[0].kavel,  # een nieuwe VM heeft één product
        normalize_volgnummer(invoer.volgnummer, cijfers),
        bestaande_namen=context.session.scalars(select(Vm.server_naam)),
        regelset=producten.regelset,
    )
    if opbouw.server_naam or opbouw.melding:
        return opbouw
    delen = {"os": os, "tier": tier, "volgnummer": invoer.volgnummer}
    ontbreekt = tuple(veld for veld, waarde in delen.items() if not waarde)
    if not ontbreekt:
        return opbouw
    melding = f"Wacht op: {', '.join(NAAMDELEN[veld] for veld in ontbreekt)}"
    return replace(opbouw, melding=melding, ontbreekt=ontbreekt)


def _name_errors(
    context: VmContext,
    producten: VmProducten,
    invoer: VmInvoer,
    opbouw: ServerNameDerivation,
    vm_id: int | None,
) -> list[Bevinding]:
    """FR-040, DR-005: er is een naam en die is vrij; anders is de VM niet op te slaan."""
    naam = invoer.server_naam
    if not naam and opbouw.bezet:
        vrij = opbouw.vrij_volgnummer
        advies = f"Eerstvolgende vrije nummer: {vrij}." if vrij else "Alle nummers zijn bezet."
        melding = f"Volgnummer is niet vrij: Server_naam {opbouw.server_naam} bestaat al. {advies}"
        return [fout("FR-040", melding, "volgnummer")]
    if naam:
        bestaand = find_by_name(context.session, VM, naam)
        if bestaand is None or bestaand.id == vm_id:
            return []
        return [fout("FR-040", f"Server_naam {naam} bestaat al.", "server_naam")]
    if opbouw.server_naam or opbouw.ontbreekt:
        return []  # wat er ontbreekt, meldt `_missing` per veld
    cijfers = producten.regelset.server_naam.volgnummer_cijfers
    if invoer.volgnummer and normalize_volgnummer(invoer.volgnummer, cijfers) is None:
        melding = f"Volgnummer is een getal van {1:0{cijfers}d} tot en met {10**cijfers - 1}."
        return [fout("DR-005", melding, "volgnummer")]
    uitleg = f" {opbouw.melding}." if opbouw.melding else ""
    return [fout("FR-040", f"Server_naam is verplicht.{uitleg}", "server_naam")]


def _missing(
    invoer: VmInvoer, state: VmState, opbouw: ServerNameDerivation
) -> tuple[Bevinding, ...]:
    """FR-063, besluit 1.15: de verplichte velden die nog leeg zijn."""
    velden: dict[str, object] = {
        "server_naam": True,  # zie `_name_errors`
        "omgeving": state.omgeving.waarde,
        "tier": state.tier.waarde,
        "os": state.os.waarde,
        "beheer": state.beheer,
        "os_versie": state.os_versie,
        "tenant": state.tenant.waarde,
        "ad_domain": state.ad_domain.waarde,
    }
    zonder_nummer = not invoer.server_naam and "volgnummer" in opbouw.ontbreekt
    extra = [("volgnummer", NAAMDELEN["volgnummer"])] if zonder_nummer else []
    return refuse_missing("vm", velden, extra)


def _tier_errors(
    context: VmContext, state: VmState, huidig: VmState | None
) -> tuple[Bevinding, ...]:
    """VR-005: rol en Tier horen bij elkaar; een Tier die al vastligt, geeft alleen een melding."""
    if huidig is not None and "tier" in fixed_fields(huidig):
        return ()
    labels = context.refs.labels().get("tier", {})
    bevinding = refuse_tier(state.alias, state.tier.waarde, context.refdata, labels)
    return (bevinding,) if bevinding else ()


def _with_tier(
    context: VmContext, producten: VmProducten, invoer: VmInvoer, huidig: VmState | None
) -> VmInvoer:
    """DR-006: neem bij een nieuwe VM de Tier over van de rol in een getypte Server_naam."""
    uit_naam = derive_alias(invoer.server_naam, producten.regelset)
    if huidig is not None or (invoer.keuze("tier") and invoer.gewijzigd != "server_naam"):
        return invoer
    rol = context.refdata.serverrollen.get(uit_naam or "")
    if rol is None or rol.tier is None:
        return invoer  # geen bekende rol in de naam: de gebruiker kiest de Tier zelf
    return replace(invoer, keuzes={**(invoer.keuzes or {}), "tier": rol.tier})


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


def _text_errors(invoer: VmInvoer) -> list[Bevinding]:
    teksten = {
        "server_naam": invoer.server_naam,
        "vlan": invoer.vlan,
        "ad_domain": invoer.keuze("ad_domain"),
    }
    return [
        fout("AR-10", f"{VELDNAMEN[veld]} is langer dan {MAX_LENGTE[veld]} tekens.", veld)
        for veld, tekst in teksten.items()
        if len(tekst or "") > MAX_LENGTE[veld]
    ]


def _os_version_errors(
    refs: VmRefs, invoer: VmInvoer, state: VmState, huidig: VmState | None
) -> list[Bevinding]:
    if invoer.os_versie is None or state.os.waarde is None:
        return []
    item = refs.find("os_versie", invoer.os_versie, state.os.waarde)
    if item is None:
        melding = f"OS_versie {invoer.os_versie} bestaat niet."
        return [fout("AR-10", melding, "os_versie")]
    if not item.actief and (huidig is None or huidig.os_versie != invoer.os_versie):
        return [fout("AR-10", f"OS_versie {item.label} is gedeactiveerd.", "os_versie")]
    return []


def _settled(
    context: VmContext, producten: VmProducten, invoer: VmInvoer, huidig: VmState | None
) -> VmInvoer:
    keuzes = settle_name_choices(
        huidig, invoer.server_naam, invoer.keuzes or {}, producten.regelset, context.refdata
    )
    return replace(invoer, keuzes=keuzes)


def _derive(
    context: VmContext,
    producten: VmProducten,
    invoer: VmInvoer,
    huidig: VmState | None,
    samengesteld: str | None,
) -> VmState:
    basis = huidig or VmState()
    met_invoer = replace(
        basis,
        server_naam=resolve_server_naam(basis.server_naam, invoer.server_naam, samengesteld),
        beheer=invoer.beheer,
        os_versie=invoer.os_versie,
        vlan=invoer.vlan,
    )
    tabblad = huidig.omgeving.waarde if huidig else invoer.gekozen_omgeving
    keuzes = invoer.keuzes or {}
    nieuw = derive_vm(met_invoer, keuzes, producten, context.refdata, tabblad=tabblad)
    return keep_fixed(huidig, nieuw) if huidig else nieuw


def _checked_state(
    context: VmContext,
    producten: VmProducten,
    invoer: VmInvoer,
    huidig: VmState | None,
    vm_id: int | None,
) -> VmState:
    """Leid af en controleer; Fouten weigeren het opslaan (FR-060)."""
    # Eerst formeel geldige invoer (AR-10); daarna pas de naam en de regels.
    fouten = [*_choice_errors(context.refs, invoer, huidig), *_text_errors(invoer)]
    if fouten:
        raise ValidationFailedError(fouten)
    invoer = _with_tier(context, producten, invoer, huidig)
    opbouw = _compose_name(context, producten, invoer, huidig)
    state = _form_state(context, producten, invoer, huidig, opbouw)
    fouten = [
        *_name_errors(context, producten, invoer, opbouw, vm_id),
        *_missing(invoer, state, opbouw),
        *_tier_errors(context, state, huidig),
        *_os_version_errors(context.refs, invoer, state, huidig),
        *(b for b in context.check(state, producten) if b.niveau is Niveau.FOUT),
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
        gekozen_omgeving=state.omgeving.waarde or Omgeving.O.value,
        keuzes=current_choices(state),
        beheer=state.beheer,
        os_versie=state.os_versie,
        vlan=state.vlan,
    )


def _with_fixed(invoer: VmInvoer, huidig: VmState | None) -> VmInvoer:
    """FR-040: Server_naam, OS, Omgeving en Tier van een opgeslagen VM blijven wat ze zijn."""
    if huidig is None:
        return invoer
    opgeslagen = current_choices(huidig)
    vast = {veld: opgeslagen[veld] for veld in fixed_fields(huidig)}
    return replace(invoer, server_naam=huidig.naam, keuzes={**(invoer.keuzes or {}), **vast})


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

    lijsten = {veld: to_choices(refs.items(veld), huidige_code(veld)) for veld in KEUZEVELDEN}
    versies = _os_versions(refs, os, huidig)
    return {
        **lijsten,
        "os_versie": to_choices(versies, huidige_code("os_versie")),
    }


def _form_state(
    context: VmContext,
    producten: VmProducten,
    invoer: VmInvoer,
    huidig: VmState | None,
    opbouw: ServerNameDerivation,
) -> VmState:
    """Leid de velden af uit de naam, of alvast uit OS, rol en omgeving zonder volgnummer."""
    naam = invoer.server_naam or opbouw.server_naam or opbouw.voorlopig or ""
    met_naam = _settled(context, producten, replace(invoer, server_naam=naam), huidig)
    return _derive(context, producten, met_naam, huidig, opbouw.server_naam)


def vm_form(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    invoer: VmInvoer | None,
    vm_id: int | None = None,
) -> VmForm:
    """Bouw het VM-formulier op: Server_naam, afgeleide waarden, keuzelijsten en bevindingen.

    Er wordt niets opgeslagen. Afgeleide waarden worden getoond voor de getypte of samengestelde
    naam, en ook al als alleen het volgnummer nog ontbreekt.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        invoer: De invoer tot nu toe, of None voor de opgeslagen VM.
        vm_id: De VM bij wijzigen, of None bij toevoegen.

    Returns:
        Het formulier.

    Raises:
        NotFoundError: als het product of de VM niet bestaat.
    """
    require_role(actor, Rol.INVOERDER)
    with factory() as session:
        product = find_product(session, product_code)
        context = VmContext.load(session)
        vm, huidig, producten = _current(context, product, vm_id)
        invoer = _normalize(invoer or (_invoer_from(huidig) if huidig else VmInvoer()))
        invoer = _with_fixed(invoer, huidig)
        ongeldig = {b.veld for b in _choice_errors(context.refs, invoer, huidig)}
        keuzes = {v: None if v in ongeldig else k for v, k in (invoer.keuzes or {}).items()}
        invoer = replace(invoer, keuzes=keuzes)
        invoer = _with_tier(context, producten, invoer, huidig)
        if invoer.server_naam:
            # Bij een samengestelde naam blijven de keuzes staan: de naam hangt ervan af.
            invoer = _settled(context, producten, invoer, huidig)
            nummer = derive_volgnummer(invoer.server_naam, producten.regelset)
            invoer = replace(invoer, volgnummer=nummer)
        opbouw = _compose_name(context, producten, invoer, huidig)
        naam = invoer.server_naam or opbouw.server_naam or ""
        state = _form_state(context, producten, invoer, huidig, opbouw)
        keuzelijsten = _choice_lists(context, state.os.waarde, huidig)
        if invoer.os_versie not in {k.code for k in keuzelijsten["os_versie"]}:
            # De eerder gekozen versie past niet meer bij het OS: opnieuw kiezen.
            invoer, state = replace(invoer, os_versie=None), replace(state, os_versie=None)
        bestaand = existing_object(session, VM, product, naam) if vm is None else None
        # Een ontbrekende naam is tijdens het invullen nog geen nuttige melding.
        begonnen = naam or (invoer.volgnummer and not opbouw.melding)
        return VmForm(
            product_code=product.product_code,
            versie_teller=product.versie_teller,
            vm_id=vm_id,
            invoer=invoer,
            keuzelijsten=keuzelijsten,
            opbouw=opbouw,
            naam=naam,
            state=state,
            labels=_labels(context.refs, state),
            automatisch=_automatic(context.refs, state, invoer.gekozen_omgeving),
            wacht_op=vm_waits_for(state, producten) if state.naam else {},
            ontbreekt=_missing(invoer, state, opbouw),
            # Bestaat de VM al, dan legt het formulier dat uit in plaats van een fout (FR-042).
            bevindingen=()
            if bestaand
            else (
                *(_name_errors(context, producten, invoer, opbouw, vm_id) if begonnen else ()),
                *(_name_findings(context, state, producten, huidig) if naam else ()),
            ),
            producten=producten.codes,
            vast=fixed_fields(huidig) if huidig else frozenset(),
            terug_te_zetten=_revertable(huidig) if huidig else frozenset(),
            bestaand=bestaand,
        )


def _name_findings(
    context: VmContext, state: VmState, producten: VmProducten, huidig: VmState | None
) -> tuple[Bevinding, ...]:
    fouten = _tier_errors(context, state, huidig)
    # Tijdens het invullen is "ontbreekt" (VR-016) nog geen nuttige melding.
    overslaan = {"VR-016", *(b.regel for b in fouten)}
    rest = (b for b in context.check(state, producten) if b.regel not in overslaan)
    return (*fouten, *rest)


def _revertable(huidig: VmState) -> frozenset[str]:
    """FR-027: de niet vastliggende velden met een handmatige én een afgeleide waarde."""
    velden = {v: getattr(huidig, v) for v in VM_AFGELEID if v not in fixed_fields(huidig)}
    return frozenset(
        naam
        for naam, veld in velden.items()
        if veld.status is VeldStatusCode.OVERSCHREVEN and veld.afgeleide_waarde is not None
    )


def _current(
    context: VmContext, product: Product, vm_id: int | None
) -> tuple[Vm | None, VmState | None, VmProducten]:
    """Laad de VM (of niets bij toevoegen) met de producten die erop draaien (A-06)."""
    if vm_id is None:
        return None, None, context.for_new_vm(product)
    vm = linked_object(context.session, VM, product, vm_id)
    if not isinstance(vm, Vm):  # pragma: no cover - soort VM levert altijd een Vm.
        raise NotFoundError("Deze VM bestaat niet.")
    state = load_vm_states(context.session, [vm], context.refs)[vm.id]
    return vm, state, context.producten([vm.id])[vm.id]


def add_vm(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    invoer: VmInvoer,
    *,
    versie_teller: int,
) -> SavedVm:
    """FR-040, FR-041: voeg een VM toe en koppel haar aan het product.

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
        state = _checked_state(context, context.for_new_vm(product), invoer, None, None)
        vm = Vm()
        audit = AuditWriter(session, actor)
        store_vm(context, audit, vm, doel_product=product, oud=None, nieuw=state)
        add_link(session, VM, product.id, vm.id, actor.gebruiker_id)
        doel = link_doel(VM, vm.server_naam, vm.id, product)
        audit.record(AuditActie.AANMAKEN, doel, nieuwe_waarde=vm.server_naam)
        recompute_infrastructure(InfraContext.load(context), audit, [product])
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
    recompute_infrastructure(InfraContext.load(context), audit, producten)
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
    """FR-024, FR-028: wijzig de gegevens van een VM die niet vastliggen (FR-040).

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
        vm, oud, producten = _current(context, product, vm_id)
        assert vm is not None and oud is not None
        invoer = _with_fixed(invoer, oud)
        nieuw = _checked_state(context, producten, invoer, oud, vm_id)
        _save_existing(context, AuditWriter(session, actor), product, vm, (oud, nieuw))
        return SavedVm(vm.id, vm.server_naam, vm.omgeving)


def _reverted(context: VmContext, producten: VmProducten, oud: VmState, veld: str) -> VmState:
    """AR-4: de stand na terugzetten van één veld, met de actuele afgeleide waarde (FR-027)."""
    if veld not in VM_AFGELEID:
        raise NotFoundError("Dit veld heeft geen afgeleide waarde.")
    if veld in fixed_fields(oud):
        raise ServiceError(f"{VM_AFGELEID[veld]} van een opgeslagen VM ligt vast.")
    keuzes = {**current_choices(oud), veld: None}
    tabblad = oud.omgeving.waarde
    nieuw = derive_vm(oud, keuzes, producten, context.refdata, tabblad=tabblad)
    return keep_fixed(oud, nieuw)


def _check_revertable(oud: VmState, veld: str) -> None:
    if getattr(oud, veld).status is VeldStatusCode.AUTOMATISCH:
        raise ServiceError(f"{VM_AFGELEID[veld]} is al automatisch.")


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
        vm, oud, producten = _current(context, product, vm_id)
        assert vm is not None and oud is not None
        nieuw = _reverted(context, producten, oud, veld)
        _check_revertable(oud, veld)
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
        vm, oud, producten = _current(context, product, vm_id)
        assert vm is not None and oud is not None
        nieuw = _reverted(context, producten, oud, veld)
        _check_revertable(oud, veld)
        _save_existing(context, AuditWriter(session, actor), product, vm, (oud, nieuw))
        return SavedVm(vm.id, vm.server_naam, vm.omgeving)
