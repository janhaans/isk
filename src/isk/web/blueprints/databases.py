"""Tabblad Databases & clusters van een product (S-03): databases toevoegen en wijzigen.

De AG's en InnoDB Clusters op dit tabblad ontstaan vanzelf (FR-050); hun formulieren staan in
`isk.web.blueprints.derived_objects`.
"""

from collections.abc import Collection

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from isk.domain.codes import Omgeving, Rol
from isk.domain.validation.findings import Bevinding
from isk.services.databases import (
    LABELS,
    LEDEN,
    NAAMVELDEN,
    SERVER,
    add_databases,
    database_deletion,
    database_form,
    delete_database,
    update_database,
)
from isk.services.derived_objects import infra_page
from isk.services.errors import ValidationFailedError
from isk.services.infra_forms import InfraInvoer
from isk.web.auth import current_actor, requires_role
from isk.web.common import (
    ACTIE_VERVERSEN,
    int_value,
    marked_fields,
    omgeving_tab,
    refused_before,
    sessions,
    text_value,
)

bp = Blueprint("databases", __name__, url_prefix="/producten/<product_code>/databases")


def _tab_url(product_code: str) -> str:
    """Het tabblad, met de omgeving waar de gebruiker vandaan kwam."""
    return url_for("databases.index", product_code=product_code, omgeving_tab=omgeving_tab().value)


@bp.get("")
@requires_role(Rol.LEZER)
def index(product_code: str) -> str:
    """S-03, tabblad Databases & clusters, met een sub-tabblad per omgeving.

    Args:
        product_code: Het product.

    Returns:
        De pagina.
    """
    pagina = infra_page(sessions(), product_code, omgeving_tab())
    return render_template("databases/list.html", pagina=pagina)


def _invoer() -> InfraInvoer:
    """Lees het formulier.

    De servers per omgeving tellen alleen mee als ze zijn gekozen bij de huidige Database_rol en
    RDBMS; na een andere keuze horen er andere servers bij en geldt weer het voorstel.
    """
    waarden = {veld: text_value(veld) for veld in (*LABELS, *NAAMVELDEN)}
    lijsten = {}
    if request.form.get("servers_voor") == f"{waarden['database_rol']}:{waarden['rdbms']}":
        for omgeving in Omgeving:
            waarden[f"{SERVER}_{omgeving}"] = text_value(f"{SERVER}_{omgeving}")
            leden = f"{LEDEN}_{omgeving}"
            lijsten[leden] = tuple(request.form.getlist(leden))
    return InfraInvoer(waarden, lijsten)


def _render_form(
    product_code: str,
    invoer: InfraInvoer | None,
    database_id: int | None,
    fouten: Collection[Bevinding] = (),
    **context: object,
) -> str:
    formulier = database_form(sessions(), current_actor(), product_code, invoer, database_id)
    if refused_before() and not fouten:
        fouten = formulier.ontbreekt
    return render_template(
        "databases/form.html",
        f=formulier,
        fouten=fouten,
        rood=marked_fields(fouten),
        omgeving_tab=omgeving_tab().value,
        **context,
    )


def _handle_form(product_code: str, database_id: int | None) -> Response | str:
    """Verwerk het formulier: bijwerken of opslaan."""
    teller = int_value("versie_teller")
    invoer = _invoer()
    if request.form.get("actie") == ACTIE_VERVERSEN:
        return _render_form(product_code, invoer, database_id, versie_teller=teller)
    factory, actor = sessions(), current_actor()
    try:
        if database_id is None:
            namen = add_databases(factory, actor, product_code, invoer, versie_teller=teller)
            melding = f"Databases {', '.join(namen)} zijn opgeslagen."
        else:
            naam = update_database(
                factory, actor, product_code, database_id, invoer, versie_teller=teller
            )
            melding = f"Database {naam} is opgeslagen."
    except ValidationFailedError as exc:
        return _render_form(
            product_code, invoer, database_id, versie_teller=teller, fouten=exc.bevindingen
        )
    flash(melding, "succes")
    return redirect(_tab_url(product_code))


@bp.route("/nieuw", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def new(product_code: str) -> Response | str:
    """FR-048: een database toevoegen in alle vier de omgevingen.

    Args:
        product_code: Het product.

    Returns:
        Het formulier of een doorverwijzing naar het tabblad.
    """
    if request.method == "GET":
        return _render_form(product_code, None, None)
    return _handle_form(product_code, None)


@bp.route("/<int:object_id>/wijzigen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def edit(product_code: str, object_id: int) -> Response | str:
    """FR-024, FR-048: de gegevens van een database wijzigen die niet vastliggen.

    Args:
        product_code: Het product.
        object_id: De database.

    Returns:
        Het formulier of een doorverwijzing naar het tabblad.
    """
    if request.method == "GET":
        return _render_form(product_code, None, object_id)
    return _handle_form(product_code, object_id)


@bp.route("/<int:object_id>/verwijderen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def delete(product_code: str, object_id: int) -> Response | str:
    """FR-048: een database in alle omgevingen verwijderen, na bevestiging.

    Args:
        product_code: Het product.
        object_id: De database.

    Returns:
        De bevestigingspagina of een doorverwijzing naar het tabblad.
    """
    factory, actor = sessions(), current_actor()
    gevolg = database_deletion(factory, actor, product_code, object_id)
    terug = _tab_url(product_code)
    if request.method == "GET":
        return render_template("databases/delete.html", d=gevolg, terug=terug)
    teller = int_value("versie_teller")
    namen = delete_database(factory, actor, product_code, object_id, versie_teller=teller)
    flash(f"Verwijderd: {', '.join(namen)}.", "succes")
    return redirect(terug)
