"""CLI-opdrachten `isk db upgrade`, `isk seed`, `isk create-user` en `isk serve`."""

from pathlib import Path

import pytest
from click.testing import CliRunner
from flask import Flask

from isk.cli import main


@pytest.fixture
def runner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> CliRunner:
    config = tmp_path / "config.toml"
    database = (tmp_path / "data" / "isk.sqlite").as_posix()
    logs = (tmp_path / "logs").as_posix()
    config.write_text(
        f'[database]\npath = "{database}"\n[logging]\ndir = "{logs}"\n', encoding="utf-8"
    )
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
    assert "staat op migratie 0003" in upgrade.output
    seed = runner.invoke(main, ["seed"])
    assert seed.exit_code == 0, seed.output
    assert "Seed: 121 waarden toegevoegd." in seed.output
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


def test_fr132_create_user_maakt_eerste_beheerder(runner: CliRunner) -> None:
    runner.invoke(main, ["db", "upgrade"])
    result = runner.invoke(
        main, ["create-user", "DOMEIN\\beheerder", "--rol", "beheerder", "--naam", "Beheer"]
    )
    assert result.exit_code == 0, result.output
    assert "Gebruiker DOMEIN\\beheerder aangemaakt met rol Beheerder." in result.output
    tweede = runner.invoke(main, ["create-user", "domein\\BEHEERDER", "--rol", "Lezer"])
    assert "bijgewerkt met rol Lezer" in tweede.output


def test_fr132_create_user_weigert_lege_naam_en_oude_database(runner: CliRunner) -> None:
    oud = runner.invoke(main, ["create-user", "x", "--rol", "lezer"])
    assert oud.exit_code == 1
    assert "isk db upgrade" in oud.output
    runner.invoke(main, ["db", "upgrade"])
    leeg = runner.invoke(main, ["create-user", " ", "--rol", "lezer"])
    assert leeg.exit_code == 1
    assert "Gebruikersnaam moet" in leeg.output


def test_nfr033_serve_start_niet_op_verouderde_database(runner: CliRunner) -> None:
    result = runner.invoke(main, ["serve"])
    assert result.exit_code == 1
    assert "isk db upgrade" in result.output


def test_serve_start_waitress_met_de_ingestelde_threads(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    gestart: dict[str, object] = {}
    monkeypatch.setattr("waitress.serve", lambda app, **kw: gestart.update(kw))
    runner.invoke(main, ["db", "upgrade"])
    result = runner.invoke(main, ["serve"])
    assert result.exit_code == 0, result.output
    assert gestart == {"host": "127.0.0.1", "port": 8080, "threads": 8}


def test_serve_dev_gebruikt_de_ontwikkelserver(
    runner: CliRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    gestart: dict[str, object] = {}
    monkeypatch.setattr(Flask, "run", lambda self, **kw: gestart.update(kw))
    runner.invoke(main, ["db", "upgrade"])
    result = runner.invoke(main, ["serve", "--dev"])
    assert result.exit_code == 0, result.output
    assert gestart["use_reloader"] is False


def test_fr131_serve_dev_is_niet_toegestaan_in_productie(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "productie.toml"
    database = (tmp_path / "data" / "isk.sqlite").as_posix()
    config.write_text(
        f'[app]\nenv = "production"\n[auth]\nmode = "header"\n[database]\npath = "{database}"\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("ISK_CONFIG", str(config))
    monkeypatch.setenv("ISK_SECRET_KEY", "x" * 40)
    result = runner.invoke(main, ["serve", "--dev"])
    assert result.exit_code == 1
    assert "--dev is niet toegestaan" in result.output
