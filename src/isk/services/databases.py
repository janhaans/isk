"""Databases van een product: tonen, toevoegen, wijzigen en verwijderen (FR-048 t/m FR-050).

Een nieuwe database komt altijd in alle vier de omgevingen (US-03.03, besluit 1.21) en verdwijnt
daar ook weer tegelijk uit. Wat haar bepaalt, ligt na het opslaan vast (FR-048, besluit 1.26).
AG's en InnoDB Clusters ontstaan en verdwijnen vanzelf met de databases (DR-025, FR-030).
"""

from collections.abc import Iterable
from dataclasses import dataclass, replace

from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import DatabaseRol, Niveau, Omgeving, Rol, VeldStatusCode
from isk.domain.derivation.cluster import derive_cluster_members
from isk.domain.derivation.database import (
    derive_database_beheer,
    derive_database_omgeving,
    expected_server_alias,
    propose_database_server,
    uses_database_server,
)
from isk.domain.derivation.tenant import GEEN
from isk.domain.infra_state import (
    Cluster,
    DatabaseState,
    InfraState,
    ProductBasis,
    apply_choices,
    choose_cluster,
    choose_database_server,
    derive_infrastructure,
    omgeving_code,
)
from isk.domain.overrides import Veld, revert
from isk.domain.validation.findings import Bevinding, fout
from isk.domain.validation.infra_findings import (
    InfraCheck,
    check_one_database_per_ag,
    check_suffix_free,
    cluster_title,
    object_title,
    required_values,
)
from isk.domain.validation.rules import normalize_database_suffix, refuse_missing
from isk.persistence.repositories.infrastructure import servers_with_alias
from isk.persistence.repositories.vm import VmRefs
from isk.services.aggregate import (
    change_transaction,
    find_product,
    open_for_change,
    touch_products,
)
from isk.services.audit import AuditWriter
from isk.services.choices import Keuze
from isk.services.context import Actor, require_role
from isk.services.errors import NotFoundError, ValidationFailedError
from isk.services.infra_aggregate import (
    InfraContext,
    ProductInfra,
    infra_check,
    insert_databases,
    load_product_infra,
    save_infrastructure,
    with_named_servers,
)
from isk.services.infra_forms import (
    MAX_LENGTE,
    FormVeld,
    InfraInvoer,
    changed_choices,
    choice_errors,
    fit_to_rdbms,
    list_choice,
    list_choices,
    manual_choice,
    reference_choices,
    text_errors,
)
from isk.services.vm_aggregate import VmContext

SERVER = "database_server"
LEDEN = "cluster_members"
LABELS = {**DatabaseState.invoervelden, **DatabaseState.velden}
NAAM = "database_naam"
NAAMVELDEN = {f"{NAAM}_{omgeving}": LABELS[NAAM] for omgeving in Omgeving}
"""Bij toevoegen heeft elke omgeving een eigen veld voor een afwijkende naam (DR-020)."""
OVERSCHRIJFBAAR = ("beheer", "rdbms_licentie")
"""Velden met de keuze automatisch of handmatig; server en cluster hebben een eigen regel."""
BIJWERKEN = frozenset({"database_rol", "rdbms", "rdbms_versie", "database_suffix"})
"""Velden waarvan de rest van het formulier of de meldingen afhangen (FR-056, FR-063)."""
KADER = ("database_rol", "database_suffix", "beheer")
"""Velden in het kader bovenaan het toevoegformulier (§9.1)."""


@dataclass(frozen=True)
class DatabaseForm:
    """Alles wat het databaseformulier toont.

    `vast` zijn de gegevens van een opgeslagen database die niet meer te wijzigen zijn (label en
    waarde). `namen` zijn bij toevoegen de naamvelden per omgeving. `ontbreekt` zijn de verplichte
    velden die nog leeg zijn (FR-063). `servers` zijn bij toevoegen de servers per omgeving;
    `servers_voor` onthoudt bij welke Database_rol en RDBMS die horen. `zonder_server` zijn de
    omgevingen (code en naam) waar nog geen passende server is; `serversoort` zegt welke server
    daar nodig is.
    """

    product_code: str
    versie_teller: int
    database_id: int | None
    vast: tuple[tuple[str, str], ...]
    kader: tuple[FormVeld, ...]
    velden: tuple[FormVeld, ...]
    namen: tuple[FormVeld, ...]
    servers: tuple[FormVeld, ...]
    zonder_server: tuple[tuple[str, str], ...]
    serversoort: str
    servers_voor: str
    ontbreekt: tuple[Bevinding, ...]
    bevindingen: tuple[Bevinding, ...]


