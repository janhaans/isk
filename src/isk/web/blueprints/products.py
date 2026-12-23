"""Productschermen: overzicht (S-01), aanmaken (S-02), bewerken (S-03), verwijderen (S-12).

Zonder JavaScript werkt alles met formulier-POST (§9.1): na het kiezen van een andere kavel
ververst de knop "Tenants van deze kavel tonen" de keuzelijst Tenant_AP (FR-005). Met HTMX
gebeurt dat vanzelf en wordt alleen het formulier vervangen (FR-056).
"""

from collections.abc import Mapping

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from isk.domain.codes import Rol
from isk.domain.validation.findings import Bevinding
from isk.services.errors import ConfirmationError, ValidationFailedError
from isk.services.product_deletion import delete_product, deletion_overview
from isk.services.products import (
    TENANTVELDEN,
    ProductInvoer,
    create_product,
    current_input,
    form_options,
    get_product,
    list_products,
    normalize_input,
    revert_tenant,
    tenant_revert_preview,
    update_product,
)
from isk.web.auth import current_actor, requires_role
from isk.web.common import ACTIE_VERVERSEN, int_value, marked_fields, refused_before, sessions

bp = Blueprint("products", __name__, url_prefix="/producten")


def _invoer() -> ProductInvoer:
    form = request.form
    return ProductInvoer(
        productnaam=form.get("productnaam", ""),
        product_code=form.get("product_code", ""),
        kavel=form.get("kavel") or None,
        tenant_ap=form.get("tenant_ap") or None,
        kubernetes_cluster_ota=form.get("kubernetes_cluster_ota") or None,
        kubernetes_cluster_p=form.get("kubernetes_cluster_p") or None,
        tenant_ot=form.get("tenant_ot") or None,
    )


@bp.get("")
@requires_role(Rol.LEZER)
def index() -> str:
    """S-01: productoverzicht.

    Returns:
        De pagina.
    """
    pagina = list_products(sessions(), max(1, int_value("pagina")))
    return render_template("products/list.html", pagina=pagina)


def _render_form(
    invoer: ProductInvoer,
    context: Mapping[str, object],
    huidige_tenant: str | None = None,
    bevindingen: tuple[Bevinding, ...] = (),
) -> str:
    opties = form_options(sessions(), invoer, huidige_tenant)
    if refused_before() and not bevindingen:
        bevindingen = opties.ontbreekt
    return render_template(
        "products/form.html",
        invoer=invoer,
        opties=opties,
        bevindingen=bevindingen,
        rood=marked_fields(bevindingen),
        **context,
    )


@bp.route("/nieuw", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def new() -> Response | str:
    """S-02: product aanmaken (FR-001 t/m FR-007).

    Returns:
        Het formulier of een doorverwijzing naar het nieuwe product.
    """
    if request.method == "GET":
        return _render_form(ProductInvoer("", "", None), {"nieuw": True})
    invoer = _invoer()
    if request.form.get("actie") == ACTIE_VERVERSEN:
        return _render_form(normalize_input(invoer), {"nieuw": True})
    try:
        code = create_product(sessions(), current_actor(), invoer)
    except ValidationFailedError as exc:
        return _render_form(invoer, {"nieuw": True}, bevindingen=exc.bevindingen)
    flash(f"Product {code} is aangemaakt.", "succes")
    return redirect(url_for("products.detail", product_code=code))


@bp.get("/<product_code>")
@requires_role(Rol.LEZER)
def detail(product_code: str) -> str:
    """S-03, tabblad Algemeen: het product met veldstatus en bevindingen.

    Args:
        product_code: Het product.

    Returns:
        De pagina.
    """
    return render_template("products/detail.html", view=get_product(sessions(), product_code))


@bp.route("/<product_code>/wijzigen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def edit(product_code: str) -> Response | str:
    """S-03: product wijzigen, met impactoverzicht (FR-008) en optimistic locking (NFR-021).

    Args:
        product_code: Het product.

    Returns:
        Het formulier, het impactoverzicht of een doorverwijzing.
    """
    view = get_product(sessions(), product_code)
    huidig = view.state.tenant_ap.waarde
    context: dict[str, object] = {
        "nieuw": False,
        "view": view,
        "versie_teller": view.product.versie_teller,
    }
    if request.method == "GET":
        return _render_form(current_input(view.state), context, huidig)
    invoer = _invoer()
    context["versie_teller"] = int_value("versie_teller")
    if request.form.get("actie") == ACTIE_VERVERSEN:
        return _render_form(normalize_input(invoer), context, huidig)
    try:
        uitkomst = update_product(
            sessions(),
            current_actor(),
            product_code,
            invoer,
            versie_teller=int_value("versie_teller"),
            bevestigd=request.form.get("bevestigd") == "ja",
        )
    except ValidationFailedError as exc:
        return _render_form(invoer, context, huidig, exc.bevindingen)
    if not uitkomst.opgeslagen:
        return render_template(
            "products/impact.html", invoer=invoer, impact=uitkomst.impact, **context
        )
    flash(f"Product {uitkomst.product_code} is gewijzigd.", "succes")
    return redirect(url_for("products.detail", product_code=uitkomst.product_code))


@bp.route("/<product_code>/terugzetten", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def revert(product_code: str) -> Response | str:
    """FR-027: Tenant_AP of Tenant_OT terugzetten naar de afgeleide waarde, na bevestiging.

    Args:
        product_code: Het product.

    Returns:
        De bevestigingspagina of een doorverwijzing naar het product.
    """
    veld = request.values.get("veld", "")
    terug = url_for("products.detail", product_code=product_code)
    if request.method == "GET":
        voorbeeld = tenant_revert_preview(sessions(), current_actor(), product_code, veld)
        return render_template("revert.html", r=voorbeeld, terug=terug)
    revert_tenant(
        sessions(), current_actor(), product_code, veld, versie_teller=int_value("versie_teller")
    )
    flash(f"{TENANTVELDEN[veld]} is teruggezet.", "succes")
    return redirect(terug)


@bp.route("/<product_code>/verwijderen", methods=["GET", "POST"])
@requires_role(Rol.BEHEERDER)
def delete(product_code: str) -> Response | str:
    """S-12: product verwijderen na het typen van de Product_code (FR-100, FR-101).

    Args:
        product_code: Het product.

    Returns:
        Het overzicht of een doorverwijzing naar het productoverzicht.
    """
    if request.method == "GET":
        overzicht = deletion_overview(sessions(), current_actor(), product_code)
        return render_template("products/delete.html", overzicht=overzicht)
    try:
        overzicht = delete_product(
            sessions(),
            current_actor(),
            product_code,
            bevestiging=request.form.get("bevestiging", ""),
            versie_teller=int_value("versie_teller"),
        )
    except ConfirmationError as exc:
        overzicht = deletion_overview(sessions(), current_actor(), product_code)
        return render_template("products/delete.html", overzicht=overzicht, fout=str(exc))
    flash(f"Product {overzicht.product_code} en al zijn gegevens zijn verwijderd.", "succes")
    return redirect(url_for("products.index"))
