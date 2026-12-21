"""FR-060 / FR-074: bevindingniveaus en de blokkade van opslaan en definitief publiceren."""

from isk.domain.validation.findings import (
    can_publish_definitief,
    can_save,
    fout,
    onvolledig,
    waarschuwing,
)

W = waarschuwing("VR-004", "w")


def test_fr060_opslaan_mag_zonder_fout() -> None:
    assert can_save([W, onvolledig("VR-016", "o")])


def test_fr060_fout_blokkeert_opslaan() -> None:
    assert not can_save([W, fout("VR-001", "f")])


def test_fr074_definitief_na_bevestiging_van_alle_waarschuwingen() -> None:
    assert can_publish_definitief([W, W], bevestigde_waarschuwingen=2)
    assert can_publish_definitief([], bevestigde_waarschuwingen=0)


def test_fr074_onvolledig_of_onbevestigde_waarschuwing_blokkeert_definitief() -> None:
    assert not can_publish_definitief([onvolledig("VR-016", "o")], bevestigde_waarschuwingen=0)
    assert not can_publish_definitief([fout("VR-001", "f")], bevestigde_waarschuwingen=0)
    assert not can_publish_definitief([W, W], bevestigde_waarschuwingen=1)