@dataclass(frozen=True)
class DatabaseDeletion:
    """Gegevens voor de bevestiging van het verwijderen van een database in alle omgevingen."""

    namen: tuple[str, ...]
    versie_teller: int
    verdwijnt: tuple[str, ...]
    blijft: tuple[str, ...]


@dataclass(frozen=True)
class _Draft:
    """De stand van het product met de databases uit het formulier erin verwerkt."""

    state: InfraState
    basis: ProductBasis
    ids: tuple[int, ...]

    @property
    def databases(self) -> tuple[DatabaseState, ...]:
        return tuple(db for db in self.state.databases if db.id in self.ids)

    def cluster(self, db: DatabaseState) -> Cluster | None:
        """Het cluster waar de database in staat."""
        return next((c for c in self.state.clusters if c.sleutel == db.cluster.waarde), None)

    def server_field(self, db: DatabaseState) -> str:
        """Bij toevoegen heeft elke omgeving een eigen veld met de server(s)."""
        if db.id > 0:
            return SERVER
        return f"{LEDEN if self.cluster(db) else SERVER}_{db.omgeving.waarde}"

    def fitting(self, db: DatabaseState) -> tuple[str, ...]:
        """DR-024, DR-029: de servers die volgens de regels bij de database passen."""
        cluster, basis = self.cluster(db), self.basis
        if cluster is None:
            return tuple(
                vm.server_naam
                for vm in propose_database_server(db.gegevens, basis.vms, basis.refdata).kandidaten
            )
        omgeving = omgeving_code(cluster.omgeving)
        vms = derive_cluster_members(cluster.cluster_type, omgeving, basis.vms, basis.refdata)
        return tuple(vm.server_naam for vm in vms)


def _complete(invoer: InfraInvoer) -> bool:
    return bool(invoer.get("database_rol") and invoer.get("rdbms"))


def _new_state(
    invoer: InfraInvoer, omgeving: Omgeving, tijdelijk_id: int, reeks: int
) -> DatabaseState:
    code = derive_database_omgeving(omgeving).value
    db = DatabaseState(
        id=tijdelijk_id,
        database_rol=invoer.get("database_rol") or "",
        rdbms=invoer.get("rdbms") or "",
        rdbms_versie=invoer.get("rdbms_versie"),
        database_suffix=normalize_database_suffix(invoer.get("database_suffix")),
        omgeving=Veld(waarde=code, afgeleide_waarde=code),
        reeks=reeks,
    )
    keuzes = {veld: invoer.get(veld) for veld in OVERSCHRIJFBAAR}
    server = invoer.get(f"{SERVER}_{code}")
    return replace(
        apply_choices(db, {**keuzes, NAAM: invoer.get(f"{NAAM}_{code}")}),
        database_server=choose_database_server(Veld(), server),
    )


def _with_fixed(invoer: InfraInvoer, oud: DatabaseState | None) -> InfraInvoer:
    """FR-048: rol, suffix en RDBMS van een opgeslagen database komen nooit uit het formulier."""
    if oud is None:
        return invoer
    vast = {v: getattr(oud, v) for v in DatabaseState.vast if v in DatabaseState.invoervelden}
    return InfraInvoer({**invoer.waarden, **vast}, invoer.lijsten)


def _changed_state(oud: DatabaseState, invoer: InfraInvoer) -> DatabaseState:
    nieuw = replace(oud, rdbms_versie=invoer.get("rdbms_versie"))
    nieuw = apply_choices(nieuw, {veld: invoer.get(veld) for veld in OVERSCHRIJFBAAR})
    cluster = invoer.get("cluster")
    if cluster is None:
        nieuw = replace(nieuw, cluster=revert(oud.cluster))
    else:
        nieuw = choose_cluster(nieuw, None if cluster == GEEN else cluster)
    server = choose_database_server(oud.database_server, invoer.get(SERVER))
    return replace(nieuw, database_server=server)


