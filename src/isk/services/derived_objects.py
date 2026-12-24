"""Loadbalancers, AG's en InnoDB Clusters: tonen, wijzigen, terugzetten en opruimen.

Deze objecten ontstaan en verdwijnen vanzelf (FR-030, FR-047, FR-050); de gebruiker vult er
alleen gegevens aan of overschrijft ze (FR-024). Verwijderen kan alleen als het object volgens de
regels niet meer nodig is, maar is blijven staan door handmatige gegevens (VR-018). Terugzetten
geldt ook voor databases (FR-027).
"""

from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import OMGEVINGEN_AP, DatabaseRol, Omgeving, Rol, VeldStatusCode
from isk.domain.derivation.cluster import derive_cluster_members
from isk.domain.derivation.loadbalancer import derive_server_pool
from isk.domain.infra_state import (
    AfgeleidObject,
    AvailabilityGroupState,
    DatabaseState,
    InfraState,
    Lijst,
    LoadbalancerState,
    Onderdeel,
    apply_choices,
    assign_databases,
    derive_infrastructure,
    obsolete_keys,
    omgeving_code,
    revert_field,
    with_fields,
)
from isk.domain.overrides import Veld, revert
from isk.domain.validation.findings import Bevinding, fout
from isk.domain.validation.infra_findings import (
    InfraCheck,
    check_one_database_per_ag,
    object_label,
    object_title,
)
from isk.services.aggregate import (
    change_transaction,
    find_product,
    open_for_change,
    touch_products,
)
from isk.services.audit import AuditWriter
from isk.services.choices import Keuze
from isk.services.context import Actor, require_role
from isk.services.errors import NotFoundError, ServiceError, ValidationFailedError
from isk.services.infra_aggregate import (
    InfraContext,
    ProductInfra,
    infra_check,
    load_product_infra,
    refuse_unstorable,
    save_infrastructure,
)
from isk.services.infra_forms import (
    MAX_LENGTE,
    FormVeld,
    InfraInvoer,
    changed_choices,
    choice_errors,
    fixed_values,
    list_choice,
    list_choices,
    manual_choice,
    reference_choices,
    text_errors,
)
from isk.services.tables import TierTable, tables_per_tier
from isk.services.vm_aggregate import VmContext

LIJSTVELDEN = ("server_pool", "cluster_members")
DATABASES = "databases"
"""Formulierveld met de database(s) van een cluster (DR-028, DR-030)."""


@dataclass(frozen=True)
class InfraRow:
    """Een object in een tabel (S-03).

    Attributes:
        id: Databasesleutel, voor de links.
        obj: Het object.
        labels: Leesbare waarde per veld.
        databases: Namen van de databases in een cluster.
        vervallen: True als het object volgens de regels niet meer nodig is (VR-018).
        bevindingen: De bevindingen.
    """

    id: int
    obj: Onderdeel
    labels: Mapping[str, str]
    databases: tuple[str, ...]
    vervallen: bool
    bevindingen: tuple[Bevinding, ...]


@dataclass(frozen=True)
class InfraPage:
    """De databases, clusters en loadbalancers van een product (S-03).

    `omgeving` is het sub-tabblad van Databases & clusters, of None voor alle omgevingen. De
    loadbalancers staan er altijd allemaal in; zie `loadbalancer_page` voor hun tabblad.
    `aantallen` is het aantal databases per omgeving.
    """

    product_code: str
    productnaam: str
    versie_teller: int
    omgeving: Omgeving | None
    aantallen: Mapping[str, int]
    databases: tuple[InfraRow, ...]
    availability_groups: tuple[InfraRow, ...]
    innodb_clusters: tuple[InfraRow, ...]
    loadbalancers: tuple[InfraRow, ...]

    def _with_role(self, rol: DatabaseRol) -> tuple[InfraRow, ...]:
        return tuple(
            r
            for r in self.databases
            if isinstance(r.obj, DatabaseState) and r.obj.database_rol == rol
        )

    @property
    def oltp(self) -> tuple[InfraRow, ...]:
        """De OLTP-databases, met een eigen tabel (S-03, besluit 1.25)."""
        return self._with_role(DatabaseRol.OLTP)

    @property
    def rapportage(self) -> tuple[InfraRow, ...]:
        """De Rapportage-databases, met een eigen tabel (S-03, besluit 1.25)."""
        return self._with_role(DatabaseRol.RAPPORTAGE)

    @property
    def rijen(self) -> tuple[InfraRow, ...]:
        """De objecten van het tabblad Databases & clusters."""
        return (*self.databases, *self.availability_groups, *self.innodb_clusters)


