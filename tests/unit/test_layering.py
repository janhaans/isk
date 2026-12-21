"""NFR-050: de domeinlaag importeert niets uit framework-, persistentie- of presentatielagen."""

import ast
from pathlib import Path

import pytest

DOMAIN_DIR = Path(__file__).resolve().parents[2] / "src" / "isk" / "domain"
DOMAIN_PACKAGE = "isk.domain"
FORBIDDEN_PREFIXES = (
    "flask",
    "sqlalchemy",
    "isk.web",
    "isk.persistence",
    "isk.pdf",
    "isk.services",
)


def _module_name(path: Path) -> str:
    relative = path.relative_to(DOMAIN_DIR).with_suffix("")
    parts = [part for part in relative.parts if part != "__init__"]
    return ".".join([DOMAIN_PACKAGE, *parts])


def _is_package(path: Path) -> bool:
    return path.name == "__init__.py"


def _resolve_relative(module: str, is_package: bool, level: int, target: str | None) -> str:
    base = module.split(".")
    # Een module zit in zijn bovenliggende pakket, een __init__ is zelf het pakket.
    anchor = base if is_package else base[:-1]
    anchor = anchor[: len(anchor) - (level - 1)]
    return ".".join([*anchor, target] if target else anchor)


def imported_modules(source: str, module: str, is_package: bool = False) -> set[str]:
    """Geef alle modules die `source` importeert, met relatieve imports volledig uitgeschreven."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            source_module = (
                _resolve_relative(module, is_package, node.level, node.module)
                if node.level
                else node.module or ""
            )
            # `from isk import web` importeert het pakket isk.web: tel ook de namen mee.
            found.add(source_module)
            found.update(f"{source_module}.{alias.name}" for alias in node.names)
    return found


def forbidden_imports(modules: set[str]) -> set[str]:
    """Geef de modules die buiten de toegestane afhankelijkheden van de domeinlaag vallen."""
    return {
        name
        for name in modules
        if any(name == prefix or name.startswith(f"{prefix}.") for prefix in FORBIDDEN_PREFIXES)
    }


def test_nfr050_domeinlaag_bestaat() -> None:
    assert (DOMAIN_DIR / "__init__.py").is_file()


@pytest.mark.parametrize(
    "path", sorted(DOMAIN_DIR.rglob("*.py")), ids=lambda p: p.relative_to(DOMAIN_DIR).as_posix()
)
def test_nfr050_domeinmodule_importeert_geen_verboden_lagen(path: Path) -> None:
    modules = imported_modules(
        path.read_text(encoding="utf-8"), _module_name(path), _is_package(path)
    )
    assert forbidden_imports(modules) == set()


@pytest.mark.parametrize(
    "source",
    [
        "import flask",
        "from flask import Flask",
        "import sqlalchemy.orm",
        "from sqlalchemy.orm import Session",
        "from isk.persistence.db import engine",
        "import isk.web.app",
        "from isk.pdf import builder",
        "from isk.services import product_service",
        "def f():\n    import flask",
        "from isk import web",
        "from ... import persistence",
        "from ...web import app",
    ],
)
def test_nfr050_verboden_import_wordt_gedetecteerd(source: str) -> None:
    modules = imported_modules(source, "isk.domain.conventions.template")
    assert forbidden_imports(modules) != set()


@pytest.mark.parametrize(
    "source",
    [
        "import re",
        "from dataclasses import dataclass",
        "from isk.domain.codes import Omgeving",
        "from . import codes",
        "from .template import render",
        "from ..web import app",
        "import flasky",
        "import sqlalchemy_utils_lookalike",
    ],
)
def test_nfr050_toegestane_import_wordt_niet_gemeld(source: str) -> None:
    modules = imported_modules(source, "isk.domain.conventions.template")
    assert forbidden_imports(modules) == set()


def test_nfr050_relatieve_import_in_pakket_wordt_goed_opgelost() -> None:
    modules = imported_modules("from ..web import app", "isk.domain", is_package=True)
    assert "isk.web" in modules
    assert forbidden_imports(modules) == {"isk.web", "isk.web.app"}


WEB_DIR = DOMAIN_DIR.parent / "web"


@pytest.mark.parametrize(
    "path", sorted(WEB_DIR.rglob("*.py")), ids=lambda p: p.relative_to(WEB_DIR).as_posix()
)
def test_nfr050_weblaag_gaat_via_services_en_niet_naar_persistentie(path: Path) -> None:
    # CLAUDE.md regel 1: web → services → persistence; routes bevatten geen databasecode.
    modules = imported_modules(path.read_text(encoding="utf-8"), "isk.web.x")
    assert {
        m for m in modules if m == "isk.persistence" or m.startswith("isk.persistence.")
    } == set()