def _with_members(
    state: InfraState, databases: Iterable[DatabaseState], invoer: InfraInvoer
) -> InfraState:
    """DR-029: verwerk de gekozen servers van de clusters waar nieuwe databases in komen."""
    ids = {db.id for db in databases}
    for db in state.databases:
        cluster = next((c for c in state.clusters if c.sleutel == db.cluster.waarde), None)
        gekozen = invoer.lijsten.get(f"{LEDEN}_{db.omgeving.waarde}")
        if db.id in ids and cluster is not None and gekozen is not None:
            keuze = list_choice(cluster.cluster_members, gekozen)
            state = state.with_object(apply_choices(cluster, {LEDEN: keuze}))
    return state


def _draft(
    context: InfraContext, infra: ProductInfra, invoer: InfraInvoer, oud: DatabaseState | None
) -> _Draft:
    """Bereken wat er ontstaat; Database_rol en RDBMS zijn bekend."""
    if oud is None:
        reeks = max((db.reeks for db in infra.state.databases), default=0) + 1
        nieuwe = [_new_state(invoer, o, -i, reeks) for i, o in enumerate(Omgeving, start=1)]
        state = replace(infra.state, databases=(*infra.state.databases, *nieuwe))
    else:
        nieuwe = [_changed_state(oud, invoer)]
        state = infra.state.with_object(nieuwe[0])
    basis = with_named_servers(context, infra.basis, state)
    state = derive_infrastructure(state, basis)
    if oud is None:
        state = _with_members(state, nieuwe, invoer)
    return _Draft(state, basis, tuple(db.id for db in nieuwe))


def _server_kind(draft: _Draft) -> str:
    """DR-024: omschrijf welke databaseserver de database nodig heeft, met rol, naam en OS."""
    db, refdata = draft.databases[0], draft.basis.refdata
    rol = db.gegevens.database_rol
    soort = "rapportage-databaseserver" if rol is DatabaseRol.RAPPORTAGE else "OLTP-databaseserver"
    os = refdata.os_labels[refdata.rdbms[db.gegevens.rdbms].os]
    return f"{soort} (een {os}-VM met {expected_server_alias(rol)} in de Server_naam)"


def _suffix_error(draft: _Draft) -> Bevinding | None:
    """VR-009: het suffix van een nieuwe database; van een opgeslagen database ligt het vast."""
    db = draft.databases[0]
    if db.id > 0:
        return None
    return check_suffix_free(db, [d for d in draft.state.databases if d.id > 0])


def _suffix_required(draft: _Draft) -> bool:
    """FR-063, VR-009: een tweede OLTP-database kan niet zonder Database_suffix."""
    zonder = replace(draft.databases[0], database_suffix=None)
    return _suffix_error(replace(draft, state=draft.state.with_object(zonder))) is not None


def _database_findings(draft: _Draft, check: InfraCheck) -> list[tuple[DatabaseState, Bevinding]]:
    """De bevindingen per database uit het formulier.

    Is het suffix al in gebruik, dan zijn ook de automatische namen dubbel. Eén melding over het
    suffix volstaat dan (VR-009); een zelf ingevulde dubbele naam wordt wel gemeld (VR-010).
    """
    per_object, suffix = check.findings(), _suffix_error(draft)
    return [
        (db, b)
        for db in draft.databases
        for b in per_object[(db.soort, db.sleutel)]
        if not (
            suffix
            and b.regel == "VR-010"
            and db.database_naam.status is not VeldStatusCode.OVERSCHREVEN
        )
    ]


def _missing(draft: _Draft | None, invoer: InfraInvoer) -> tuple[Bevinding, ...]:
    """FR-063: verplichte velden die nog leeg zijn.

    Een nieuwe database heeft in elke omgeving een server nodig (US-03.03, besluit 1.21). Bij een
    opgeslagen database is Database_server pas verplicht als er een passende te kiezen is; haar VM
    kan intussen verwijderd zijn.
    """
    if draft is None:
        velden = {v: invoer.get(v) for v in ("database_rol", "rdbms", "rdbms_versie")}
        # Database_naam volgt vanzelf zodra de rest bekend is.
        return refuse_missing("database", {**velden, "database_naam": "automatisch"})
    fouten = list(refuse_missing("database", required_values(draft.databases[0])))
    suffix = _suffix_error(draft)
    fouten += [suffix] if suffix else []
    for db in draft.databases:
        cluster, passend = draft.cluster(db), draft.fitting(db)
        if db.id > 0 and (cluster is not None or not passend):
            continue
        if not (cluster.cluster_members if cluster else db.database_server).waarde:
            omgeving = draft.basis.refdata.omgeving_label(db.gegevens.omgeving)
            melding = (
                f"Kies een server in {omgeving}."
                if passend
                else f"In {omgeving} is er nog geen {_server_kind(draft)}. Voeg eerst die VM toe."
            )
            fouten.append(fout("VR-016", melding, draft.server_field(db)))
    return tuple(fouten)


