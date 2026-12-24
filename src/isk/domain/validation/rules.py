"""Validatieregels voor product, VM, portaal/API en algemene velden (PRD §7.3).

VR-004 en VR-020 staan bij NC-01 in `isk.domain.conventions.server_name`, VR-015 bij de
overschrijflogica in `isk.domain.overrides`, de regels voor databases, clusters, loadbalancers
en Kubernetes in `isk.domain.validation.infrastructure`.
"""

import re
from collections.abc import Collection, Iterable, Mapping

from isk.domain.codes import AuthenticatiemiddelCode, PortaalType
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.server_name import parse_server_name
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, fout, onvolledig, waarschuwing

# VR-001 / A-02: `-` en `_` zijn scheidingstekens in conventies en mogen niet in de code.
_PRODUCT_CODE = re.compile(r"^[a-z][a-z0-9]{1,14}$")
MAX_PRODUCT_CODE = 15
# De code is deel van het webadres: `/producten/nieuw` is al een pagina en `.`/`..` zijn paden.
_ONBRUIKBARE_CODES = frozenset({".", "..", "nieuw"})
# VR-009 / A-12: voorkeursformaat van Database_suffix.
_DATABASE_SUFFIX = re.compile(r"^[A-Z0-9]{1,20}$")

REQUIRED_FOR_DEFINITIEF: Mapping[str, tuple[tuple[str, str], ...]] = {
    "product": (
        ("productnaam", "Productnaam"),
        ("product_code", "Product_code"),
        ("kavel", "Kavel"),
        ("tenant_ap", "Tenant_AP"),
    ),
    "vm": (
        ("server_naam", "Server_naam"),
        ("tier", "Tier"),
        ("omgeving", "Omgeving"),
        ("beheer", "Beheer"),
        ("os", "OS"),
        ("os_versie", "OS_versie"),
        ("tenant", "Tenant"),
        ("ad_domain", "AD_domain"),
    ),
    "database": (
        ("database_naam", "Database_naam"),
        ("database_rol", "Database_rol"),
        ("rdbms", "RDBMS"),
        ("rdbms_versie", "RDBMS_versie"),
    ),
    "portaal_api": (("naam", "Naam"), ("context", "Context"), ("type", "Type")),
}
"""FR-063: de verplichte velden per entiteit (veld, weergavenaam)."""
OPTIONAL_FIELDS = frozenset(
    {
        "tenant_ot",
        "kubernetes_cluster_ota",
        "kubernetes_cluster_p",
        "vlan",
        "database_suffix",
        "lb_vip",
        "ag_listener_vip",
    }
)
"""FR-063, §6.3: invoervelden die leeg mogen blijven; elk formulier zet er "(optioneel)" bij."""


def check_product_code(
    product_code: str, bestaande_codes: Collection[str]
) -> tuple[Bevinding, ...]:
    """VR-001: Product_code (na DR-001) is bruikbaar en uniek, en heeft bij voorkeur het formaat.

    Args:
        product_code: De genormaliseerde Product_code.
        bestaande_codes: Product_codes van de andere producten.

    Returns:
        Een Fout als de code niet op te slaan is, en/of een waarschuwing over het formaat.
    """
    if not product_code:
        return (fout("VR-001", "Product_code is verplicht", "product_code"),)
    if len(product_code) > MAX_PRODUCT_CODE:
        melding = f"Product_code is langer dan {MAX_PRODUCT_CODE} tekens."
        return (fout("VR-001", melding, "product_code"),)
    if "/" in product_code or product_code in _ONBRUIKBARE_CODES:
        melding = f"Product_code `{product_code}` is niet bruikbaar in een webadres."
        return (fout("VR-001", melding, "product_code"),)
    if product_code in {c.lower() for c in bestaande_codes}:
        return (fout("VR-001", f"Product_code `{product_code}` is al in gebruik.", "product_code"),)
    if _PRODUCT_CODE.match(product_code):
        return ()
    melding = (
        "Product_code wijkt af van het formaat: 2 tot 15 tekens, beginnend met een letter, met "
        "alleen letters en cijfers."
    )
    return (waarschuwing("VR-001", melding, "product_code"),)


def check_kavel(kavel_code: str | None, refdata: ReferenceData) -> Bevinding | None:
    """VR-002: Kavel is een actieve productkavel (B-4, B-10).

    Args:
        kavel_code: Gekozen kavel.
        refdata: Actuele referentiedata.

    Returns:
        Een Fout als de kavel ontbreekt of niet bestaat, een waarschuwing als het geen actieve
        productkavel is, of None.
    """
    if kavel_code is None:
        return fout("VR-002", "Kavel is verplicht.", "kavel")
    kavel = refdata.kavels.get(kavel_code)
    if kavel is None:
        return fout("VR-002", f"Kavel {kavel_code} bestaat niet.", "kavel")
    if not kavel.productkavel or not kavel.actief:
        return waarschuwing("VR-002", f"Kavel {kavel.label} is geen productkavel.", "kavel")
    return None


