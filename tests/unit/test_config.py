"""Tests voor het laden en valideren van de configuratie (ADR-010, NFR-013)."""

from pathlib import Path

import pytest

from isk.config import (
    AppEnv,
    AuthMode,
    Config,
    ConfigError,
    build_config,
    load_config,
)

EXAMPLE_CONFIG = Path(__file__).resolve().parents[2] / "config.example.toml"
STRONG_SECRET = "x" * 48


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_adr010_zonder_bestand_gelden_ontwikkelstandaarden(tmp_path: Path) -> None:
    config = load_config(environ={}, cwd=tmp_path)
    assert config == Config()
    assert config.env is AppEnv.DEVELOPMENT
    assert config.auth.mode is AuthMode.DEV
    assert config.source is None


def test_adr010_config_toml_in_werkmap_wordt_gelezen(tmp_path: Path) -> None:
    path = _write(tmp_path, "[server]\nport = 9000\n")
    config = load_config(environ={}, cwd=tmp_path)
    assert config.server.port == 9000
    assert config.server.host == "127.0.0.1"
    assert config.source == path


def test_adr010_isk_config_gaat_voor_werkmap(tmp_path: Path) -> None:
    _write(tmp_path, "[server]\nport = 9000\n")
    other = tmp_path / "elders.toml"
    other.write_text("[server]\nport = 9100\n", encoding="utf-8")
    config = load_config(environ={"ISK_CONFIG": str(other)}, cwd=tmp_path)
    assert config.server.port == 9100


def test_adr010_ontbrekend_bestand_uit_isk_config_is_fout(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="bestaat niet"):
        load_config(environ={"ISK_CONFIG": str(tmp_path / "weg.toml")}, cwd=tmp_path)


def test_adr010_ongeldige_toml_is_fout(tmp_path: Path) -> None:
    _write(tmp_path, "[server\nport = 1")
    with pytest.raises(ConfigError, match="geen geldige TOML"):
        load_config(environ={}, cwd=tmp_path)


def test_adr010_voorbeeldconfiguratie_is_geldig_met_geheim() -> None:
    config = load_config(
        environ={"ISK_CONFIG": str(EXAMPLE_CONFIG), "ISK_SECRET_KEY": STRONG_SECRET}
    )
    assert config.env is AppEnv.PRODUCTION
    assert config.auth.mode is AuthMode.HEADER
    assert config.auth.header == "X-ISK-Remote-User"
    assert config.auth.trusted_proxies == ("127.0.0.1",)
    assert config.server.threads == 8
    assert config.backup.retention_days == 30


def test_nfr013_geheim_komt_uit_omgevingsvariabele(tmp_path: Path) -> None:
    config = load_config(environ={"ISK_SECRET_KEY": STRONG_SECRET}, cwd=tmp_path)
    assert config.secret_key == STRONG_SECRET
    assert STRONG_SECRET not in repr(config)


def test_nfr013_productie_zonder_geheim_weigert_te_starten() -> None:
    with pytest.raises(ConfigError, match="ISK_SECRET_KEY ontbreekt"):
        build_config({"app": {"env": "production"}, "auth": {"mode": "header"}})


def test_nfr013_productie_met_te_kort_geheim_is_fout() -> None:
    with pytest.raises(ConfigError, match="minstens 32 tekens"):
        build_config({"app": {"env": "production"}, "auth": {"mode": "header"}}, secret_key="kort")


def test_adr005_productie_met_dev_authenticatie_is_fout() -> None:
    with pytest.raises(ConfigError, match='auth.mode moet in productie "header"'):
        build_config({"app": {"env": "production"}}, secret_key=STRONG_SECRET)


def test_nfr013_ontwikkeling_zonder_geheim_is_toegestaan() -> None:
    assert build_config({"app": {"env": "development"}}).secret_key is None


def test_nfr013_leeg_geheim_telt_als_niet_gezet() -> None:
    assert build_config({}, secret_key="").secret_key is None


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"onbekend": {}}, "Onbekende instelling"),
        ({"server": {"poort": 80}}, r"Onbekende instelling\(en\) in \[server\]: poort"),
        ({"server": 8080}, r"\[server\] moet een sectie zijn"),
        ({"app": {"env": "test"}}, "app.env"),
        ({"auth": {"mode": "ldap"}}, "auth.mode"),
        ({"server": {"port": 0}}, "server.port = 0 is ongeldig"),
        ({"server": {"port": 70000}}, "tussen 1 en 65535"),
        ({"server": {"port": "8080"}}, "server.port moet een geheel getal"),
        ({"server": {"port": True}}, "server.port moet een geheel getal"),
        ({"server": {"threads": 0}}, "minstens 1"),
        ({"server": {"host": ""}}, "server.host moet een niet-lege tekst"),
        ({"auth": {"trusted_proxies": []}}, "trusted_proxies moet een niet-lege lijst"),
        ({"auth": {"trusted_proxies": "127.0.0.1"}}, "trusted_proxies moet een niet-lege lijst"),
        ({"auth": {"trusted_proxies": [1]}}, "trusted_proxies moet een niet-lege tekst"),
        ({"logging": {"level": "LUID"}}, "logging.level"),
        ({"backup": {"retention_days": 0}}, "backup.retention_days"),
        ({"database": {"path": 5}}, "database.path"),
    ],
)
def test_adr010_ongeldige_instelling_wordt_geweigerd(data: dict[str, object], message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        build_config(data)


def test_adr010_logniveau_is_hoofdletterongevoelig() -> None:
    assert build_config({"logging": {"level": "debug"}}).logging.level == "DEBUG"


def test_adr010_paden_worden_path_objecten() -> None:
    config = build_config(
        {
            "database": {"path": "D:/isk/data/isk.sqlite"},
            "logging": {"dir": "D:/isk/logs"},
            "backup": {"dir": "E:/backup/isk"},
        }
    )
    assert config.database.path == Path("D:/isk/data/isk.sqlite")
    assert config.logging.dir == Path("D:/isk/logs")
    assert config.backup.dir == Path("E:/backup/isk")