def _unfit_servers(
    draft: _Draft, infra: ProductInfra, db: DatabaseState, oud: DatabaseState | None
) -> list[str]:
    """VR-011, besluit 1.23: nieuw gekozen servers waar deze database niet op mag staan."""
    cluster = draft.cluster(db)
    if cluster is not None and oud is None:
        opgeslagen = infra.state.find(cluster.soort, cluster.sleutel)
        eerder = getattr(opgeslagen, LEDEN).waarde or () if opgeslagen else ()
        toegestaan = {*draft.fitting(db), *eerder}
        return sorted(set(cluster.cluster_members.waarde or ()) - toegestaan)
    vm = draft.basis.find_vm(db.database_server.waarde)
    if vm is None or (oud is not None and oud.database_server.waarde == vm.server_naam):
        return []
    # Een server van een ander product mag, als hij verder past.
    past = propose_database_server(db.gegevens, [vm], draft.basis.refdata).kandidaten
    return [] if past else [vm.server_naam]


def _reference_errors(
    draft: _Draft, infra: ProductInfra, oud: DatabaseState | None
) -> list[Bevinding]:
    """AR-10: gekozen servers en cluster bestaan en passen, en er is een licentie."""
    fouten = []
    sleutels = {cluster.sleutel for cluster in draft.state.clusters}
    for db in draft.databases:
        server = db.database_server.waarde
        if server and draft.basis.find_vm(server) is None:
            melding = f"Database_server {server} bestaat niet."
            fouten.append(fout("AR-10", melding, draft.server_field(db)))
        ongeschikt = _unfit_servers(draft, infra, db, oud)
        if ongeschikt:
            omgeving = draft.basis.refdata.omgeving_label(db.gegevens.omgeving)
            melding = f"{', '.join(ongeschikt)} past niet bij deze database in {omgeving}."
            fouten.append(fout("VR-011", melding, draft.server_field(db)))
        if db.cluster.waarde is not None and db.cluster.waarde not in sleutels:
            fouten.append(fout("AR-10", "Het gekozen cluster bestaat niet.", "cluster"))
        if db.rdbms_licentie.waarde is None:
            melding = "RDBMS_licentie heeft geen standaardwaarde; kies een waarde."
            fouten.append(fout("DR-023", melding, "rdbms_licentie"))
    return fouten


def _checked_draft(
    context: InfraContext, infra: ProductInfra, invoer: InfraInvoer, oud: DatabaseState | None
) -> _Draft:
    """Leid af en controleer; Fouten weigeren het opslaan (FR-060)."""
    labels = {**LABELS, **NAAMVELDEN}
    fouten = [*choice_errors(context.refs, LABELS, invoer, oud), *text_errors(labels, invoer)]
    if fouten or not _complete(invoer):
        raise ValidationFailedError(fouten or _missing(None, invoer))
    draft = _draft(context, infra, invoer, oud)
    fouten = [*_missing(draft, invoer), *_reference_errors(draft, infra, oud)]
    for db, b in _database_findings(draft, infra_check(context, draft.state, draft.basis)):
        if b.niveau is Niveau.FOUT:
            veld = f"{NAAM}_{db.omgeving.waarde}" if b.veld == NAAM else b.veld
            fouten.append(replace(b, veld=veld))
    fouten += check_one_database_per_ag(draft.state)
    if fouten:
        raise ValidationFailedError(fouten)
    return draft


def _open(session: Session, product_code: str) -> tuple[InfraContext, ProductInfra]:
    product = find_product(session, product_code)
    context = InfraContext.load(VmContext.load(session))
    return context, load_product_infra(context, [product])[product.id]