def check_tenant_ap(
    tenant_ap: str | None, kavel_code: str | None, refdata: ReferenceData
) -> Bevinding | None:
    """VR-003: Tenant_AP hoort bij de kavel en is niet van soort O&T (B-10, FR-009).

    Args:
        tenant_ap: Gekozen tenant-ID.
        kavel_code: Kavel van het product.
        refdata: Actuele referentiedata.

    Returns:
        Een Fout als de tenant niet bestaat, een waarschuwing als hij afwijkt, of None.
    """
    if tenant_ap is None or kavel_code is None:
        return None
    if any(t.tenant_id == tenant_ap for t in refdata.tenants_for_kavel(kavel_code)):
        return None
    tenant = refdata.tenants.get(tenant_ap)
    if tenant is None:
        return fout("VR-003", f"Tenant {tenant_ap} bestaat niet.", "tenant_ap")
    kavel = refdata.kavels.get(kavel_code)
    melding = f"Tenant {tenant.label} hoort niet bij kavel {kavel.label if kavel else kavel_code}."
    return waarschuwing("VR-003", melding, "tenant_ap")


def _tier_mismatch(
    alias: str | None, tier: str | None, refdata: ReferenceData, labels: Mapping[str, str]
) -> str | None:
    """De melding als een ingevulde Tier niet die van de rol is, of None."""
    rol = refdata.serverrollen.get(alias or "")
    if rol is None or rol.tier is None or tier in (None, rol.tier):
        return None
    hoort = labels.get(rol.tier, rol.tier)
    return f"Tier {labels.get(tier, tier)} past niet bij rol {alias}; daar hoort {hoort} bij."


def refuse_tier(
    alias: str | None, tier: str | None, refdata: ReferenceData, labels: Mapping[str, str]
) -> Bevinding | None:
    """VR-005: bij het invoeren horen Tier en rol bij elkaar (RD-06, besluit 1.15).

    Args:
        alias: Alias uit de Server_naam.
        tier: Effectieve Tier van de VM.
        refdata: Actuele referentiedata.
        labels: Label per Tier.

    Returns:
        Een Fout, of None.
    """
    melding = _tier_mismatch(alias, tier, refdata, labels)
    return fout("VR-005", melding, "tier") if melding else None


def check_tier(
    alias: str | None, tier: str | None, refdata: ReferenceData, labels: Mapping[str, str]
) -> tuple[Bevinding, ...]:
    """VR-005: de Tier van een opgeslagen VM is die van de rol (RD-06, B-3).

    Args:
        alias: Alias uit de Server_naam.
        tier: Effectieve Tier van de VM.
        refdata: Actuele referentiedata.
        labels: Label per Tier.

    Returns:
        Een waarschuwing, plus Onvolledig zolang de Tier van een rol zonder koppeling leeg is.
    """
    if alias is None:
        return ()
    rol = refdata.serverrollen.get(alias)
    if rol is not None and rol.tier is not None:
        afwijking = _tier_mismatch(alias, tier, refdata, labels)
        return (waarschuwing("VR-005", afwijking, "tier"),) if afwijking else ()
    melding = f"Alias {alias} heeft geen Tier-koppeling; kies de Tier handmatig."
    bevindingen = [waarschuwing("VR-005", melding, "tier")]
    if tier is None:
        bevindingen.append(onvolledig("VR-005", melding, "tier"))
    return tuple(bevindingen)


def check_os_platform(
    platform: str | None, os: str | None, refdata: ReferenceData
) -> Bevinding | None:
    """VR-006: OS past bij het platform (`MS` ↔ Windows, `LX` ↔ Ubuntu; B-3).

    Args:
        platform: Platformcode van de VM.
        os: Effectieve OS-code.
        refdata: Actuele referentiedata.

    Returns:
        Een waarschuwing, of None.
    """
    gevonden = refdata.platforms.get(platform) if platform else None
    if gevonden is None or gevonden.os is None or os is None or os == gevonden.os:
        return None
    return waarschuwing(
        "VR-006", f"Platform {platform} past niet bij OS {refdata.os_labels.get(os, os)}.", "os"
    )