@dataclass(frozen=True)
class LoadbalancerPage:
    """Het tabblad Loadbalancers van één omgeving (S-03, besluit 1.30)."""

    product_code: str
    productnaam: str
    omgeving: Omgeving
    aantallen: Mapping[str, int]
    rijen: tuple[InfraRow, ...]

    @property
    def tabellen(self) -> tuple[TierTable[InfraRow], ...]:
        """De loadbalancers in een tabel per Tier."""
        return tables_per_tier(self.rijen, _row_tier)


def _row_tier(rij: InfraRow) -> tuple[str | None, str]:
    code = rij.obj.tier.waarde if isinstance(rij.obj, LoadbalancerState) else None
    return code, rij.labels["tier"]


@dataclass(frozen=True)
class ObjectForm:
    """Het wijzigformulier van een loadbalancer of cluster."""

    product_code: str
    versie_teller: int
    soort: str
    id: int
    titel: str
    vast: tuple[tuple[str, str], ...]
    velden: tuple[FormVeld, ...]
    bevindingen: tuple[Bevinding, ...]
    vervallen: bool


@dataclass(frozen=True)
class FieldRevert:
    """Gegevens voor de bevestiging van "Terugzetten naar afgeleide waarde" (US-02.04)."""

    naam: str
    veld: str
    veldnaam: str
    huidig: str
    afgeleid: str
    versie_teller: int


def _open(session: Session, product_code: str) -> tuple[InfraContext, ProductInfra]:
    product = find_product(session, product_code)
    context = InfraContext.load(VmContext.load(session))
    return context, load_product_infra(context, [product])[product.id]


def _find(infra: ProductInfra, soort: str, object_id: int) -> Onderdeel:
    sleutel = infra.rijen.key_of(soort, object_id)
    gevonden = infra.state.find(soort, sleutel) if sleutel else None
    if gevonden is None:
        code = infra.product.product_code
        raise NotFoundError(f"Dit onderdeel hoort niet bij product {code}.")
    return gevonden


def _find_derived(infra: ProductInfra, soort: str, object_id: int) -> AfgeleidObject:
    gevonden = _find(infra, soort, object_id)
    if isinstance(gevonden, DatabaseState):
        raise NotFoundError("Een database heeft een eigen formulier.")
    return gevonden


def _title(obj: Onderdeel, check: InfraCheck) -> str:
    if isinstance(obj, DatabaseState):
        return f"Database {obj.naam}"
    return object_title(obj, check.basis)


# --- Tonen -------------------------------------------------------------------------------------


