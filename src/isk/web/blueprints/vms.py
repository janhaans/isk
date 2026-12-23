"""Tabblad VM's van een product (S-03): tonen, toevoegen, wijzigen, terugzetten en delen.

Zonder JavaScript is er de knop "Formulier bijwerken" (FR-056, PRD 1.9); met HTMX gebeurt
hetzelfde verzoek vanzelf na een keuze en wordt alleen het formulier vervangen (§9.1, FR-056).
"""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from isk.domain.codes import Omgeving, Rol
from isk.domain.validation.findings import Bevinding
from isk.services.errors import ConfirmationError, ValidationFailedError
from isk.services.sharing import (
    VM_SOORT,
    link_object,
    search_objects,
    unlink_object,
    unlink_preview,
)
from isk.services.vms import (
    AFLEIDBARE_VELDEN,
    VmInvoer,
    add_vm,
    list_vms,
    revert_preview,
    revert_vm_field,
    update_vm,
    vm_form,
)
from isk.web.auth import current_actor, requires_role
from isk.web.common import (
    ACTIE_VERVERSEN,
    int_value,
    marked_fields,
    refused_before,
    request_value,
    sessions,
    text_value,
)

bp = Blueprint("vms", __name__, url_prefix="/producten/<product_code>/vms")


def _omgeving() -> Omgeving:
    try:
        return Omgeving(request_value("omgeving_tab"))
    except ValueError:
        return Omgeving.O


def _tab_url(product_code: str, omgeving: str) -> str:
    return url_for("vms.index", product_code=product_code, omgeving_tab=omgeving)


@bp.get("")
@requires_role(Rol.LEZER)
def index(product_code: str) -> str:
    """S-03, tabblad VM's, met een sub-tabblad per omgeving.

    Args:
        product_code: Het product.

    Returns:
        De pagina.
    """
    pagina = list_vms(sessions(), product_code, _omgeving())
    return render_template("vms/list.html", pagina=pagina)


def _invoer() -> VmInvoer:
    return VmInvoer(
        server_naam=text_value("server_naam") or "",
        alias=text_value("alias"),
        volgnummer=text_value("volgnummer"),
        gewijzigd=request.headers.get("HX-Trigger-Name"),
        gekozen_omgeving=_omgeving().value,
        keuzes={veld: text_value(veld) for veld in AFLEIDBARE_VELDEN},
        beheer=text_value("beheer"),
        os_versie=text_value("os_versie"),
        vlan=text_value("vlan"),
    )


def _render_form(
    product_code: str,
    invoer: VmInvoer | None,
    vm_id: int | None,
    fouten: tuple[Bevinding, ...] = (),
    **context: object,
) -> str:
    formulier = vm_form(sessions(), current_actor(), product_code, invoer, vm_id)
    if refused_before() and not fouten:
        fouten = formulier.ontbreekt
    rood = marked_fields((*fouten, *formulier.bevindingen))
    return render_template(
        "vms/form.html", f=formulier, soort=VM_SOORT, fouten=fouten, rood=rood, **context
    )


def _handle_form(product_code: str, vm_id: int | None) -> Response | str:
    """Verwerk het formulier: bijwerken of opslaan."""
    teller = int_value("versie_teller")
    invoer = _invoer()
    if request.form.get("actie") == ACTIE_VERVERSEN:
        return _render_form(product_code, invoer, vm_id, versie_teller=teller)
    factory, actor = sessions(), current_actor()
    try:
        if vm_id is None:
            vm = add_vm(factory, actor, product_code, invoer, versie_teller=teller)
        else:
            vm = update_vm(factory, actor, product_code, vm_id, invoer, versie_teller=teller)
    except ValidationFailedError as exc:
        return _render_form(
            product_code, invoer, vm_id, versie_teller=teller, fouten=exc.bevindingen
        )
    flash(f"VM {vm.server_naam} is opgeslagen in omgeving {vm.omgeving}.", "succes")
    return redirect(_tab_url(product_code, vm.omgeving))


