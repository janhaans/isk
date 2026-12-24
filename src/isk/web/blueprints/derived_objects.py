"""Tabblad Loadbalancers, en de formulieren van loadbalancers en clusters (S-03).

Deze objecten ontstaan vanzelf (FR-030); hier worden ze aangevuld, overschreven, teruggezet of
opgeruimd. Terugzetten geldt ook voor de velden van een database.
"""

from collections.abc import Collection

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from isk.domain.codes import Rol
from isk.domain.validation.findings import Bevinding
from isk.services.derived_objects import (
    delete_object,
    field_revert_preview,
    infra_page,
    object_form,
    revert_object_field,
    update_object,
)
from isk.services.errors import ValidationFailedError
from isk.services.infra_forms import InfraInvoer
from isk.web.auth import current_actor, requires_role
from isk.web.common import int_value, marked_fields, omgeving_tab, sessions

bp = Blueprint("derived_objects", __name__, url_prefix="/producten/<product_code>")
LIJSTVELDEN = ("server_pool", "cluster_members", "databases")
SOORTEN = "any(loadbalancer, availability_group, innodb_cluster)"


def _omgeving(soort: str) -> str | None:
    """De omgeving waar de gebruiker vandaan kwam; het tabblad Loadbalancers kent er geen."""
    return None if soort == "loadbalancer" else omgeving_tab().value


def _tab_url(product_code: str, soort: str) -> str:
    if soort == "loadbalancer":
        return url_for("derived_objects.loadbalancers", product_code=product_code)
    return url_for("databases.index", product_code=product_code, omgeving_tab=_omgeving(soort))


@bp.get("/loadbalancers")
@requires_role(Rol.LEZER)
def loadbalancers(product_code: str) -> str:
    """S-03, tabblad Loadbalancers (FR-047).

    Args:
        product_code: Het product.

    Returns:
        De pagina.
    """
    pagina = infra_page(sessions(), product_code)
    return render_template("loadbalancers/list.html", pagina=pagina)


def _render_form(
    product_code: str,
    doel: tuple[str, int],
    invoer: InfraInvoer | None = None,
    fouten: Collection[Bevinding] = (),
    **context: object,
) -> str:
    formulier = object_form(sessions(), current_actor(), product_code, doel, invoer)
    return render_template(
        "derived_objects/form.html",
        f=formulier,
        fouten=fouten,
        rood=marked_fields(fouten),
        terug=_tab_url(product_code, formulier.soort),
        omgeving_tab=_omgeving(formulier.soort),
        **context,
    )


@bp.route(f"/<{SOORTEN}:soort>/<int:object_id>/wijzigen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def edit(product_code: str, soort: str, object_id: int) -> Response | str:
    """FR-024: een loadbalancer of cluster aanvullen of overschrijven.

    Args:
        product_code: Het product.
        soort: De soort.
        object_id: Het object.

    Returns:
        Het formulier of een doorverwijzing naar het tabblad.
    """
    doel = (soort, object_id)
    if request.method == "GET":
        return _render_form(product_code, doel)
    form, teller = request.form, int_value("versie_teller")
    lijsten = {veld: tuple(form.getlist(veld)) for veld in LIJSTVELDEN}
    invoer = InfraInvoer(form.to_dict(), lijsten)
    try:
        titel = update_object(
            sessions(), current_actor(), product_code, doel, invoer, versie_teller=teller
        )
    except ValidationFailedError as exc:
        return _render_form(
            product_code, doel, invoer, fouten=exc.bevindingen, versie_teller=teller
        )
    flash(f"{titel} is opgeslagen.", "succes")
    return redirect(_tab_url(product_code, soort))


@bp.route(f"/<{SOORTEN}:soort>/<int:object_id>/verwijderen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def delete(product_code: str, soort: str, object_id: int) -> Response | str:
    """FR-030: een onderdeel opruimen dat volgens de regels niet meer nodig is.

    Args:
        product_code: Het product.
        soort: De soort.
        object_id: Het object.

    Returns:
        De bevestigingspagina of een doorverwijzing naar het tabblad.
    """
    doel = (soort, object_id)
    if request.method == "GET":
        formulier = object_form(sessions(), current_actor(), product_code, doel)
        terug = _tab_url(product_code, soort)
        return render_template("derived_objects/delete.html", f=formulier, terug=terug)
    titel = delete_object(
        sessions(), current_actor(), product_code, doel, versie_teller=int_value("versie_teller")
    )
    flash(f"{titel} is verwijderd.", "succes")
    return redirect(_tab_url(product_code, soort))


@bp.route(
    "/<any(database, loadbalancer, availability_group, innodb_cluster):soort>"
    "/<int:object_id>/terugzetten",
    methods=["GET", "POST"],
)
@requires_role(Rol.INVOERDER)
def revert(product_code: str, soort: str, object_id: int) -> Response | str:
    """FR-027, US-02.04: een overschreven veld terugzetten, na bevestiging.

    Args:
        product_code: Het product.
        soort: De soort.
        object_id: Het object.

    Returns:
        De bevestigingspagina of een doorverwijzing naar het tabblad.
    """
    doel = (soort, object_id)
    veld = request.values.get("veld", "")
    if request.method == "GET":
        voorbeeld = field_revert_preview(sessions(), current_actor(), product_code, doel, veld)
        terug = _tab_url(product_code, soort)
        return render_template("revert.html", r=voorbeeld, terug=terug)
    titel = revert_object_field(
        sessions(),
        current_actor(),
        product_code,
        doel,
        veld,
        versie_teller=int_value("versie_teller"),
    )
    flash(f"{titel} is bijgewerkt.", "succes")
    return redirect(_tab_url(product_code, soort))
