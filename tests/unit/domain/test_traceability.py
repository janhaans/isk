"""NFR-054: elk DR-, VR- en NC-ID uit het PRD komt voor in de domeincode en in de tests."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PRD = (ROOT / "docs" / "PRD.md").read_text(encoding="utf-8")
DOMAIN = "\n".join(
    p.read_text(encoding="utf-8") for p in (ROOT / "src" / "isk" / "domain").rglob("*.py")
)
TESTS = "\n".join(
    p.read_text(encoding="utf-8") for p in (ROOT / "tests" / "unit" / "domain").rglob("*.py")
)

DR_IDS = sorted(set(re.findall(r"^#### (DR-\d{3})", PRD, re.MULTILINE)))
VR_IDS = sorted(
    vr
    for vr, niveau in re.findall(r"^\| (VR-\d{3}) \|[^|]*\| ([^|]*) \|", PRD, re.MULTILINE)
    if niveau.strip() != "—"
)
NC_IDS = sorted(set(re.findall(r"^\| (NC-\d{2}) \|", PRD, re.MULTILINE)))


def test_nfr054_prd_bevat_de_verwachte_ids() -> None:
    assert len(DR_IDS) == 33
    assert len(VR_IDS) == 23  # VR-001 t/m VR-024 zonder het vervallen VR-019
    assert "VR-019" not in VR_IDS
    assert len(NC_IDS) == 9


@pytest.mark.parametrize("regel", [*DR_IDS, *VR_IDS, *NC_IDS])
def test_nfr054_id_komt_voor_in_domeincode(regel: str) -> None:
    assert regel in DOMAIN


@pytest.mark.parametrize("regel", [*DR_IDS, *VR_IDS])
def test_nfr054_id_heeft_tests(regel: str) -> None:
    assert f"test_{regel.replace('-', '').lower()}_" in TESTS