def infra_page(
    factory: sessionmaker[Session], product_code: str, omgeving: Omgeving | None = None
) -> InfraPage:
    """S-03: de databases en clusters per omgeving (besluit 1.28), en alle loadbalancers.

    Args:
        factory: Sessiefabriek.
        product_code: Het product.
        omgeving: Toon alleen databases en clusters van deze omgeving; None toont alle.

    Returns:
        De pagina.

    Raises:
        NotFoundError: als het product niet bestaat.
    """
    with factory() as session:
        context, infra = _open(session, product_code)
    state = infra.state
    check = infra_check(context, state, infra.basis)
    bevindingen = check.findings()
    vervallen = obsolete_keys(state, infra.basis)

    def row(obj: Onderdeel) -> InfraRow:
        velden = (*obj.invoervelden, *obj.velden)
        return InfraRow(
            id=infra.row_id(obj),
            obj=obj,
            labels={v: _value_text(check, obj, v) for v in velden},
            databases=tuple(sorted(db.naam for db in state.databases_in(obj.sleutel))),
            vervallen=obj.sleutel in vervallen,
            bevindingen=_named_findings(check, obj, bevindingen[(obj.soort, obj.sleutel)]),
        )

    def rows(objecten: tuple[Onderdeel, ...]) -> tuple[InfraRow, ...]:
        return tuple(row(o) for o in sorted(objecten, key=_row_order))

    def in_tab(objecten: tuple[Onderdeel, ...]) -> tuple[InfraRow, ...]:
        return rows(tuple(o for o in objecten if omgeving in (None, omgeving_code(o.omgeving))))

    per_omgeving = Counter(omgeving_code(db.omgeving) for db in state.databases)
    return InfraPage(
        product_code=infra.product.product_code,
        productnaam=infra.product.productnaam,
        versie_teller=infra.product.versie_teller,
        omgeving=omgeving,
        aantallen={o.value: per_omgeving[o] for o in Omgeving},
        databases=in_tab(state.databases),
        availability_groups=in_tab(state.availability_groups),
        innodb_clusters=in_tab(state.innodb_clusters),
        loadbalancers=rows(state.loadbalancers),
    )


def loadbalancer_page(
    factory: sessionmaker[Session], product_code: str, omgeving: Omgeving
) -> LoadbalancerPage:
    """S-03, tabblad Loadbalancers: de loadbalancers van één omgeving (FR-047, besluit 1.30).

    Er zijn alleen sub-tabbladen voor Acceptatie en Productie: de Omgeving van een loadbalancer
    ligt vast (besluit 1.32).

    Args:
        factory: Sessiefabriek.
        product_code: Het product.
        omgeving: Het gevraagde sub-tabblad; O en T tonen Acceptatie.

    Returns:
        De pagina.

    Raises:
        NotFoundError: als het product niet bestaat.
    """
    alles = infra_page(factory, product_code)
    per_omgeving: dict[Omgeving, list[InfraRow]] = {o: [] for o in sorted(OMGEVINGEN_AP)}
    for rij in alles.loadbalancers:
        per_omgeving[omgeving_code(rij.obj.omgeving)].append(rij)
    gekozen = omgeving if omgeving in per_omgeving else Omgeving.A
    return LoadbalancerPage(
        product_code=alles.product_code,
        productnaam=alles.productnaam,
        omgeving=gekozen,
        aantallen={o.value: len(rijen) for o, rijen in per_omgeving.items()},
        rijen=tuple(per_omgeving[gekozen]),
    )


def _row_order(obj: Onderdeel) -> tuple[str, int, str]:
    """Dezelfde database of AG staat bij elkaar, in de volgorde O, T, A, P."""
    naam = (obj.database_suffix or "") if isinstance(obj, DatabaseState) else obj.naam
    if isinstance(obj, LoadbalancerState):
        return naam, 0, obj.sleutel  # de naam bevat de omgeving al
    return naam, list(Omgeving).index(omgeving_code(obj.omgeving)), obj.naam


def _named_findings(
    check: InfraCheck, obj: Onderdeel, bevindingen: tuple[Bevinding, ...]
) -> tuple[Bevinding, ...]:
    """Een AG heet in A en P hetzelfde (DR-026); noem in de lijst ook de omgeving."""
    if not isinstance(obj, AvailabilityGroupState):
        return bevindingen
    met = f"{obj.naam} in {check.text('omgeving', obj.omgeving.waarde)}"
    return tuple(
        replace(b, onderdeel=(b.onderdeel or "").replace(obj.naam, met, 1)) for b in bevindingen
    )


