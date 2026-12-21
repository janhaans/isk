"""CLI-opdrachten `isk db upgrade` en `isk seed` (NFR-033, FR-093)."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from isk.cli import main


@pytest.fixture
def runner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> CliRunner:
    config = tmp_path / "config.toml"
    database = (tmp_path / "data" / "isk.sqlite").as_posix()
    config.write_text(f'[database]\npath = "{database}"\n', encoding="utf-8")
    monkeypatch.setenv("ISK_CONFIG", str(config))
    monkeypatch.delenv("ISK_SECRET_KEY", raising=False)
    return CliRunner()


def test_nfr033_seed_zonder_migraties_wordt_geweigerd(runner: CliRunner) -> None:
    result = runner.invoke(main, ["seed"])
    assert result.exit_code == 1
    assert "isk db upgrade" in result.output


def test_db_upgrade_en_seed_vullen_een_nieuwe_database(runner: CliRunner) -> None:
    upgrade = runner.invoke(main, ["db", "upgrade"])
    assert upgrade.exit_code == 0, upgrade.output
    assert "staat op migratie 0001" in upgrade.output
    seed = runner.invoke(main, ["seed"])
    assert seed.exit_code == 0, seed.output
    assert "Seed: 125 waarden toegevoegd." in seed.output
    assert "naamgevingsregel_versie: 13" in seed.output


def test_fr093_tweede_seed_voegt_niets_toe(runner: CliRunner) -> None:
    runner.invoke(main, ["db", "upgrade"])
    runner.invoke(main, ["seed"])
    result = runner.invoke(main, ["seed"])
    assert result.exit_code == 0
    assert "niets toegevoegd" in result.output


def test_db_upgrade_meldt_ongeldige_configuratie(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ISK_CONFIG", str(tmp_path / "bestaat-niet.toml"))
    result = runner.invoke(main, ["db", "upgrade"])
    assert result.exit_code == 1
