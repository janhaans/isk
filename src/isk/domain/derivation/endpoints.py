"""Endpoints van een portaal/API: DR-011 t/m DR-014 (NC-02, NC-03, NC-08, KT-04)."""

from dataclasses import dataclass

from isk.domain.codes import Omgeving, PortaalType, RegelCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.vm import derive_domein
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, onvolledig


@dataclass(frozen=True)
class EndpointBasis:
    """De invoer die alle endpointregels van één portaal/API delen.

    Attributes:
        product_code: Product_code (kleine letters).
        kavel_code: Kavel van het product (voor het domein, DR-009).
        context: Contextcode van het portaal/API (RD-05).
        portaal_type: Type van het portaal/API, of None als het nog niet gekozen is.
    """

    product_code: str | None
    kavel_code: str | None
    context: str | None
    portaal_type: PortaalType | None


def endpoint_segment(context: str | None, regelset: Regelset) -> str | None:
    """KT-04: het endpoint-segment van een context uit de regelset.

    Args:
        context: Contextcode.
        regelset: Regelset van het product.

    Returns:
        Het segment, of None.
    """
    return regelset.endpoint_segmenten.waarden.get(context) if context else None


def check_endpoint_segment(
    context: str | None, regelset: Regelset, refdata: ReferenceData
) -> Bevinding | None:
    """KT-04: bevinding Onvolledig als de regelset geen segment voor de context heeft (A-38).

    Args:
        context: Contextcode.
        regelset: Regelset van het product.
        refdata: Actuele referentiedata (labels).

    Returns:
        De bevinding, of None.
    """
    if context is None or endpoint_segment(context, regelset) is not None:
        return None
    gevonden = refdata.contexten.get(context)
    label = gevonden.label if gevonden else context
    return onvolledig(
        "KT-04", f"Geen endpoint-segment voor context {label} in de regelset van dit product"
    )


def _is_backend(context: str | None, refdata: ReferenceData) -> bool | None:
    gevonden = refdata.contexten.get(context) if context else None
    return gevonden.alleen_backend if gevonden else None


def _render_endpoint(
    code: RegelCode, basis: EndpointBasis, omgeving: Omgeving, regelset: Regelset
) -> str | None:
    segment = endpoint_segment(basis.context, regelset)
    domein = derive_domein(basis.kavel_code, omgeving, regelset)
    if not basis.product_code or segment is None or domein is None:
        return None
    return regelset.convention(code).render(
        {"product_code": basis.product_code, "context": segment, "domein": domein},
        omgeving=omgeving,
        context=basis.context,
    )


def derive_endpoint_fe(
    basis: EndpointBasis, omgeving: Omgeving, regelset: Regelset, refdata: ReferenceData
) -> str | None:
    """DR-011: leid Endpoint_FE af (NC-02, B-5).

    Args:
        basis: Product_code, kavel, context en Type van het portaal/API.
        omgeving: Omgeving van de endpointregel.
        regelset: Regelset van het product.
        refdata: Actuele referentiedata (contexten).

    Returns:
        Het endpoint in kleine letters; None bij RestAPI/SoapService, een backend-context
        of ontbrekende invoer (FR-053).
    """
    # B-5: alleen een portaal heeft een frontend; backend-contexten hebben er nooit één.
    if basis.portaal_type is not PortaalType.PORTAAL:
        return None
    if _is_backend(basis.context, refdata) is not False:
        return None
    return _render_endpoint(RegelCode.NC_02, basis, omgeving, regelset)


def derive_endpoint_be(basis: EndpointBasis, omgeving: Omgeving, regelset: Regelset) -> str | None:
    """DR-012: leid Endpoint_BE af voor alle Types en contexten (NC-03, B-5).

    Args:
        basis: Product_code, kavel en context van het portaal/API.
        omgeving: Omgeving van de endpointregel.
        regelset: Regelset van het product.

    Returns:
        Het endpoint in kleine letters, of None bij ontbrekende invoer.
    """
    return _render_endpoint(RegelCode.NC_03, basis, omgeving, regelset)


def derive_endpoint_extern_koppelvlak(
    basis: EndpointBasis, omgeving: Omgeving, regelset: Regelset, refdata: ReferenceData
) -> str | None:
    """DR-013: Endpoint_extern_koppelvlak per omgeving bij een standaardcontext (NC-08, B-6).

    Args:
        basis: Product_code en context van het portaal/API.
        omgeving: Omgeving van de endpointregel.
        regelset: Regelset van het product.
        refdata: Actuele referentiedata (contexten).

    Returns:
        Het endpoint in kleine letters; None bij een backend-context of ontbrekende invoer.
    """
    segment = endpoint_segment(basis.context, regelset)
    if _is_backend(basis.context, refdata) is not False or not basis.product_code or not segment:
        return None
    return regelset.convention(RegelCode.NC_08).render(
        {"product_code": basis.product_code, "context": segment},
        omgeving=omgeving,
        context=basis.context,
    )


def derive_endpoint_extern_koppelvlak_backend(
    basis: EndpointBasis, regelset: Regelset, refdata: ReferenceData
) -> str | None:
    """DR-014: één Endpoint_extern_koppelvlak op portaal/API-niveau bij een backend-context.

    De contextvarianten van NC-08 bepalen de waarde. B-6: Levering → `/data` en
    Verwerking → `/leveren` zijn bewust zo vastgesteld; niet "corrigeren".

    Args:
        basis: Product_code en context van het portaal/API.
        regelset: Regelset van het product.
        refdata: Actuele referentiedata (contexten).

    Returns:
        Het endpoint in kleine letters; None bij een standaardcontext of ontbrekende invoer.
    """
    segment = endpoint_segment(basis.context, regelset)
    if _is_backend(basis.context, refdata) is not True or not basis.product_code:
        return None
    values = {"product_code": basis.product_code, "context": segment or ""}
    return regelset.convention(RegelCode.NC_08).render(values, context=basis.context)
