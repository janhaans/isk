"""Afleidingen rond product en tenant: DR-001 t/m DR-004."""

from dataclasses import replace

from isk.domain.codes import OMGEVINGEN_OT, Omgeving, TenantSoort
from isk.domain.overrides import Veld, override
from isk.domain.refdata import ReferenceData


def normalize_product_code(invoer: str) -> str:
    """DR-001: normaliseer Product_code (spaties weg, kleine letters; v2 §3.2, B-5).

    Args:
        invoer: De ingevoerde Product_code.

    Returns:
        De genormaliseerde code; leeg als de invoer leeg is (VR-001 meldt dat).
    """
    return invoer.strip().lower()


def derive_tenant_ap(kavel_code: str | None, refdata: ReferenceData) -> str | None:
    """DR-002: voorselectie van Tenant_AP als de kavel precies één tenant heeft (A-03, B-10).

    Args:
        kavel_code: Kavel van het product.
        refdata: Actuele referentiedata (koppeltabel kavel ↔ tenant).

    Returns:
        Het tenant-ID, of None bij geen of meerdere tenants (de keuze is dan aan de gebruiker).
    """
    if kavel_code is None:
        return None
    tenants = refdata.tenants_for_kavel(kavel_code)
    return tenants[0].tenant_id if len(tenants) == 1 else None


def derive_tenant_ot(tenant_ap: str | None, refdata: ReferenceData) -> str | None:
    """DR-003: leid Tenant_OT af uit de soort van Tenant_AP (v2 §3.2, B-10).

    Args:
        tenant_ap: Tenant-ID van Tenant_AP.
        refdata: Actuele referentiedata.

    Returns:
        Landingzone → de O&T-tenant; Greenfield → Tenant_AP; anders None.
    """
    tenant = refdata.tenants.get(tenant_ap) if tenant_ap else None
    if tenant is None:
        return None
    if tenant.soort is TenantSoort.GREENFIELD:
        return tenant.tenant_id
    if tenant.soort is TenantSoort.LANDINGZONE:
        ot = refdata.ot_tenant()
        return ot.tenant_id if ot else None
    return None


def derive_vm_tenant(
    omgeving: Omgeving | None, tenant_ap: str | None, tenant_ot: str | None
) -> str | None:
    """DR-004: Tenant van een VM uit de tenants van het eigenaar-product (A-06, Q-07).

    Args:
        omgeving: Omgeving van de VM.
        tenant_ap: Tenant_AP van het eigenaar-product.
        tenant_ot: Tenant_OT van het eigenaar-product.

    Returns:
        O/T → Tenant_OT; A/P → Tenant_AP; None als de omgeving onbekend is.
    """
    if omgeving is None:
        return None
    return tenant_ot if omgeving in OMGEVINGEN_OT else tenant_ap


def resolve_tenant_ap(veld: Veld[str], gekozen: str | None, afgeleid: str | None) -> Veld[str]:
    """DR-002 met FR-009: verwerk de keuze voor Tenant_AP tegen de voorselectie.

    - Kiest de gebruiker een andere waarde dan er stond, dan is die waarde overschreven, tenzij
      ze gelijk is aan de voorselectie (dan blijft het veld automatisch); leegmaken zet het
      veld terug naar de voorselectie.
    - Blijft de keuze gelijk, dan blijft de waarde staan, ook na een kavelwissel (FR-009); alleen
      een leeg veld wordt met de voorselectie gevuld (DR-002: "en is Tenant_AP leeg").

    Args:
        veld: Het huidige veld (leeg `Veld()` bij een nieuw product).
        gekozen: De tenant die de gebruiker heeft gekozen (of liet staan).
        afgeleid: De voorselectie volgens DR-002 voor de (nieuwe) kavel.

    Returns:
        Het nieuwe veld.
    """
    if gekozen != veld.waarde:
        if gekozen is None or gekozen == afgeleid:
            return Veld(waarde=afgeleid, afgeleide_waarde=afgeleid)
        return override(replace(veld, afgeleide_waarde=afgeleid), gekozen)
    if veld.waarde is None:
        return Veld(waarde=afgeleid, afgeleide_waarde=afgeleid)
    return replace(veld, afgeleide_waarde=afgeleid)
