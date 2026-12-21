"""Tests voor het CLI-skelet (`isk --help`, `isk config`)."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from isk.cli import main


@pytest.fixture
def runner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> CliRunner:
    # Geen invloed van een config.toml of omgevingsvariabelen van de ontwikkelaar.
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ISK_CONFIG", raising=False)
    monkeypatch.delenv("ISK_SECRET_KEY", raising=False)
    return CliRunner()


def test_cli_help_toont_opdrachten(runner: CliRunner) -> None:
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "Infrastamkaart-applicatie" in result.output
    assert "config" in result.output


def test_cli_version_toont_versie(runner: CliRunner) -> None:
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert result.output.startswith("isk ")


def test_cli_onbekende_opdracht_geeft_fout(runner: CliRunner) -> None:
    result = runner.invoke(main, ["bestaat-niet"])
    assert result.exit_code != 0


def test_cli_config_toont_instellingen_zonder_geheim(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret = "geheim-" * 8
    monkeypatch.setenv("ISK_SECRET_KEY", secret)
    result = runner.invoke(main, ["config"])
    assert result.exit_code == 0
    assert "app.env = development" in result.output
    assert "secret_key = gezet" in result.output
    assert secret not in result.output


def test_cli_config_meldt_ongeldige_configuratie(runner: CliRunner, tmp_path: Path) -> None:
    (tmp_path / "config.toml").write_text('[app]\nenv = "production"\n', encoding="utf-8")
    result = runner.invoke(main, ["config"])
    assert result.exit_code == 1
    assert "ISK_SECRET_KEY ontbreekt" in result.output
