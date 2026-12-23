"""De VM-velden met veldstatus: afleiden (DR-004 t/m DR-010), overschrijven en controleren.

Een `VmState` bevat codes, geen databasesleutels. Een VM heeft geen eigenaar:
Tenant en AD_domain volgen uit alle producten die erop draaien (A-06, Q-07, besluit 1.12).
"""

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, replace

from isk.domain.codes import OMGEVINGEN_OT, Omgeving, VeldStatusCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.server_name import check_server_name
from isk.domain.derivation.tenant import derive_vm_tenant
from isk.domain.derivation.vm import (
    check_domein,
    derive_ad_domain,
    derive_alias,
    derive_domein,
    derive_omgeving,
    derive_os,
    derive_platform,
    derive_tier,
    derive_tier_block_storage,
)
from isk.domain.overrides import (
    Veld,
    accept_proposal,
    apply_choice,
    apply_derivation,
    check_override_drift,
    override,
)
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding
from isk.domain.validation.rules import (
    check_kavel_letter,
    check_os_platform,
    check_os_versie,
    check_required,
    check_tier,
    check_vm_tenant,
)

VM_AFGELEID: Mapping[str, str] = {
    "omgeving": "Omgeving",
    "tier": "Tier",
    "os": "OS",
    "tier_block_storage": "Tier_block_storage",
    "tenant": "Tenant",
    "ad_domain": "AD_domain",
}
"""Automatisch afgeleide, overschrijfbare VM-velden met hun v2-naam (FR-024)."""

VM_VAST = ("os", "omgeving", "tier")
"""Velden die na het opslaan vastliggen, net als Server_naam en de rol daarin (FR-040)."""

type Keuzes = Mapping[str, str | None]
"""Per veld uit `VM_AFGELEID` de handmatige waarde, of None voor "automatisch"."""


@dataclass(frozen=True)
class VmProduct:
    """Wat de VM-afleidingen van een product op de VM nodig hebben (A-06)."""

    product_code: str
    kavel: str | None
    tenant_ap: str | None
    tenant_ot: str | None
    regelset: Regelset


@dataclass(frozen=True)
class VmProducten:
    """De producten die op een VM draaien, het langst gekoppelde eerst; minstens één.

    De volgorde geeft geen product voorrang op de gegevens van de VM. Zij bepaalt alleen met
    welke versie van de naamgevingsconventie de naam wordt gelezen.
    """

    producten: tuple[VmProduct, ...]

    @property
    def codes(self) -> tuple[str, ...]:
        """De Product_codes."""
        return tuple(p.product_code for p in self.producten)

    @property
    def regelset(self) -> Regelset:
        """De regelset waaronder de VM is benoemd: die van het langst gekoppelde product."""
        return self.producten[0].regelset

    def tenants(self, omgeving: Omgeving | None) -> dict[str, str | None]:
        """DR-004: de tenant per product voor een omgeving.

        Args:
            omgeving: De omgeving van de VM.

        Returns:
            Per Product_code de tenant, of None.
        """
        return {
            p.product_code: derive_vm_tenant(omgeving, p.tenant_ap, p.tenant_ot)
            for p in self.producten
        }


@dataclass(frozen=True)
class VmState:
    """De velden van een VM (§6.3.4) als codes, met veldstatus voor de afleidbare velden."""

    server_naam: Veld[str] = Veld()
    omgeving: Veld[str] = Veld()
    tier: Veld[str] = Veld()
    tenant: Veld[str] = Veld()
    os: Veld[str] = Veld()
    ad_domain: Veld[str] = Veld()
    tier_block_storage: Veld[str] = Veld()
    beheer: str | None = None
    os_versie: str | None = None
    vlan: str | None = None
    platform: str | None = None
    alias: str | None = None

    @property
    def naam(self) -> str:
        """De Server_naam als tekst."""
        return self.server_naam.waarde or ""

    @property
    def omgeving_code(self) -> Omgeving | None:
        """De effectieve omgeving als code."""
        return Omgeving(self.omgeving.waarde) if self.omgeving.waarde else None