def check_os_versie(
    os_versie: str | None, os: str | None, os_codes: Collection[str], refdata: ReferenceData
) -> Bevinding | None:
    """VR-025: OS_versie hoort bij het OS van de VM (RD-07, besluit 1.5).

    Args:
        os_versie: De gekozen versie.
        os: Effectieve OS-code.
        os_codes: De OS'en waarvoor deze versie in RD-07 staat.
        refdata: Actuele referentiedata (labels).

    Returns:
        Een waarschuwing, of None.
    """
    if os_versie is None or os is None or os in os_codes:
        return None
    return waarschuwing(
        "VR-025",
        f"OS_versie {os_versie} hoort niet bij OS {refdata.os_labels.get(os, os)}.",
        "os_versie",
    )


def check_kavel_letter(
    server_naam: str, kavel_code: str | None, regelset: Regelset, refdata: ReferenceData
) -> Bevinding | None:
    """VR-007: de kavel-letter in Server_naam past bij de kavel van een product.

    Args:
        server_naam: De servernaam.
        kavel_code: Kavel van het product.
        regelset: Regelset van het product (NC-01, KT-01).
        refdata: Actuele referentiedata (labels).

    Returns:
        Een waarschuwing, of None.
    """
    parts = parse_server_name(server_naam, regelset.server_naam)
    verwacht = regelset.kavel_letters.waarden.get(kavel_code) if kavel_code else None
    if parts is None or verwacht is None or parts.kavel_letter == verwacht:
        return None
    kavel = refdata.kavels.get(kavel_code or "")
    return waarschuwing(
        "VR-007",
        f"Kavel-letter {parts.kavel_letter} past niet bij kavel "
        f"{kavel.label if kavel else kavel_code} (verwacht {verwacht}).",
        "server_naam",
    )


def check_vm_tenant(
    vm_tenant: str | None, tenants: Mapping[str, str | None], labels: Mapping[str, str]
) -> Bevinding | None:
    """VR-019: een VM en alle producten erop staan in dezelfde tenant (Q-07, besluit 1.13).

    Args:
        vm_tenant: De tenant van de VM; None (nog onbekend) geeft geen bevinding.
        tenants: Per Product_code de tenant die bij de omgeving van de VM hoort; None telt niet
            mee, dan is de tenant van dat product nog onbekend of bewust "geen".
        labels: Label per tenant.

    Returns:
        Een waarschuwing, of None.
    """
    anders = {code: t for code, t in tenants.items() if t is not None and t != vm_tenant}
    if vm_tenant is None or not anders:
        return None
    lijst = ", ".join(f"{code} in {labels.get(t, t)}" for code, t in anders.items())
    return waarschuwing(
        "VR-019",
        f"De VM staat in tenant {labels.get(vm_tenant, vm_tenant)}, maar product {lijst}. Een VM "
        "en de producten erop horen in dezelfde tenant.",
        "tenant",
    )


def check_portaal_type(
    context: str | None, portaal_type: PortaalType | None, refdata: ReferenceData
) -> Bevinding | None:
    """VR-008: bij een backend-context is Type RestAPI of SoapService (B-5, besluit 1.4).

    Args:
        context: Contextcode.
        portaal_type: Gekozen Type.
        refdata: Actuele referentiedata.

    Returns:
        Een waarschuwing, of None.
    """
    gevonden = refdata.contexten.get(context) if context else None
    if gevonden is None or not gevonden.alleen_backend or portaal_type is not PortaalType.PORTAAL:
        return None
    return waarschuwing(
        "VR-008",
        f"Context {gevonden.label} wordt normaal alleen door een backend geïmplementeerd "
        "(RestAPI of SoapService).",
        "type",
    )


def normalize_database_suffix(invoer: str | None) -> str | None:
    """VR-009: normaliseer Database_suffix (spaties weg, hoofdletters; leeg wordt None).

    Args:
        invoer: De ingevoerde suffix.

    Returns:
        De genormaliseerde suffix, of None.
    """
    normaal = (invoer or "").strip().upper()
    return normaal or None


def check_database_suffix(database_suffix: str | None) -> Bevinding | None:
    """VR-009: Database_suffix bestaat bij voorkeur uit 1-20 letters en cijfers (A-12).

    Args:
        database_suffix: De genormaliseerde suffix.

    Returns:
        Een waarschuwing, of None.
    """
    if database_suffix is None or _DATABASE_SUFFIX.match(database_suffix):
        return None
    return waarschuwing(
        "VR-009",
        "Database_suffix bevat bij voorkeur alleen letters en cijfers (maximaal 20).",
        "database_suffix",
    )


def _missing(
    entiteit_type: str, velden: Mapping[str, object], extra: Iterable[tuple[str, str]]
) -> Iterable[tuple[str, str]]:
    verplicht = (*REQUIRED_FOR_DEFINITIEF[entiteit_type], *extra)
    return ((v, label) for v, label in verplicht if velden.get(v) in (None, "", (), []))