@bp.route("/nieuw", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def new(product_code: str) -> Response | str:
    """FR-041: VM toevoegen; Server_naam volgt uit OS, rol, omgeving en volgnummer.

    Args:
        product_code: Het product.

    Returns:
        Het formulier of een doorverwijzing naar het tabblad.
    """
    if request.method == "GET":
        return _render_form(product_code, VmInvoer(gekozen_omgeving=_omgeving().value), None)
    return _handle_form(product_code, None)


@bp.route("/<int:object_id>/wijzigen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def edit(product_code: str, object_id: int) -> Response | str:
    """FR-024: VM wijzigen, met per afgeleid veld de keuze automatisch of handmatig.

    Args:
        product_code: Een product dat de VM gebruikt.
        object_id: De VM.

    Returns:
        Het formulier of een doorverwijzing naar het tabblad.
    """
    if request.method == "GET":
        return _render_form(product_code, None, object_id)
    return _handle_form(product_code, object_id)


@bp.route("/<int:object_id>/terugzetten", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def revert(product_code: str, object_id: int) -> Response | str:
    """FR-027, US-02.04: een overschreven veld terugzetten, na bevestiging.

    Args:
        product_code: Een product dat de VM gebruikt.
        object_id: De VM.

    Returns:
        De bevestigingspagina of een doorverwijzing naar het tabblad.
    """
    veld = request.values.get("veld", "")
    if request.method == "GET":
        voorbeeld = revert_preview(sessions(), current_actor(), product_code, object_id, veld)
        return render_template(
            "revert.html", r=voorbeeld, terug=_tab_url(product_code, voorbeeld.omgeving)
        )
    vm = revert_vm_field(
        sessions(),
        current_actor(),
        product_code,
        object_id,
        veld,
        versie_teller=int_value("versie_teller"),
    )
    flash(f"{AFLEIDBARE_VELDEN[veld]} van {vm.server_naam} is teruggezet.", "succes")
    return redirect(_tab_url(product_code, vm.omgeving))


@bp.route("/koppelen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def link(product_code: str) -> Response | str:
    """FR-042: een bestaande VM zoeken en koppelen.

    Args:
        product_code: Het product.

    Returns:
        De zoekpagina of een doorverwijzing naar het tabblad.
    """
    if request.method == "POST":
        vm = link_object(
            sessions(),
            current_actor(),
            VM_SOORT,
            product_code,
            int_value("object_id"),
            versie_teller=int_value("versie_teller"),
        )
        (omgeving,) = vm.omgevingen
        flash(f"VM {vm.naam} is gekoppeld en staat in omgeving {omgeving}.", "succes")
        return redirect(_tab_url(product_code, omgeving))
    zoekterm = request.args.get("q", "")
    pagina = list_vms(sessions(), product_code, _omgeving())
    return render_template(
        "link.html",
        soort=VM_SOORT,
        pagina=pagina,
        zoekterm=zoekterm,
        gevonden=search_objects(sessions(), current_actor(), VM_SOORT, product_code, zoekterm),
        omgeving_tab=_omgeving().value,
        terug=_tab_url(product_code, _omgeving().value),
        actief="vms",
    )


@bp.route("/<int:object_id>/ontkoppelen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def unlink(product_code: str, object_id: int) -> Response | str:
    """FR-042: VM verwijderen, of ontkoppelen als een ander product haar nog gebruikt.

    Args:
        product_code: Het product.
        object_id: De VM.

    Returns:
        De bevestigingspagina of een doorverwijzing naar het tabblad.
    """
    terug = _tab_url(product_code, _omgeving().value)
    fout = None
    if request.method == "POST":
        try:
            plan = unlink_object(
                sessions(),
                current_actor(),
                VM_SOORT,
                product_code,
                object_id,
                versie_teller=int_value("versie_teller"),
                verwijderen_bevestigd=request.form.get("bevestigd") == "ja",
            )
        except ConfirmationError as exc:
            fout = str(exc)
        else:
            gedaan = "verwijderd" if plan.verdwijnt else "ontkoppeld"
            flash(f"VM {plan.naam} is {gedaan}.", "succes")
            return redirect(terug)
    voorbeeld = unlink_preview(sessions(), current_actor(), VM_SOORT, product_code, object_id)
    return render_template(
        "unlink.html",
        soort=VM_SOORT,
        u=voorbeeld,
        fout=fout,
        omgeving_tab=_omgeving().value,
        terug=terug,
    )