def resolve_server_naam(huidig: Veld[str], naam: str, samengesteld: str | None) -> Veld[str]:
    """DR-005, FR-025: bepaal de veldstatus van een ingevoerde Server_naam.

    Args:
        huidig: Het huidige veld (leeg bij een nieuwe VM).
        naam: De ingevoerde, genormaliseerde naam.
        samengesteld: De naam uit OS, rol, omgeving en volgnummer (DR-005), of None.

    Returns:
        Ongewijzigd bij dezelfde naam; anders `voorstel_overgenomen` of `overschreven`.
    """
    if huidig.waarde == naam:
        return huidig
    if naam == samengesteld:
        return accept_proposal(huidig, naam)
    return override(replace(huidig, afgeleide_waarde=samengesteld), naam)


def settle_name_choices(
    huidig: VmState | None, naam: str, keuzes: Keuzes, regelset: Regelset, refdata: ReferenceData
) -> dict[str, str | None]:
    """DR-005, DR-006: OS, Omgeving en Tier die uit Server_naam volgen, zijn niet overschreven.

    De gebruiker kiest ze vóór de naam, die daaruit wordt samengesteld. Levert de naam
    dezelfde waarde op, dan is het veld automatisch. Een veld dat al overschreven was, blijft
    dat tot het bewust wordt teruggezet (AR-3).

    Args:
        huidig: De opgeslagen VM, of None bij een nieuwe.
        naam: De ingevoerde Server_naam.
        keuzes: De handmatige keuzes per veld.
        regelset: Regelset waaronder de VM is benoemd (`VmProducten.regelset`).
        refdata: Actuele referentiedata.

    Returns:
        De keuzes, met None (automatisch) waar de naam dezelfde waarde geeft.
    """
    uit_naam: Keuzes = {
        "os": derive_os(derive_platform(naam, regelset, refdata), refdata),
        "omgeving": derive_omgeving(naam, regelset),
        "tier": derive_tier(naam, regelset, refdata),
    }

    def automatisch(veld: str, keuze: str | None) -> bool:
        if veld not in uit_naam or keuze != uit_naam[veld]:
            return False
        oud: Veld[str] = getattr(huidig, veld) if huidig else Veld()
        return oud.status is not VeldStatusCode.OVERSCHREVEN

    return {veld: None if automatisch(veld, k) else k for veld, k in keuzes.items()}


def _resolve_omgeving(
    veld: Veld[str], afgeleid: Omgeving | None, keuze: str | None, tabblad: str | None
) -> Veld[str]:
    nieuw = apply_choice(apply_derivation(veld, afgeleid.value if afgeleid else None), keuze)
    if nieuw.waarde is None:
        # DR-007: de naam geeft geen omgeving; die van het tabblad (of de vorige) blijft gelden.
        return override(nieuw, tabblad or veld.waarde)
    return nieuw


def derive_from_name(
    state: VmState,
    keuzes: Keuzes,
    regelset: Regelset,
    refdata: ReferenceData,
    *,
    tabblad: str | None = None,
) -> VmState:
    """Leid Omgeving, Tier, OS, Tier_block_storage, platform en alias af (DR-006/007/008/010).

    Args:
        state: De VM met de nieuwe Server_naam.
        keuzes: De handmatige keuzes per veld.
        regelset: Regelset waaronder de VM is benoemd (`VmProducten.regelset`).
        refdata: Actuele referentiedata.
        tabblad: Omgeving die geldt als de naam er geen oplevert (DR-007).

    Returns:
        De bijgewerkte VM.
    """
    platform = derive_platform(state.naam, regelset, refdata)

    def veld(naam: str, afgeleid: str | None) -> Veld[str]:
        huidig: Veld[str] = getattr(state, naam)
        return apply_choice(apply_derivation(huidig, afgeleid), keuzes.get(naam))

    return replace(
        state,
        platform=platform,
        alias=derive_alias(state.naam, regelset),
        omgeving=_resolve_omgeving(
            state.omgeving, derive_omgeving(state.naam, regelset), keuzes.get("omgeving"), tabblad
        ),
        tier=veld("tier", derive_tier(state.naam, regelset, refdata)),
        os=veld("os", derive_os(platform, refdata)),
        tier_block_storage=veld("tier_block_storage", derive_tier_block_storage(refdata)),
    )