def refuse_missing(
    entiteit_type: str, velden: Mapping[str, object], extra: Iterable[tuple[str, str]] = ()
) -> tuple[Bevinding, ...]:
    """VR-016: opslaan kan pas als elk verplicht veld een waarde heeft (FR-063, besluit 1.15).

    Args:
        entiteit_type: `product`, `vm`, `database` of `portaal_api`.
        velden: Effectieve waarde per veld; None, lege tekst en lege lijst gelden als leeg.
        extra: Aanvullende verplichte velden (veld, weergavenaam).

    Returns:
        Een Fout per ontbrekend veld.
    """
    return tuple(
        fout("VR-016", f"{label} is verplicht.", veld)
        for veld, label in _missing(entiteit_type, velden, extra)
    )


def check_required(
    entiteit_type: str, velden: Mapping[str, object], extra: Iterable[tuple[str, str]] = ()
) -> tuple[Bevinding, ...]:
    """VR-016: de verplichte velden van opgeslagen gegevens zijn gevuld (FR-063, FR-064).

    Args:
        entiteit_type: `product`, `vm`, `database` of `portaal_api`.
        velden: Effectieve waarde per veld; None, lege tekst en lege lijst gelden als leeg.
        extra: Aanvullende verplichte velden (veld, weergavenaam), bijv. volgens FR-049.

    Returns:
        Een bevinding Onvolledig per ontbrekend veld.
    """
    return tuple(
        onvolledig("VR-016", f"{label} ontbreekt.", veld)
        for veld, label in _missing(entiteit_type, velden, extra)
    )


def check_obsolete_derived_object(object_label: str) -> Bevinding:
    """VR-018: een afgeleid object zonder aanmaakvoorwaarde, maar met handmatige gegevens.

    Args:
        object_label: Leesbare naam, bijv. `Loadbalancer ada-productie-fe`.

    Returns:
        De waarschuwing.
    """
    return waarschuwing(
        "VR-018",
        f"{object_label} is volgens de regels niet meer van toepassing, maar bevat handmatige "
        "gegevens. Verwijder het of laat het bewust staan.",
    )


def check_authenticatiemiddelen(codes: Collection[str]) -> Bevinding | None:
    """VR-022: "Geen" wordt niet gecombineerd met andere authenticatiemiddelen (A-40).

    Args:
        codes: De gekozen authenticatiemiddelen.

    Returns:
        Een waarschuwing, of None.
    """
    if AuthenticatiemiddelCode.GEEN not in codes or set(codes) == {AuthenticatiemiddelCode.GEEN}:
        return None
    return waarschuwing(
        "VR-022",
        "'Geen' is gekozen samen met andere authenticatiemiddelen.",
        "authenticatiemiddel",
    )


def check_convention_deviation(
    veld: str, waarde: str | None, verwacht: str | None
) -> Bevinding | None:
    """VR-023: een overschreven gegenereerde naam wijkt af van de conventie (besluit 1.4).

    Args:
        veld: v2-veldnaam, bijv. `Database_naam`.
        waarde: De overschreven waarde.
        verwacht: De afgeleide waarde volgens de regelset.

    Returns:
        Een waarschuwing, of None als de waarde gelijk is of er niets te vergelijken is.
    """
    if waarde is None or verwacht is None or waarde == verwacht:
        return None
    return waarschuwing(
        "VR-023",
        f"{veld} {waarde} wijkt af van de naamgevingsconventie (verwacht {verwacht}).",
        veld.lower(),
    )


def check_endpoint_fe(
    endpoint_fe: str | None,
    context: str | None,
    portaal_type: PortaalType | None,
    refdata: ReferenceData,
) -> Bevinding | None:
    """VR-024: Endpoint_FE is handmatig gevuld bij RestAPI/SoapService of een backend-context.

    Args:
        endpoint_fe: Effectieve Endpoint_FE.
        context: Contextcode.
        portaal_type: Type.
        refdata: Actuele referentiedata.

    Returns:
        Een waarschuwing, of None.
    """
    if not endpoint_fe:
        return None
    gevonden = refdata.contexten.get(context) if context else None
    if portaal_type is not None and portaal_type is not PortaalType.PORTAAL:
        reden = f"Type {refdata.label('portaal_type', portaal_type.value)}"
    elif gevonden is not None and gevonden.alleen_backend:
        reden = f"context {gevonden.label}"
    else:
        return None
    return waarschuwing(
        "VR-024",
        f"Endpoint_FE is ingevuld, terwijl {reden} normaal geen frontend heeft.",
        "endpoint_fe",
    )