def find_database(infra: ProductInfra, database_id: int) -> DatabaseState:
    """Geef een database van het product.

    Args:
        infra: De objecten van het product.
        database_id: De database.

    Returns:
        De database.

    Raises:
        NotFoundError: als de database niet bij het product hoort.
    """
    gevonden = infra.state.find(DatabaseState.soort, str(database_id))
    if not isinstance(gevonden, DatabaseState):
        code = infra.product.product_code
        raise NotFoundError(f"Deze database hoort niet bij product {code}.")
    return gevonden


# --- Formulier ---------------------------------------------------------------------------------


def _current_input(db: DatabaseState) -> InfraInvoer:
    waarden: dict[str, str | None] = {v: getattr(db, v) for v in db.invoervelden}
    waarden |= {veld: manual_choice(getattr(db, veld)) for veld in OVERSCHRIJFBAAR}
    waarden[SERVER] = db.database_server.waarde
    if db.cluster != revert(db.cluster):
        waarden["cluster"] = db.cluster.waarde or GEEN
    return InfraInvoer(waarden)


def _server_choices(
    session: Session, draft: _Draft, db: DatabaseState, huidig: str | None
) -> tuple[Keuze, ...]:
    """DR-024, besluit 1.23: alleen servers waar de database op mag staan, eigen VM's eerst.

    Een al opgeslagen server die niet (meer) past, blijft zichtbaar; anders zou een andere
    wijziging hem ongemerkt wissen.
    """
    passend, refdata = draft.fitting(db), draft.basis.refdata
    gegevens, rdbms = db.gegevens, refdata.rdbms.get(db.rdbms)
    alias = expected_server_alias(gegevens.database_rol)
    alle = servers_with_alias(session, alias, gegevens.omgeving, rdbms.os) if rdbms else []
    andere = [naam for naam in alle if naam not in passend]
    oud = [huidig] if huidig and huidig not in (*passend, *andere) else []
    return (
        *(Keuze(naam, naam) for naam in passend),
        *(Keuze(naam, f"{naam} (niet van dit product)") for naam in andere),
        *(Keuze(naam, f"{naam} (past niet)") for naam in oud),
    )


def _member_field(
    draft: _Draft, db: DatabaseState, cluster: Cluster, invoer: InfraInvoer
) -> FormVeld:
    """DR-029: de servers van het cluster; standaard alle passende VM's van het product."""
    naam = draft.server_field(db)
    label = f"{LEDEN.capitalize()} {draft.basis.refdata.omgeving_label(db.gegevens.omgeving)}"
    gekozen = invoer.lijsten.get(naam, cluster.cluster_members.waarde or ())
    keuzes = list_choices(draft.fitting(db), gekozen)
    return FormVeld(naam, label, "lijst", gekozen, keuzes, bijwerken=True)


def _server_fields(session: Session, draft: _Draft, invoer: InfraInvoer) -> tuple[FormVeld, ...]:
    velden = []
    for db in draft.databases:
        cluster = draft.cluster(db)
        if db.id < 0 and cluster is not None:
            velden.append(_member_field(draft, db, cluster, invoer))
        if not uses_database_server(db.gegevens.omgeving, db.gegevens.database_rol):
            continue
        naam = draft.server_field(db)
        label = SERVER.capitalize()
        if db.id < 0:
            label += f" {draft.basis.refdata.omgeving_label(db.gegevens.omgeving)}"
        voorstel = propose_database_server(db.gegevens, draft.basis.vms, draft.basis.refdata)
        auto = voorstel.voorstel.server_naam if voorstel.voorstel else None
        gekozen = invoer.get(naam)
        nieuw = db.id < 0
        keuzes = (
            list_choices(draft.fitting(db), [gekozen] if gekozen else [])
            if nieuw
            else _server_choices(session, draft, db, gekozen)
        )
        velden.append(
            FormVeld(
                naam,
                label,
                "radio" if nieuw else "keuze",
                gekozen,
                keuzes,
                Keuze(auto, auto) if auto else None,
                bijwerken=True,
            )
        )
    return tuple(velden)


