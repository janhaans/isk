"""File Shares: toevoegen, wijzigen en delen (FR-046, A-07)."""

import pytest
from tests.integration.vm_helpers import (
    ADA,
    DEL,
    SHARE,
    Fabriek,
    audit,
    deel_share,
    maak,
    share,
    teller,
)

from isk.services.context import Actor
from isk.services.errors import NotAuthorizedError, ValidationFailedError
from isk.services.file_shares import (
    FileShareInvoer,
    add_file_share,
    get_file_share,
    list_file_shares,
    update_file_share,
)
from isk.services.sharing import FILE_SHARE_SOORT, unlink_object


def test_fr046_file_share_toevoegen_met_omgevingen(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA)
    share(seeded, invoerder, "tstada")
    rij = list_file_shares(seeded, "tstada").rijen[0]
    assert (rij.file_share, rij.omgevingen, rij.producten) == (SHARE, ("O", "P"), ("tstada",))


@pytest.mark.parametrize(
    ("naam", "omgevingen", "melding"),
    [
        (" ", ("O",), "verplicht"),
        ("x" * 261, ("O",), "langer dan"),
        ("nieuw", (), "minstens één omgeving"),
        ("nieuw", ("B",), "Onbekende omgeving"),
        (SHARE.upper(), ("O",), "bestaat al"),
    ],
)
def test_fr046_ongeldige_file_share_wordt_geweigerd(
    seeded: Fabriek, invoerder: Actor, naam: str, omgevingen: tuple[str, ...], melding: str
) -> None:
    maak(seeded, invoerder, ADA)
    share(seeded, invoerder, "tstada")
    with pytest.raises(ValidationFailedError, match=melding):
        add_file_share(
            seeded,
            invoerder,
            "tstada",
            FileShareInvoer(naam, omgevingen),
            versie_teller=teller(seeded, "tstada"),
        )


def test_a07_wijziging_geldt_voor_alle_gekoppelde_producten(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA, DEL)
    share_id = share(seeded, invoerder, "tstada")
    deel_share(seeded, invoerder, "tstdel", share_id)
    ander = teller(seeded, "tstdel")
    nieuw = FileShareInvoer(SHARE, ("T", "P"))
    for _ in range(2):  # de tweede keer verandert er niets
        update_file_share(
            seeded, invoerder, "tstada", share_id, nieuw, versie_teller=teller(seeded, "tstada")
        )
    assert get_file_share(seeded, "tstdel", share_id).omgevingen == ("T", "P")
    assert teller(seeded, "tstdel") == ander + 1
    regel = audit(seeded, "file_share")[-1]
    assert (regel.veld, regel.oude_waarde, regel.nieuwe_waarde) == ("omgeving", "O, P", "T, P")


def test_fr042_ontkoppelen_van_file_share(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA, DEL)
    share_id = share(seeded, invoerder, "tstada")
    deel_share(seeded, invoerder, "tstdel", share_id)
    for code, verdwijnt in (("tstada", False), ("tstdel", True)):
        plan = unlink_object(
            seeded,
            invoerder,
            FILE_SHARE_SOORT,
            code,
            share_id,
            versie_teller=teller(seeded, code),
            verwijderen_bevestigd=verdwijnt,
        )
        assert plan.verdwijnt is verdwijnt
        assert list_file_shares(seeded, code).rijen == ()


def test_fr133_lezer_mag_geen_file_share_toevoegen(
    seeded: Fabriek, invoerder: Actor, lezer: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    with pytest.raises(NotAuthorizedError):
        add_file_share(seeded, lezer, "tstada", FileShareInvoer("x", ("O",)), versie_teller=1)
