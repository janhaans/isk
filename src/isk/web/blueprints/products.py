"""Productschermen: overzicht (S-01), aanmaken (S-02), bewerken (S-03), verwijderen (S-12).

Zonder JavaScript werkt alles met formulier-POST (§9.1): na het kiezen van een andere kavel
ververst de knop "Tenants tonen" de keuzelijst Tenant_AP (FR-005). HTMX volgt in stap 1.4.
"""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy.orm import Session, sessionmaker
from werkzeug.wrappers import Response

from isk.domain.codes import Rol
from isk.services.errors import ConfirmationError, ValidationFailedError
from isk.services.product_deletion import delete_product, deletion_overview
from isk.services.products import (
    ProductInvoer,
    ProductView,
    create_product,
    form_options,
    get_product,
    list_products,
    update_product,
)
from isk.web.auth import current_actor, requires_role

bp = Blueprint("products", __name__, url_prefix="/producten")

ACTIE_VERVERSEN = "verversen"
"""Waarde van de knop die alleen de keuzelijsten ververst (geen opslaan)."""


def _sessions() -> sessionmaker[Session]:
    factory: sessionmaker[Session] = current_app.extensions["isk.sessions"]
    return factory


def _invoer() -> ProductInvoer:
    form = request.form
    return ProductInvoer(
        productnaam=form.get("productnaam", ""),
        product_code=form.get("product_code", ""),
        kavel=form.get("kavel") or None,
        tenant_ap=form.get("tenant_ap") or None,
        kubernetes_cluster_ota=form.get("kubernetes_cluster_ota") or None,
        kubernetes_cluster_p=form.get("kubernetes_cluster_p") or None,
    )


def _int(naam: str) -> int:
    try:
        return int(request.values.get(naam, ""))
    except ValueError:
        return 0


@bp.get("")
@requires_role(Rol.LEZER)
def index() -> str:
    """S-01: productoverzicht.

    Returns:
        De pagina.
    """
    pagina = list_products(_sessions(), max(1, _int("pagina")))
    return render_template("products/list.html", pagina=pagina)


def _render_form(
    invoer: ProductInvoer, huidige_tenant: str | None = None, **context: object
) -> str:
    opties = form_options(_sessions(), invoer.kavel, huidige_tenant)
    return render_template("products/form.html", invoer=invoer, opties=opties, **context)


@bp.route("/nieuw", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def new() -> Response | str:
    """S-02: product aanmaken (FR-001 t/m FR-007).

    Returns:
        Het formulier of een doorverwijzing naar het nieuwe product.
    """
    if request.method == "GET":
        return _render_form(ProductInvoer("", "", None), nieuw=True)
    invoer = _invoer()
    if request.form.get("actie") == ACTIE_VERVERSEN:
        return _render_form(invoer, nieuw=True)
    try:
        code = create_product(_sessions(), current_actor(), invoer)
    except ValidationFailedError as exc:
        return _render_form(invoer, nieuw=True, bevindingen=exc.bevindingen)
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
    return render_template("products/detail.html", view=get_product(_sessions(), product_code))


@bp.route("/<product_code>/wijzigen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def edit(product_code: str) -> Response | str:
    """S-03: product wijzigen, met impactoverzicht (FR-008) en optimistic locking (NFR-021).

    Args:
        product_code: Het product.

    Returns:
        Het formulier, het impactoverzicht of een doorverwijzing.
    """
    view = get_product(_sessions(), product_code)
    huidig = view.state.tenant_ap.waarde
    context: dict[str, object] = {
        "nieuw": False,
        "view": view,
        "versie_teller": view.product.versie_teller,
    }
    if request.method == "GET":
        return _render_form(_from_view(view), huidig, **context)
    invoer = _invoer()
    context["versie_teller"] = _int("versie_teller")
    if request.form.get("actie") == ACTIE_VERVERSEN:
        return _render_form(invoer, huidig, **context)
    try:
        uitkomst = update_product(
            _sessions(),
            current_actor(),
            product_code,
            invoer,
            versie_teller=_int("versie_teller"),
            bevestigd=request.form.get("bevestigd") == "ja",
        )
    except ValidationFailedError as exc:
        return _render_form(invoer, huidig, bevindingen=exc.bevindingen, **context)
    if not uitkomst.opgeslagen:
        return render_template(
            "products/impact.html", invoer=invoer, impact=uitkomst.impact, **context
        )
    flash(f"Product {uitkomst.product_code} is gewijzigd.", "succes")
    return redirect(url_for("products.detail", product_code=uitkomst.product_code))


def _from_view(view: ProductView) -> ProductInvoer:
    state = view.state
    return ProductInvoer(
        productnaam=state.productnaam,
        product_code=state.product_code,
        kavel=state.kavel,
        tenant_ap=state.tenant_ap.waarde,
        kubernetes_cluster_ota=state.kubernetes_cluster_ota,
        kubernetes_cluster_p=state.kubernetes_cluster_p,
    )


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
        overzicht = deletion_overview(_sessions(), current_actor(), product_code)
        return render_template("products/delete.html", overzicht=overzicht)
    try:
        overzicht = delete_product(
            _sessions(),
            current_actor(),
            product_code,
            bevestiging=request.form.get("bevestiging", ""),
            versie_teller=_int("versie_teller"),
        )
    except ConfirmationError as exc:
        overzicht = deletion_overview(_sessions(), current_actor(), product_code)
        return render_template("products/delete.html", overzicht=overzicht, fout=str(exc))
    flash(f"Product {overzicht.product_code} en al zijn gegevens zijn verwijderd.", "succes")
    return redirect(url_for("products.index"))