def _value_text(check: InfraCheck, obj: Onderdeel, veld: str) -> str:
    waarde = getattr(obj, veld)
    kern = waarde.waarde if isinstance(waarde, Veld) else waarde
    return "" if kern in (None, ()) else check.text(veld, kern)


# --- Formulier ---------------------------------------------------------------------------------


def _fitting_vms(obj: AfgeleidObject, infra: ProductInfra) -> Lijst:
    """DR-019, DR-029: de VM's die volgens de regels in de lijst horen."""
    basis, omgeving = infra.basis, omgeving_code(obj.omgeving)
    if isinstance(obj, LoadbalancerState):
        vms = derive_server_pool(obj.tier.waarde, omgeving, basis.vms)
    else:
        vms = derive_cluster_members(obj.cluster_type, omgeving, basis.vms, basis.refdata)
    return tuple(vm.server_naam for vm in vms)


def _database_field(obj: AfgeleidObject, infra: ProductInfra, invoer: InfraInvoer) -> FormVeld:
    """DR-028, DR-030: één database bij een AG, één of meer bij een InnoDB Cluster."""
    keuzes = tuple(
        Keuze(str(db.id), f"{db.naam} ({db.omgeving.waarde})")
        for db in sorted(infra.state.databases, key=lambda db: db.naam)
    )
    if obj.soort == "innodb_cluster":
        gekozen = invoer.lijsten.get(DATABASES, ())
        return FormVeld(DATABASES, "Databases", "lijst", gekozen, keuzes)
    return FormVeld(DATABASES, "Database", "keuze", invoer.get(DATABASES), keuzes)


def _current_input(obj: AfgeleidObject, infra: ProductInfra) -> InfraInvoer:
    ids = tuple(str(db.id) for db in infra.state.databases_in(obj.sleutel))
    waarden: dict[str, str | None] = {v: getattr(obj, v) for v in obj.invoervelden}
    waarden |= {v: manual_choice(getattr(obj, v)) for v in obj.velden if v not in LIJSTVELDEN}
    waarden[DATABASES] = ids[0] if ids else None
    lijsten = {v: getattr(obj, v).waarde or () for v in obj.velden if v in LIJSTVELDEN}
    return InfraInvoer(waarden, {**lijsten, DATABASES: ids})


def _form_field(
    context: InfraContext, infra: ProductInfra, obj: AfgeleidObject, naam: str, invoer: InfraInvoer
) -> FormVeld:
    label = {**obj.invoervelden, **obj.velden}[naam]
    veld = getattr(obj, naam)
    terug = isinstance(veld, Veld) and veld.status is VeldStatusCode.OVERSCHREVEN
    if naam in LIJSTVELDEN:
        aangevinkt = invoer.lijsten.get(naam, ())
        # Alleen VM's die passen, plus wat al gekozen was (besluiten 1.23 en 1.31).
        keuzes = list_choices(_fitting_vms(obj, infra), aangevinkt)
        return FormVeld(naam, label, "lijst", aangevinkt, keuzes, terugzetten=terug)
    auto = veld.afgeleide_waarde if isinstance(veld, Veld) else None
    labels = context.refs.labels().get(naam, {})
    return FormVeld(
        naam,
        label,
        "tekst" if naam in MAX_LENGTE else "keuze",
        invoer.get(naam),
        reference_choices(context.refs, naam, invoer.get(naam)),
        Keuze(auto, labels.get(auto) or auto) if auto else None,
        terugzetten=terug,
        max_lengte=MAX_LENGTE.get(naam, 0),
    )


