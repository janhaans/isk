"""Loadbalancers: DR-015 t/m DR-019 (NC-04, B-8, v2 §3.5)."""

import re
from collections.abc import Iterable

from isk.domain.codes import (
    LOADBALANCER_TIERS,
    OMGEVINGEN_AP,
    Beheer,
    Keuzelijst,
    Omgeving,
    RegelCode,
    TenantSoort,
    TypeLbCode,
)
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.template import to_regex
from isk.domain.model import LoadbalancerSpec, Vm, loadbalancer_key
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, onvolledig


def derive_lb_vip_naam(
    product_code: str | None, omgeving: Omgeving, tier: str, regelset: Regelset
) -> str | None:
    """DR-015: LB_VIP_naam volgens NC-04, in kleine letters.

    Args:
        product_code: Product_code.
        omgeving: Omgeving van de loadbalancer.
        tier: Tier-code van de loadbalancer.
        regelset: Regelset van het product.

    Returns:
        Bijv. `ada-productie-fe`, of None als invoer of conventievariant ontbreekt.
    """
    if not product_code:
        return None
    return regelset.convention(RegelCode.NC_04).render(
        {"product_code": product_code}, omgeving=omgeving, tier=tier
    )


def derive_loadbalancers(
    product_code: str | None, vms: Iterable[Vm], regelset: Regelset
) -> tuple[LoadbalancerSpec, ...]:
    """DR-015: één loadbalancer per (omgeving ∈ {A, P}) × (tier ∈ {FE, BE}) met ≥ 1 VM (B-8).

    Args:
        product_code: Product_code.
        vms: De VM's die aan het product gekoppeld zijn (effectieve Tier en Omgeving).
        regelset: Regelset van het product.

    Returns:
        De af te leiden loadbalancers, gesorteerd op omgeving en tier.
    """
    combinaties = sorted(
        {
            (vm.omgeving, vm.tier)
            for vm in vms
            if vm.omgeving in OMGEVINGEN_AP and vm.tier in LOADBALANCER_TIERS
        }
    )
    return tuple(
        LoadbalancerSpec(
            afleidingssleutel=loadbalancer_key(omgeving, tier),
            omgeving=omgeving,
            tier=tier,
            lb_vip_naam=derive_lb_vip_naam(product_code, omgeving, tier, regelset),
        )
        for omgeving, tier in combinaties
        if omgeving is not None and tier is not None
    )


def _alternatives(values: Iterable[str]) -> str:
    return "(?:" + "|".join(re.escape(v) for v in sorted(set(values), key=len, reverse=True)) + ")"


def derive_lb_tier_omgeving(lb_vip_naam: str, regelset: Regelset) -> tuple[str, Omgeving] | None:
    """DR-016: Tier en Omgeving uit LB_VIP_naam via het omgekeerde NC-04-sjabloon (B-2).

    Args:
        lb_vip_naam: De (effectieve) LB_VIP_naam.
        regelset: Regelset van het product.

    Returns:
        (Tier-code, omgeving), of None als de naam niet ontleedbaar is; dan houden Tier en
        Omgeving de waarden waarmee de loadbalancer is aangemaakt (+ VR-023).
    """
    convention = regelset.convention(RegelCode.NC_04)
    patterns = {
        "product_code": ".+",
        "omgeving": _alternatives(convention.omgevingswaarden.values()),
        "tier": _alternatives(convention.tierwaarden.values()),
    }
    for variant in convention.varianten:
        match = to_regex(variant.sjabloon, patterns, convention.hoofdletters).match(
            lb_vip_naam.strip().lower()
        )
        if match is None:
            continue
        omgeving = convention.omgeving_for_value(match["omgeving"])
        tier = next(t for t, v in convention.tierwaarden.items() if v == match["tier"])
        if omgeving is not None:
            return tier, omgeving
    return None


def _greenfield_edge(tenant_ap: str, refdata: ReferenceData) -> str | None:
    for type_lb in refdata.type_lb.values():
        if type_lb.tenant_id == tenant_ap:
            return type_lb.code
    return None


def derive_type_lb(tenant_ap: str | None, refdata: ReferenceData) -> str | None:
    """DR-017: Type_LB uit de soort van Tenant_AP (B-8).

    Args:
        tenant_ap: Tenant-ID van Tenant_AP.
        refdata: Actuele referentiedata (tenants, `type_lb`).

    Returns:
        Greenfield → de Edge-waarde van die tenant (of None als die ontbreekt);
        anders de code F5; None als Tenant_AP leeg of onbekend is.
    """
    tenant = refdata.tenants.get(tenant_ap) if tenant_ap else None
    if tenant is None:
        return None
    if tenant.soort is TenantSoort.GREENFIELD:
        return _greenfield_edge(tenant.tenant_id, refdata)
    return TypeLbCode.F5.value


def check_type_lb(tenant_ap: str | None, refdata: ReferenceData) -> Bevinding | None:
    """DR-017: bevinding Onvolledig bij een Greenfield-tenant zonder gekoppelde Edge-waarde.

    Args:
        tenant_ap: Tenant-ID van Tenant_AP.
        refdata: Actuele referentiedata.

    Returns:
        De bevinding, of None.
    """
    tenant = refdata.tenants.get(tenant_ap) if tenant_ap else None
    if tenant is None or tenant.soort is not TenantSoort.GREENFIELD:
        return None
    if _greenfield_edge(tenant.tenant_id, refdata) is not None:
        return None
    return onvolledig(
        "DR-017", f"Geen Edge-loadbalancer gekoppeld aan tenant {tenant.label}", "type_lb"
    )


def derive_lb_beheer() -> Beheer:
    """DR-018: Beheer van een loadbalancer is altijd Managed (v2 §3.5).

    Returns:
        De code MANAGED.
    """
    return Beheer.MANAGED


def derive_server_poort(refdata: ReferenceData) -> str | None:
    """DR-018: Server_poort = de standaardwaarde van keuzelijst `server_poort` (beginwaarde 443).

    Args:
        refdata: Actuele referentiedata (standaardwaarden).

    Returns:
        De standaardcode, of None.
    """
    return refdata.standaardwaarden.get(Keuzelijst.SERVER_POORT)


def derive_server_pool(
    tier: str | None, omgeving: Omgeving | None, vms: Iterable[Vm]
) -> tuple[Vm, ...]:
    """DR-019: alle gekoppelde VM's met dezelfde Tier en Omgeving, gesorteerd op Server_naam.

    Args:
        tier: Effectieve Tier van de loadbalancer.
        omgeving: Effectieve Omgeving van de loadbalancer.
        vms: De VM's die aan het product gekoppeld zijn.

    Returns:
        De VM's van de Server_pool (leeg → VR-017).
    """
    if tier is None or omgeving is None:
        return ()
    return tuple(
        sorted(
            (vm for vm in vms if vm.tier == tier and vm.omgeving == omgeving),
            key=lambda vm: vm.server_naam,
        )
    )