def _shared_value(veld: Veld[str], waarden: Iterable[str | None]) -> str | None:
    """De waarde die de producten samen opleveren.

    Zijn ze het niet eens, dan houdt de VM wat zij had: een VM verhuist niet doordat een product
    wordt gekoppeld of gewijzigd (besluit 1.12). VR-019 meldt het verschil.
    """
    bekend = [w for w in waarden if w is not None]
    if veld.afgeleide_waarde in bekend:
        return veld.afgeleide_waarde
    return bekend[0] if bekend else None


def derive_from_products(state: VmState, producten: VmProducten) -> VmState:
    """AR-2: leid Tenant (DR-004) en AD_domain (DR-009) af uit de producten op de VM.

    Args:
        state: De VM met haar effectieve omgeving (AR-10).
        producten: De producten op de VM.

    Returns:
        De bijgewerkte VM; overschreven velden blijven staan (FR-026).
    """
    omgeving = state.omgeving_code
    domeinen = [
        derive_ad_domain(derive_domein(p.kavel, omgeving, p.regelset)) for p in producten.producten
    ]
    tenant = _shared_value(state.tenant, producten.tenants(omgeving).values())
    return replace(
        state,
        tenant=apply_derivation(state.tenant, tenant),
        ad_domain=apply_derivation(state.ad_domain, _shared_value(state.ad_domain, domeinen)),
    )


def derive_vm(
    state: VmState,
    keuzes: Keuzes,
    producten: VmProducten,
    refdata: ReferenceData,
    *,
    tabblad: str | None = None,
) -> VmState:
    """AR-1: bereken alle afgeleide velden van één VM en verwerk de handmatige keuzes (AR-3/4).

    Args:
        state: De VM met de nieuwe Server_naam.
        keuzes: De handmatige keuzes per veld; None betekent automatisch.
        producten: De producten op de VM.
        refdata: Actuele referentiedata.
        tabblad: Omgeving die geldt als de naam er geen oplevert (DR-007).

    Returns:
        De bijgewerkte VM.
    """
    uit_naam = derive_from_name(state, keuzes, producten.regelset, refdata, tabblad=tabblad)
    # Tenant en AD_domain volgen de effectieve omgeving, ook als die is overschreven (AR-10).
    nieuw = derive_from_products(uit_naam, producten)
    return replace(
        nieuw,
        tenant=apply_choice(nieuw.tenant, keuzes.get("tenant")),
        ad_domain=apply_choice(nieuw.ad_domain, keuzes.get("ad_domain")),
    )


def fixed_fields(state: VmState) -> frozenset[str]:
    """FR-040: de velden van een opgeslagen VM die niet meer te wijzigen zijn.

    Args:
        state: De opgeslagen VM.

    Returns:
        De velden uit `VM_VAST` met een waarde; een leeg veld mag nog worden ingevuld.
    """
    return frozenset(veld for veld in VM_VAST if getattr(state, veld).waarde is not None)


def keep_fixed(oud: VmState, nieuw: VmState) -> VmState:
    """FR-040: laat de vaste velden staan, ook als de referentiedata intussen is gewijzigd.

    Args:
        oud: De opgeslagen VM.
        nieuw: De opnieuw afgeleide VM.

    Returns:
        De nieuwe VM met de vaste velden van de opgeslagen VM.
    """
    vast = {veld: getattr(oud, veld) for veld in fixed_fields(oud)}
    return replace(nieuw, **vast)


def current_choices(state: VmState) -> dict[str, str | None]:
    """Geef de handmatige keuzes die bij een VM horen (de overschreven waarden).

    Args:
        state: De VM.

    Returns:
        Per veld de overschreven waarde, of None als het veld automatisch is.
    """
    velden: dict[str, Veld[str]] = {naam: getattr(state, naam) for naam in VM_AFGELEID}
    return {
        naam: None if veld.status is VeldStatusCode.AUTOMATISCH else veld.waarde
        for naam, veld in velden.items()
    }