def object_form(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    doel: tuple[str, int],
    invoer: InfraInvoer | None = None,
) -> ObjectForm:
    """Bouw het wijzigformulier van een loadbalancer, AG of InnoDB Cluster.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        doel: Tabelnaam van de soort en id van het object.
        invoer: Geweigerde invoer; None toont de opgeslagen gegevens.

    Returns:
        Het formulier.

    Raises:
        NotFoundError: als het object niet bij het product hoort.
    """
    require_role(actor, Rol.INVOERDER)
    with factory() as session:
        context, infra = _open(session, product_code)
        obj = _find_derived(infra, *doel)
        check = infra_check(context, infra.state, infra.basis)
        huidig = invoer or _current_input(obj, infra)
        namen = (*list(obj.velden)[:1], *obj.invoervelden, *list(obj.velden)[1:])
        velden = [
            _form_field(context, infra, obj, naam, huidig) for naam in namen if naam not in obj.vast
        ]
        if not isinstance(obj, LoadbalancerState):
            velden.append(_database_field(obj, infra, huidig))
        # Lijsten staan onderaan, over de volle breedte.
        velden.sort(key=lambda veld: veld.soort == "lijst")
        return ObjectForm(
            product_code=infra.product.product_code,
            versie_teller=infra.product.versie_teller,
            soort=obj.soort,
            id=infra.row_id(obj),
            titel=object_title(obj, infra.basis),
            vast=fixed_values(obj, check),
            velden=tuple(velden),
            bevindingen=check.findings()[(obj.soort, obj.sleutel)],
            vervallen=obj.sleutel in obsolete_keys(infra.state, infra.basis),
        )


# --- Opslaan -----------------------------------------------------------------------------------


def _object_errors(
    context: InfraContext, infra: ProductInfra, obj: AfgeleidObject, invoer: InfraInvoer
) -> list[Bevinding]:
    labels = {v: n for v, n in {**obj.invoervelden, **obj.velden}.items() if v not in obj.vast}
    fouten = [*choice_errors(context.refs, labels, invoer, obj), *text_errors(labels, invoer)]
    eigen = {vm.server_naam for vm in infra.basis.vms}
    for veld in LIJSTVELDEN:
        onbekend = set(invoer.lijsten.get(veld, ())) - eigen
        if veld in labels and onbekend:
            namen = ", ".join(sorted(onbekend))
            melding = f"{labels[veld]}: {namen} hoort niet bij dit product."
            fouten.append(fout("AR-10", melding, veld))
    fouten += _unfit_errors(infra, obj, invoer, eigen)
    if not isinstance(obj, LoadbalancerState):
        fouten += _database_errors(infra, obj, invoer)
    return fouten


def _unfit_errors(
    infra: ProductInfra, obj: AfgeleidObject, invoer: InfraInvoer, eigen: set[str]
) -> list[Bevinding]:
    """DR-019, VR-011: een VM die niet past, is niet te kiezen; een al gekozen VM mag blijven."""
    if isinstance(obj, LoadbalancerState):
        veld, huidig, regel, doel = "server_pool", obj.server_pool, "DR-019", "deze loadbalancer"
    else:
        veld, huidig, regel, doel = "cluster_members", obj.cluster_members, "VR-011", "dit cluster"
    gekozen = set(invoer.lijsten.get(veld, ())) & eigen
    ongeschikt = gekozen - {*_fitting_vms(obj, infra), *(huidig.waarde or ())}
    if not ongeschikt:
        return []
    return [fout(regel, f"{', '.join(sorted(ongeschikt))} past niet bij {doel}.", veld)]


def _chosen_databases(obj: AfgeleidObject, invoer: InfraInvoer) -> tuple[str, ...]:
    if obj.soort == "innodb_cluster":
        return invoer.lijsten.get(DATABASES, ())
    gekozen = invoer.get(DATABASES)
    return (gekozen,) if gekozen else ()


def _database_errors(
    infra: ProductInfra, obj: AfgeleidObject, invoer: InfraInvoer
) -> list[Bevinding]:
    """§6.3.8, §6.3.9: Database(s) is verplicht, behalve als het cluster al leeg was."""
    gekozen = _chosen_databases(obj, invoer)
    if set(gekozen) - {db.sleutel for db in infra.state.databases}:
        melding = "De gekozen database hoort niet bij dit product."
        return [fout("AR-10", melding, DATABASES)]
    if not gekozen and infra.state.databases_in(obj.sleutel):
        return [fout("VR-016", "Database is verplicht.", DATABASES)]
    return []


