"""Referentiewaarden van een VM en omzetting tussen ORM-rij en `VmState` (§6.3.4)."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from isk.domain.codes import Omgeving
from isk.domain.vm_state import VmState
from isk.persistence import models as orm
from isk.persistence.repositories.veldstatus import load_rows, to_field

ENTITEIT = "vm"
VELDEN_MET_STATUS = (
    "server_naam",
    "omgeving",
    "tier",
    "tenant",
    "os",
    "ad_domain",
    "tier_block_storage",
)
"""VM-velden met een rij in `veldstatus` (§6.4)."""


@dataclass(frozen=True)
class RefItem:
    """Een referentiewaarde zoals een keuzelijst haar toont."""

    id: int
    code: str
    label: str
    actief: bool
    ouder: str | None = None
    """Code van het OS bij een OS_versie, of van het RDBMS bij een versie of licentie."""


@dataclass(frozen=True)
class VmRefs:
    """Referentiewaarden per VM-veld, inclusief gedeactiveerde (FR-090)."""

    lijsten: Mapping[str, tuple[RefItem, ...]]

    def items(self, veld: str) -> tuple[RefItem, ...]:
        """Geef de waarden van een veld in volgorde.

        Args:
            veld: Bijv. `tier` of `os_versie`.

        Returns:
            De waarden; leeg voor een veld zonder referentielijst.
        """
        return self.lijsten.get(veld, ())

    def find(self, veld: str, code: str | None, ouder: str | None = None) -> RefItem | None:
        """Zoek een waarde op code.

        Args:
            veld: Het veld.
            code: De code, of None.
            ouder: Voor `os_versie`: het OS.

        Returns:
            De waarde, of None. Een versie van een ander OS telt ook (VR-025), maar een versie
            van het gevraagde OS gaat voor.
        """
        gevonden = [i for i in self.items(veld) if i.code == code]
        return next((i for i in gevonden if i.ouder == ouder), gevonden[0] if gevonden else None)

    def os_per_versie(self) -> dict[str, frozenset[str]]:
        """Geef per OS_versie de OS'en waar zij bij hoort (VR-025).

        Returns:
            De OS-codes per versiecode.
        """
        versies = self.items("os_versie")
        return {
            v.code: frozenset(i.ouder for i in versies if i.code == v.code and i.ouder)
            for v in versies
        }

    def id(self, veld: str, code: str | None, ouder: str | None = None) -> int | None:
        """Geef de databasesleutel bij een code.

        Args:
            veld: Het veld.
            code: De code, of None.
            ouder: Voor `os_versie`: het OS.

        Returns:
            De sleutel, of None als de code leeg of onbekend is.
        """
        item = self.find(veld, code, ouder)
        return item.id if item else None

    def labels(self) -> dict[str, dict[str, str]]:
        """Geef per veld het label per code.

        Returns:
            De labels.
        """
        return {veld: {i.code: i.label for i in items} for veld, items in self.lijsten.items()}


def load_vm_refs(session: Session) -> VmRefs:
    """Laad de referentiewaarden waarnaar een VM verwijst.

    Args:
        session: Open sessie.

    Returns:
        De waarden per veld.
    """
    os_codes = {o.id: o.code for o in session.scalars(select(orm.Os))}
    return VmRefs(
        {
            "omgeving": load_choice_list(session, "omgeving"),
            "beheer": load_choice_list(session, "beheer"),
            "tier_block_storage": load_choice_list(session, "tier_block_storage"),
            "tier": load_tiers(session),
            "tenant": tuple(
                RefItem(t.id, t.tenant_id, f"{t.tenant_id} {t.naam}", t.actief)
                for t in session.scalars(select(orm.Tenant).order_by(orm.Tenant.tenant_id))
            ),
            "os": tuple(
                RefItem(o.id, o.code, o.label, o.actief)
                for o in session.scalars(select(orm.Os).order_by(orm.Os.volgorde))
            ),
            "os_versie": tuple(
                RefItem(v.id, v.code, v.label, v.actief, os_codes[v.os_id])
                for v in session.scalars(select(orm.OsVersie).order_by(orm.OsVersie.volgorde))
            ),
            "platform": tuple(
                RefItem(p.id, p.code, f"{p.code} - {p.omschrijving}", p.actief)
                for p in session.scalars(select(orm.Platform).order_by(orm.Platform.volgorde))
            ),
            "alias": tuple(
                RefItem(r.id, r.alias, f"{r.alias} - {r.rol}", r.actief)
                for r in session.scalars(select(orm.Serverrol).order_by(orm.Serverrol.volgorde))
            ),
        }
    )


def load_tiers(session: Session) -> tuple[RefItem, ...]:
    """Laad de Tiers (RD-11).

    Args:
        session: Open sessie.

    Returns:
        De waarden in volgorde, inclusief gedeactiveerde.
    """
    tiers = session.scalars(select(orm.Tier).order_by(orm.Tier.volgorde))
    return tuple(RefItem(t.id, t.code, t.label, t.actief) for t in tiers)


def load_choice_list(session: Session, lijst: str) -> tuple[RefItem, ...]:
    """Laad één eenvoudige keuzelijst (RD-12).

    Args:
        session: Open sessie.
        lijst: Naam van de lijst, bijv. `beheer`.

    Returns:
        De waarden in volgorde, inclusief gedeactiveerde.
    """
    waarden = session.scalars(
        select(orm.KeuzelijstWaarde).filter_by(lijst=lijst).order_by(orm.KeuzelijstWaarde.volgorde)
    )
    return tuple(RefItem(w.id, w.code, w.label, w.actief) for w in waarden)


def load_vm_states(session: Session, vms: Iterable[orm.Vm], refs: VmRefs) -> dict[int, VmState]:
    """Zet VM-rijen met hun veldstatussen om naar domeinobjecten (één query voor alle VM's).

    Args:
        session: Open sessie.
        vms: De rijen.
        refs: Referentiewaarden.

    Returns:
        De stand per VM-ID.
    """
    rijen = list(vms)
    statussen = load_rows(session, ENTITEIT, [v.id for v in rijen])
    codes = {
        veld: {i.id: i.code for i in items}
        for veld, items in refs.lijsten.items()
        if veld not in {"omgeving", "alias"}
    }

    def code(veld: str, sleutel: int | None) -> str | None:
        return None if sleutel is None else codes[veld].get(sleutel)

    def state(vm: orm.Vm) -> VmState:
        waarden = {
            "server_naam": vm.server_naam,
            "omgeving": vm.omgeving,
            "tier": code("tier", vm.tier_id),
            "tenant": code("tenant", vm.tenant_id),
            "os": code("os", vm.os_id),
            "ad_domain": vm.ad_domain,
            "tier_block_storage": code("tier_block_storage", vm.tier_block_storage_id),
        }
        velden = {v: to_field(statussen.get((vm.id, v)), w) for v, w in waarden.items()}
        return VmState(
            **velden,
            beheer=code("beheer", vm.beheer_id),
            os_versie=code("os_versie", vm.os_versie_id),
            vlan=vm.vlan,
            platform=code("platform", vm.platform_id),
            alias=vm.alias,
        )

    return {vm.id: state(vm) for vm in rijen}


def apply_vm_state(vm: orm.Vm, state: VmState, refs: VmRefs) -> None:
    """Schrijf een stand naar de kolommen van een VM-rij (de veldstatus gaat apart).

    Args:
        vm: De rij.
        state: De gecontroleerde stand.
        refs: Referentiewaarden.

    Raises:
        ValueError: als een verplichte waarde ontbreekt (de service controleert dit vooraf).
    """
    storage_id = refs.id("tier_block_storage", state.tier_block_storage.waarde)
    if storage_id is None or state.omgeving.waarde is None:
        raise ValueError("Omgeving of Tier_block_storage ontbreekt na controle.")
    vm.server_naam = state.naam
    vm.omgeving = Omgeving(state.omgeving.waarde).value
    vm.tier_id = refs.id("tier", state.tier.waarde)
    vm.tenant_id = refs.id("tenant", state.tenant.waarde)
    vm.os_id = refs.id("os", state.os.waarde)
    vm.os_versie_id = refs.id("os_versie", state.os_versie, state.os.waarde)
    vm.ad_domain = state.ad_domain.waarde
    vm.tier_block_storage_id = storage_id
    vm.beheer_id = refs.id("beheer", state.beheer)
    vm.vlan = state.vlan
    vm.platform_id = refs.id("platform", state.platform)
    vm.alias = state.alias
