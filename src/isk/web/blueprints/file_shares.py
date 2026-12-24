"""Tabblad File Shares van een product (S-03): tonen, toevoegen, wijzigen en delen (FR-046)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from isk.domain.codes import Omgeving, Rol
from isk.domain.validation.findings import Bevinding
from isk.services.errors import ConfirmationError, ValidationFailedError
from isk.services.file_shares import (
    FileShareInvoer,
    add_file_share,
    existing_file_share,
    get_file_share,
    list_file_shares,
    update_file_share,
)
from isk.services.sharing import (
    FILE_SHARE_SOORT,
    link_object,
    search_objects,
    unlink_object,
    unlink_preview,
)
from isk.web.auth import current_actor, requires_role
from isk.web.common import int_value, marked_fields, sessions

bp = Blueprint("file_shares", __name__, url_prefix="/producten/<product_code>/file-shares")


def _tab_url(product_code: str) -> str:
    return url_for("file_shares.index", product_code=product_code)


@bp.get("")
@requires_role(Rol.LEZER)
def index(product_code: str) -> str:
    """S-03, tabblad File Shares.

    Args:
        product_code: Het product.

    Returns:
        De pagina.
    """
    pagina = list_file_shares(sessions(), product_code)
    return render_template("file_shares/list.html", pagina=pagina)


def _form(
    product_code: str,
    invoer: FileShareInvoer,
    object_id: int | None,
    bevindingen: tuple[Bevinding, ...] = (),
    **context: object,
) -> str:
    pagina = list_file_shares(sessions(), product_code)
    context.setdefault("versie_teller", pagina.versie_teller)
    return render_template(
        "file_shares/form.html",
        pagina=pagina,
        invoer=invoer,
        object_id=object_id,
        omgevingen=list(Omgeving),
        soort=FILE_SHARE_SOORT,
        bevindingen=bevindingen,
        rood=marked_fields(bevindingen),
        **context,
    )


def _save(product_code: str, object_id: int | None) -> Response | str:
    factory, actor, teller = sessions(), current_actor(), int_value("versie_teller")
    invoer = FileShareInvoer(
        request.form.get("file_share", ""), tuple(request.form.getlist("omgevingen"))
    )
    try:
        if object_id is None:
            naam = add_file_share(factory, actor, product_code, invoer, versie_teller=teller)
        else:
            naam = update_file_share(
                factory, actor, product_code, object_id, invoer, versie_teller=teller
            )
    except ValidationFailedError as exc:
        bestaand = None
        if object_id is None:
            bestaand = existing_file_share(factory, product_code, invoer.file_share)
        # FR-042: bestaat de naam al, dan legt het formulier uit wat er kan, zonder foutmelding.
        fouten = () if bestaand else exc.bevindingen
        return _form(
            product_code,
            invoer,
            object_id,
            versie_teller=teller,
            bevindingen=fouten,
            bestaand=bestaand,
        )
    flash(f"File Share {naam} is opgeslagen.", "succes")
    return redirect(_tab_url(product_code))


@bp.route("/nieuw", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def new(product_code: str) -> Response | str:
    """FR-046: File Share toevoegen.

    Args:
        product_code: Het product.

    Returns:
        Het formulier of een doorverwijzing naar het tabblad.
    """
    if request.method == "GET":
        return _form(product_code, FileShareInvoer(), None)
    return _save(product_code, None)


@bp.route("/<int:object_id>/wijzigen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def edit(product_code: str, object_id: int) -> Response | str:
    """FR-046: File Share wijzigen; geldt voor alle gekoppelde producten (A-07).

    Args:
        product_code: Een product dat de File Share gebruikt.
        object_id: De File Share.

    Returns:
        Het formulier of een doorverwijzing naar het tabblad.
    """
    if request.method == "GET":
        return _form(product_code, get_file_share(sessions(), product_code, object_id), object_id)
    return _save(product_code, object_id)


@bp.route("/koppelen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def link(product_code: str) -> Response | str:
    """FR-046: een bestaande File Share zoeken en koppelen.

    Args:
        product_code: Het product.

    Returns:
        De zoekpagina of een doorverwijzing naar het tabblad.
    """
    if request.method == "POST":
        share = link_object(
            sessions(),
            current_actor(),
            FILE_SHARE_SOORT,
            product_code,
            int_value("object_id"),
            versie_teller=int_value("versie_teller"),
        )
        flash(f"File Share {share.naam} is gekoppeld.", "succes")
        return redirect(_tab_url(product_code))
    zoekterm = request.args.get("q", "")
    return render_template(
        "link.html",
        soort=FILE_SHARE_SOORT,
        pagina=list_file_shares(sessions(), product_code),
        zoekterm=zoekterm,
        gevonden=search_objects(
            sessions(), current_actor(), FILE_SHARE_SOORT, product_code, zoekterm
        ),
        omgeving_tab=None,
        terug=_tab_url(product_code),
        actief="file_shares",
    )


@bp.route("/<int:object_id>/ontkoppelen", methods=["GET", "POST"])
@requires_role(Rol.INVOERDER)
def unlink(product_code: str, object_id: int) -> Response | str:
    """FR-046: File Share verwijderen, of ontkoppelen als een ander product hem gebruikt.

    Args:
        product_code: Het product.
        object_id: De File Share.

    Returns:
        De bevestigingspagina of een doorverwijzing naar het tabblad.
    """
    fout = None
    if request.method == "POST":
        try:
            plan = unlink_object(
                sessions(),
                current_actor(),
                FILE_SHARE_SOORT,
                product_code,
                object_id,
                versie_teller=int_value("versie_teller"),
                verwijderen_bevestigd=request.form.get("bevestigd") == "ja",
            )
        except ConfirmationError as exc:
            fout = str(exc)
        else:
            gedaan = "verwijderd" if plan.verdwijnt else "ontkoppeld"
            flash(f"File Share {plan.naam} is {gedaan}.", "succes")
            return redirect(_tab_url(product_code))
    voorbeeld = unlink_preview(
        sessions(), current_actor(), FILE_SHARE_SOORT, product_code, object_id
    )
    return render_template(
        "unlink.html",
        soort=FILE_SHARE_SOORT,
        u=voorbeeld,
        fout=fout,
        omgeving_tab=None,
        terug=_tab_url(product_code),
    )