def _cluster_field(draft: _Draft, invoer: InfraInvoer, check: InfraCheck) -> FormVeld | None:
    """DR-025: kies een ander cluster van het product, of bewust geen.

    Een database op een Database_server hoort niet in een cluster (FR-049); het veld staat er dan
    alleen als er eerder toch een is gekozen.
    """
    (db,) = draft.databases
    op_server = uses_database_server(db.gegevens.omgeving, db.gegevens.database_rol)
    if op_server and db.cluster == revert(db.cluster):
        return None
    labels = [
        Keuze(c.sleutel, object_title(c, check.basis) + _in(c.omgeving, check))
        for c in draft.state.clusters
    ]
    afgeleid = db.cluster.afgeleide_waarde
    automatisch = Keuze(afgeleid, check.text("cluster", afgeleid)) if afgeleid else None
    keuzes = (Keuze(GEEN, "geen"), *labels)
    waarde = invoer.get("cluster")
    return FormVeld("cluster", LABELS["cluster"], "keuze", waarde, keuzes, automatisch, True)


def _in(omgeving: Veld[str], check: InfraCheck) -> str:
    # Een AG heeft in A en P dezelfde naam (DR-026); een InnoDB Cluster noemt de omgeving al.
    return f" in {check.text('omgeving', omgeving.waarde)}"


def _fields(
    refs: VmRefs, invoer: InfraInvoer, db: DatabaseState | None, namen: Iterable[str]
) -> tuple[FormVeld, ...]:
    labels = refs.labels()
    velden = []
    for naam in namen:
        auto = getattr(db, naam).afgeleide_waarde if db and naam in db.velden else None
        if naam == "beheer":
            auto = derive_database_beheer().value
        tekst = naam in MAX_LENGTE
        velden.append(
            FormVeld(
                naam,
                LABELS[naam],
                "tekst" if tekst else "keuze",
                invoer.get(naam),
                ()
                if tekst
                else reference_choices(refs, naam, invoer.get(naam), invoer.get("rdbms")),
                Keuze(auto, labels.get(naam, {}).get(auto, auto)) if auto else None,
                bijwerken=naam in BIJWERKEN,
                max_lengte=MAX_LENGTE.get(naam, 0),
            )
        )
    return tuple(velden)


def _frame(refs: VmRefs, invoer: InfraInvoer, draft: _Draft | None) -> tuple[FormVeld, ...]:
    """De velden in het kader; Database_suffix is soms verplicht (VR-009)."""
    velden = _fields(refs, invoer, draft.databases[0] if draft else None, KADER)
    if draft is None or not _suffix_required(draft):
        return velden
    return tuple(replace(v, verplicht=v.naam == "database_suffix") for v in velden)


def _name_fields(draft: _Draft, invoer: InfraInvoer) -> tuple[FormVeld, ...]:
    """DR-020: de afgeleide naam per omgeving, met ruimte voor een afwijkende naam."""
    velden = []
    for db in draft.databases:
        naam = f"{NAAM}_{db.omgeving.waarde}"
        label = f"{LABELS[NAAM]} {draft.basis.refdata.omgeving_label(db.gegevens.omgeving)}"
        auto = db.database_naam.afgeleide_waarde
        velden.append(
            FormVeld(
                naam,
                label,
                "tekst",
                invoer.get(naam),
                automatisch=Keuze(auto, auto) if auto else None,
                bijwerken=True,
                max_lengte=MAX_LENGTE[naam],
            )
        )
    return tuple(velden)


def _fixed_values(oud: DatabaseState, check: InfraCheck) -> tuple[tuple[str, str], ...]:
    """FR-048: de gegevens die na het opslaan vastliggen, als tekst."""

    def tekst(veld: str) -> str:
        waarde = getattr(oud, veld)
        return check.text(veld, waarde.waarde if isinstance(waarde, Veld) else waarde)

    return tuple((LABELS[veld], tekst(veld)) for veld in oud.vast)


def _with_reverts(velden: Iterable[FormVeld], oud: DatabaseState | None) -> tuple[FormVeld, ...]:
    """FR-027: een opgeslagen handmatige waarde is terug te zetten."""
    if oud is None:
        return tuple(velden)
    terug = {v for v in oud.velden if getattr(oud, v).status.value == "overschreven"}
    return tuple(replace(veld, terugzetten=veld.naam in terug) for veld in velden)