def _apply(infra: ProductInfra, obj: AfgeleidObject, invoer: InfraInvoer) -> InfraState:
    keuzes: dict[str, str | Lijst | None] = {
        veld: list_choice(getattr(obj, veld), invoer.lijsten.get(veld, ()))
        if veld in LIJSTVELDEN
        else invoer.get(veld)
        for veld in obj.velden
        if veld not in obj.vast
    }
    nieuw = with_fields(
        apply_choices(obj, keuzes), {veld: invoer.get(veld) for veld in obj.invoervelden}
    )
    state = infra.state.with_object(nieuw)
    if not isinstance(obj, LoadbalancerState):
        ids = {int(i) for i in _chosen_databases(obj, invoer)}
        state = assign_databases(state, obj.sleutel, ids)
    return derive_infrastructure(state, infra.basis)


def _change(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    versie_teller: int,
    bewerk: Callable[[InfraContext, ProductInfra], tuple[InfraState, Onderdeel, bool]],
) -> str:
    """Voer een wijziging uit; `bewerk` geeft de nieuwe stand, het object en of het weg moet."""
    require_role(actor, Rol.INVOERDER)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        context, infra = _open(session, product_code)
        nieuw, obj, verwijderen = bewerk(context, infra)
        refuse_unstorable(context, nieuw, infra.basis)
        na = nieuw.find(obj.soort, obj.sleutel)
        titel = _title(na or obj, infra_check(context, nieuw, infra.basis))
        gekozen = changed_choices(obj, na) if na else set()
        for db in nieuw.databases:
            oud = infra.state.find(db.soort, db.sleutel)
            gekozen |= changed_choices(oud, db) if oud else set()
        if verwijderen:
            gekozen.add((obj.soort, obj.sleutel, ""))
        if nieuw != infra.state:
            save_infrastructure(context, AuditWriter(session, actor), infra, nieuw, gekozen)
            touch_products(session, [product], actor.gebruiker_id)
        return titel


def update_object(  # noqa: PLR0913 - object, invoer en versie_teller horen bij de handeling.
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    doel: tuple[str, int],
    invoer: InfraInvoer,
    *,
    versie_teller: int,
) -> str:
    """FR-024: vul een loadbalancer of cluster aan of overschrijf afgeleide velden.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        doel: Tabelnaam van de soort en id van het object.
        invoer: De invoer.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De naam van het object.

    Raises:
        NotFoundError: als het object niet bij het product hoort.
        ValidationFailedError: bij bevindingen van niveau Fout.
        ConflictError: als het product intussen is gewijzigd.
    """

    def bewerk(context: InfraContext, infra: ProductInfra) -> tuple[InfraState, Onderdeel, bool]:
        obj = _find_derived(infra, *doel)
        fouten = _object_errors(context, infra, obj, invoer)
        if fouten:
            raise ValidationFailedError(fouten)
        return _apply(infra, obj, invoer), obj, False

    return _change(factory, actor, product_code, versie_teller, bewerk)


def delete_object(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    doel: tuple[str, int],
    *,
    versie_teller: int,
) -> str:
    """VR-018: ruim een object op dat volgens de regels niet meer nodig is.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        doel: Tabelnaam van de soort en id van het object.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De naam van het object.

    Raises:
        NotFoundError: als het object niet bij het product hoort.
        ServiceError: als de regels het object nog vereisen; het zou meteen terugkomen.
        ConflictError: als het product intussen is gewijzigd.
    """

    def bewerk(_: InfraContext, infra: ProductInfra) -> tuple[InfraState, Onderdeel, bool]:
        obj = _find_derived(infra, *doel)
        if obj.sleutel not in obsolete_keys(infra.state, infra.basis):
            titel = object_title(obj, infra.basis)
            raise ServiceError(f"{titel} is nog nodig en is daarom niet te verwijderen.")
        return derive_infrastructure(_remove(infra.state, obj), infra.basis), obj, True

    return _change(factory, actor, product_code, versie_teller, bewerk)


