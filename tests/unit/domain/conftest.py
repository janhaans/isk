"""Fixtures voor de domeintests: referentiedata en regelset versie 1 volgens PRD §8."""

import copy
from typing import Any

import pytest
from tests.fixtures.beginwaarden import build_refdata, regelset_definities

from isk.domain.codes import RegelCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.registry import parse_regelset
from isk.domain.refdata import ReferenceData


@pytest.fixture(scope="session")
def refdata() -> ReferenceData:
    return build_refdata()


@pytest.fixture(scope="session")
def regelset() -> Regelset:
    return parse_regelset(regelset_definities())


@pytest.fixture
def definities() -> dict[RegelCode, tuple[int, dict[str, Any]]]:
    """Een verse, wijzigbare kopie van de definities van versie 1."""
    return copy.deepcopy(regelset_definities())