def _form_bevindingen(draft: _Draft, check: InfraCheck) -> tuple[Bevinding, ...]:
    """Tijdens het invullen is "ontbreekt" nog geen nuttige melding; opslaan controleert het."""
    gevonden = [
        b for _, b in _database_findings(draft, check) if b.regel not in ("VR-016", "DR-024")
    ]
    suffix = _suffix_error(draft)
    if suffix and draft.databases[0].database_suffix:
        gevonden.insert(0, suffix)
    return tuple(gevonden)


def database_form(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    invoer: InfraInvoer | None,
    database_id: int | None,
) -> DatabaseForm:
    """Bouw het formulier voor het toevoegen of wijzigen van een database.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        invoer: De invoer tot nu toe; None toont de opgeslagen database.
        database_id: De database, of None bij toevoegen.

    Returns:
        Het formulier.

    Raises:
        NotFoundError: als het product of de database niet bestaat.
    """
    require_role(actor, Rol.INVOERDER)
    with factory() as session:
        context, infra = _open(session, product_code)
        oud = find_database(infra, database_id) if database_id else None
        if invoer is None:
            invoer = _current_input(oud) if oud else InfraInvoer()
        invoer = fit_to_rdbms(context.refs, _with_fixed(invoer, oud))
        geldig = not choice_errors(context.refs, LABELS, invoer, oud)
        draft = _draft(context, infra, invoer, oud) if geldig and _complete(invoer) else None
        db = draft.databases[0] if draft else None
        namen = ["rdbms_versie", "rdbms_licentie"]
        namen.insert(0, "beheer" if oud else "rdbms")
        velden = list(_fields(context.refs, invoer, db, namen))
        servers: tuple[FormVeld, ...] = ()
        zonder: tuple[tuple[str, str], ...] = ()
        bevindingen: tuple[Bevinding, ...] = ()
        if draft:
            check = infra_check(context, draft.state, draft.basis)
            servers = _server_fields(session, draft, invoer)
            cluster = _cluster_field(draft, invoer, check) if oud else None
            velden += [cluster] if cluster else []
            if oud is None:
                codes = [d.omgeving.waarde or "" for d in draft.databases if not draft.fitting(d)]
                zonder = tuple((code, check.text("omgeving", code)) for code in codes)
            bevindingen = _form_bevindingen(draft, check)
        return DatabaseForm(
            product_code=infra.product.product_code,
            versie_teller=infra.product.versie_teller,
            database_id=database_id,
            vast=_fixed_values(oud, infra_check(context, infra.state, infra.basis)) if oud else (),
            kader=() if oud else _frame(context.refs, invoer, draft),
            velden=_with_reverts(velden, oud),
            namen=_name_fields(draft, invoer) if draft and oud is None else (),
            servers=_with_reverts(servers, oud),
            zonder_server=zonder,
            serversoort=_server_kind(draft) if draft else "",
            servers_voor=f"{invoer.get('database_rol')}:{invoer.get('rdbms')}",
            ontbreekt=_missing(draft, invoer),
            bevindingen=bevindingen,
        )


# --- Opslaan en verwijderen --------------------------------------------------------------------


def add_databases(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    invoer: InfraInvoer,
    *,
    versie_teller: int,
) -> tuple[str, ...]:
    """FR-048, US-03.03: voeg een database toe in alle vier de omgevingen.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        invoer: De invoer.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De namen van de nieuwe databases.

    Raises:
        ValidationFailedError: bij bevindingen van niveau Fout; er wordt dan niets toegevoegd.
        ConflictError: als het product intussen is gewijzigd.
    """
    require_role(actor, Rol.INVOERDER)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        context, infra = _open(session, product_code)
        invoer = fit_to_rdbms(context.refs, invoer)
        draft = _checked_draft(context, infra, invoer, None)
        nieuwe = insert_databases(context, infra, draft.databases, actor.gebruiker_id)
        state = replace(infra.state, databases=(*infra.state.databases, *nieuwe))
        nieuw = derive_infrastructure(state, draft.basis)
        velden = (NAAM, *OVERSCHRIJFBAAR, SERVER)
        gekozen = {
            (db.soort, db.sleutel, veld)
            for db in nieuwe
            for veld in velden
            if manual_choice(getattr(db, veld)) is not None
        }
        met_leden = _with_members(nieuw, nieuwe, invoer)
        for voor, na in zip(nieuw.clusters, met_leden.clusters, strict=True):
            gekozen |= changed_choices(voor, na)
        save_infrastructure(context, AuditWriter(session, actor), infra, met_leden, gekozen)
        touch_products(session, [product], actor.gebruiker_id)
        return tuple(db.naam for db in nieuwe)