def _remove(state: InfraState, obj: AfgeleidObject) -> InfraState:
    """Databases die met de hand in dit cluster stonden, volgen daarna weer de regels."""

    def los(db: DatabaseState) -> DatabaseState:
        return replace(db, cluster=revert(db.cluster)) if db.cluster.waarde == obj.sleutel else db

    def zonder[O: AfgeleidObject](objecten: tuple[O, ...]) -> tuple[O, ...]:
        return tuple(o for o in objecten if o.sleutel != obj.sleutel)

    return InfraState(
        tuple(los(db) for db in state.databases),
        zonder(state.loadbalancers),
        zonder(state.availability_groups),
        zonder(state.innodb_clusters),
    )


# --- Terugzetten -------------------------------------------------------------------------------


def _reverted(infra: ProductInfra, obj: Onderdeel, veld: str) -> InfraState:
    if veld not in obj.velden:
        raise NotFoundError("Dit veld heeft geen afgeleide waarde.")
    if veld in obj.vast:
        raise ServiceError(f"{obj.velden[veld]} ligt vast.")
    if getattr(obj, veld).status is not VeldStatusCode.OVERSCHREVEN:
        raise ServiceError(f"{obj.velden[veld]} is al automatisch.")
    nieuw = derive_infrastructure(revert_field(infra.state, obj, veld), infra.basis)
    fouten = check_one_database_per_ag(nieuw)
    if fouten:
        raise ValidationFailedError(fouten)
    return nieuw


def field_revert_preview(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    doel: tuple[str, int],
    veld: str,
) -> FieldRevert:
    """US-02.04: toon de huidige en de afgeleide waarde vóór het terugzetten.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        doel: Tabelnaam van de soort en id van het object.
        veld: Het overschreven veld.

    Returns:
        De gegevens voor de bevestiging.

    Raises:
        NotFoundError: bij een onbekend object of een veld zonder afleiding.
        ServiceError: als er niets terug te zetten is, of als het resultaat niet kan.
    """
    require_role(actor, Rol.INVOERDER)
    with factory() as session:
        context, infra = _open(session, product_code)
        obj = _find(infra, *doel)
        nieuw = _reverted(infra, obj, veld)
        na = nieuw.find(obj.soort, obj.sleutel)
        voor_check = infra_check(context, infra.state, infra.basis)
        na_check = infra_check(context, nieuw, infra.basis)
        return FieldRevert(
            naam=object_label(obj, infra.basis),
            veld=veld,
            veldnaam=obj.velden[veld],
            huidig=_value_text(voor_check, obj, veld),
            # Zonder overschrijving kan een vervallen object verdwijnen (FR-030).
            afgeleid=_value_text(na_check, na, veld) if na else "(het onderdeel vervalt)",
            versie_teller=infra.product.versie_teller,
        )


def revert_object_field(  # noqa: PLR0913 - object, veld en versie_teller horen bij de handeling.
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    doel: tuple[str, int],
    veld: str,
    *,
    versie_teller: int,
) -> str:
    """FR-027, AR-4: zet een overschreven veld terug en herbereken wat ervan afhangt.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        doel: Tabelnaam van de soort en id van het object.
        veld: Het overschreven veld.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De naam van het object.

    Raises:
        NotFoundError: bij een onbekend object of een veld zonder afleiding.
        ServiceError: als er niets terug te zetten is, of als het resultaat niet kan.
        ConflictError: als het product intussen is gewijzigd.
    """

    def bewerk(_: InfraContext, infra: ProductInfra) -> tuple[InfraState, Onderdeel, bool]:
        obj = _find(infra, *doel)
        return _reverted(infra, obj, veld), obj, False

    return _change(factory, actor, product_code, versie_teller, bewerk)
