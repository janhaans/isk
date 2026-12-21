"""Hulpfuncties voor de webtests: app maken, aanmelden en CSRF-token ophalen."""

import re
from pathlib import Path

from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine

from isk.config import build_config
from isk.web.app import create_app
from isk.web.auth import DEV_SESSION_KEY

CSRF = re.compile(r'name="csrf_token" value="([^"]+)"')


def make_app(engine: Engine, tmp_path: Path, mode: str = "dev") -> Flask:
    """Maak de app op een bestaande (geseede) database."""
    config = build_config(
        {
            "auth": {"mode": mode},
            "database": {"path": str(tmp_path / "data" / "isk.sqlite")},
            "logging": {"dir": str(tmp_path / "logs")},
        },
        secret_key="test-" * 8,
    )
    app = create_app(config, engine)
    app.config["TESTING"] = True
    return app


def login(client: FlaskClient, gebruikersnaam: str) -> None:
    """Meld aan in de dev-modus (FR-131)."""
    with client.session_transaction() as sessie:
        sessie[DEV_SESSION_KEY] = gebruikersnaam


def csrf(client: FlaskClient, pad: str = "/producten") -> str:
    """Haal een CSRF-token op uit een pagina met een formulier."""
    gevonden = CSRF.search(client.get(pad).get_data(as_text=True))
    assert gevonden, f"geen CSRF-token op {pad}"
    return gevonden.group(1)