def update_database(  # noqa: PLR0913 - database, invoer en versie_teller horen bij de handeling.
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    database_id: int,
    invoer: InfraInvoer,
    *,
    versie_teller: int,
) -> str:
    """FR-024, FR-048: wijzig de gegevens van een database die niet vastliggen (besluit 1.26).

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        database_id: De database.
        invoer: De invoer.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De naam van de database.

    Raises:
        NotFoundError: als de database niet bij het product hoort.
        ValidationFailedError: bij bevindingen van niveau Fout.
        ConflictError: als het product intussen is gewijzigd.
    """
    require_role(actor, Rol.INVOERDER)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        context, infra = _open(session, product_code)
        oud = find_database(infra, database_id)
        invoer = fit_to_rdbms(context.refs, _with_fixed(invoer, oud))
        draft = _checked_draft(context, infra, invoer, oud)
        (nieuw,) = draft.databases
        if draft.state != infra.state:
            audit = AuditWriter(session, actor)
            save_infrastructure(context, audit, infra, draft.state, changed_choices(oud, nieuw))
            touch_products(session, [product], actor.gebruiker_id)
        return nieuw.naam


def _series(infra: ProductInfra, database_id: int) -> tuple[DatabaseState, ...]:
    """Dezelfde database in alle omgevingen (besluit 1.26), in de volgorde O, T, A, P."""
    reeks = find_database(infra, database_id).reeks
    databases = (db for db in infra.state.databases if db.reeks == reeks)
    return tuple(sorted(databases, key=lambda db: list(Omgeving).index(db.gegevens.omgeving)))


def _without(infra: ProductInfra, weg: tuple[DatabaseState, ...]) -> InfraState:
    over = tuple(db for db in infra.state.databases if db not in weg)
    return derive_infrastructure(replace(infra.state, databases=over), infra.basis)


def database_deletion(
    factory: sessionmaker[Session], actor: Actor, product_code: str, database_id: int
) -> DatabaseDeletion:
    """Laat zien wat er met een database verdwijnt, vóór de bevestiging (FR-030, FR-048).

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        database_id: De database in één van de omgevingen.

    Returns:
        De gegevens voor de bevestigingspagina.
    """
    require_role(actor, Rol.INVOERDER)
    with factory() as session:
        _, infra = _open(session, product_code)
        weg = _series(infra, database_id)
        geraakt = {db.cluster.waarde for db in weg}
        clusters = [c for c in infra.state.clusters if c.sleutel in geraakt]
        over = {c.sleutel for c in _without(infra, weg).clusters}

        def titels(blijft: bool) -> tuple[str, ...]:
            return tuple(
                cluster_title(c, infra.basis) for c in clusters if (c.sleutel in over) is blijft
            )

        return DatabaseDeletion(
            namen=tuple(db.naam for db in weg),
            versie_teller=infra.product.versie_teller,
            verdwijnt=titels(False),
            blijft=titels(True),
        )


def delete_database(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    database_id: int,
    *,
    versie_teller: int,
) -> tuple[str, ...]:
    """FR-048, FR-030: verwijder een database in alle omgevingen en werk de clusters bij.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (minstens Invoerder).
        product_code: Het product.
        database_id: De database in één van de omgevingen.
        versie_teller: De stand van het product op het scherm (NFR-021).

    Returns:
        De namen van de verwijderde databases.

    Raises:
        NotFoundError: als de database niet bij het product hoort.
        ConflictError: als het product intussen is gewijzigd.
    """
    require_role(actor, Rol.INVOERDER)
    with change_transaction(factory) as session:
        product = open_for_change(session, product_code, versie_teller)
        context, infra = _open(session, product_code)
        weg = _series(infra, database_id)
        audit = AuditWriter(session, actor)
        gekozen = {(db.soort, db.sleutel, "") for db in weg}
        save_infrastructure(context, audit, infra, _without(infra, weg), gekozen)
        touch_products(session, [product], actor.gebruiker_id)
        return tuple(db.naam for db in weg)