def vm_waits_for(state: VmState, producten: VmProducten) -> dict[str, str]:
    """FR-022, AR-6: welke invoer ontbreekt er voor de lege automatische velden?

    Args:
        state: De VM.
        producten: De producten op de VM.

    Returns:
        Per leeg veld een tekst, bijv. `Product heeft geen Tenant_AP`.
    """
    teksten: dict[str, str] = {}
    if state.tenant.waarde is None:
        heeft_ap = any(p.tenant_ap is not None for p in producten.producten)
        in_ot = state.omgeving_code in OMGEVINGEN_OT and heeft_ap
        teksten["tenant"] = f"Product heeft geen {'Tenant_OT' if in_ot else 'Tenant_AP'}"
    if state.tier.waarde is None:
        teksten["tier"] = "Niet uit Server_naam af te leiden; kies handmatig"
    if state.os.waarde is None:
        teksten["os"] = "Niet uit Server_naam af te leiden; kies handmatig"
    if state.ad_domain.waarde is None:
        teksten["ad_domain"] = "Geen domein voor deze kavel en omgeving"
    return teksten


def _none_fits(bevindingen: Iterable[Bevinding | None]) -> Bevinding | None:
    """Een controle per product telt pas als geen enkel product op de VM eraan voldoet."""
    lijst = list(bevindingen)
    return None if None in lijst else lijst[0]


def check_vm(
    state: VmState,
    producten: VmProducten,
    refdata: ReferenceData,
    labels: Mapping[str, Mapping[str, str]],
    os_per_versie: Mapping[str, Collection[str]] | None = None,
) -> tuple[Bevinding, ...]:
    """Alle bevindingen van een VM: VR-004 t/m -007, -015, -016, -019, -020, -025, DR-009.

    Args:
        state: De VM.
        producten: De producten op de VM (kavel, tenants en regelset).
        refdata: Actuele referentiedata.
        labels: Per veld het label per code, voor de meldingen van VR-015 en VR-019.
        os_per_versie: Per OS_versie de OS'en waar zij bij hoort; None slaat VR-025 over.

    Returns:
        De bevindingen, met de Server_naam als onderdeel.
    """
    regelset = producten.regelset
    losse = [
        check_os_platform(state.platform, state.os.waarde, refdata),
        _none_fits(
            check_kavel_letter(state.naam, p.kavel, p.regelset, refdata)
            for p in producten.producten
        ),
        check_vm_tenant(
            state.tenant.waarde, producten.tenants(state.omgeving_code), labels.get("tenant", {})
        ),
    ]
    if os_per_versie is not None:
        os_codes = os_per_versie.get(state.os_versie or "", ())
        losse.append(check_os_versie(state.os_versie, state.os.waarde, os_codes, refdata))
    if state.ad_domain.waarde is None:
        losse.append(
            _none_fits(
                check_domein(p.kavel, state.omgeving_code, p.regelset, refdata)
                for p in producten.producten
            )
        )
    velden = {
        veld: waarde.waarde if isinstance(waarde, Veld) else waarde
        for veld, waarde in vars(state).items()
    }
    bevindingen = (
        *check_server_name(state.naam, state.omgeving_code, regelset.server_naam),
        *check_tier(state.alias, state.tier.waarde, refdata, labels.get("tier", {})),
        *(b for b in losse if b is not None),
        *check_required("vm", velden),
    )
    return (
        *(replace(b, onderdeel=state.naam) for b in bevindingen),
        *_drift(state, labels),
    )


def _drift(state: VmState, labels: Mapping[str, Mapping[str, str]]) -> list[Bevinding]:
    gevonden = []
    for veld, naam in VM_AFGELEID.items():
        veld_labels = labels.get(veld, {})

        def label(code: object, tabel: Mapping[str, str] = veld_labels) -> str:
            return tabel.get(str(code), str(code))

        bevinding = check_override_drift(getattr(state, veld), label)
        if bevinding is not None:
            gevonden.append(replace(bevinding, veld=veld, onderdeel=f"{state.naam}, {naam}"))
    return gevonden
