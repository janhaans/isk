"""§10.3 (A-15): versienummering van ISK-versies, alle overgangen."""

import pytest

from isk.domain.codes import VersieStatus
from isk.domain.errors import VersionError
from isk.domain.versioning import Versienummer, next_version

C, D = VersieStatus.CONCEPT, VersieStatus.DEFINITIEF


@pytest.mark.parametrize(
    ("laatste", "status", "verwacht"),
    [
        ("0.0", C, "0.1"),
        ("0.3", C, "0.4"),
        ("0.4", D, "1.0"),
        ("1.2", D, "2.0"),
        ("1.0", C, "1.1"),
        ("1.0", D, "2.0"),
        ("0.0", D, "1.0"),
    ],
)
def test_versienummer_volgens_versieschema(
    laatste: str, status: VersieStatus, verwacht: str
) -> None:
    assert str(next_version(Versienummer.parse(laatste), status)) == verwacht


def test_versienummers_zijn_te_ordenen() -> None:
    assert Versienummer(0, 9) < Versienummer(1, 0) < Versienummer(1, 10)


@pytest.mark.parametrize("tekst", ["1", "1.a", "v1.0", "1.0.0", ""])
def test_ongeldig_versienummer_geeft_fout(tekst: str) -> None:
    with pytest.raises(VersionError):
        Versienummer.parse(tekst)
