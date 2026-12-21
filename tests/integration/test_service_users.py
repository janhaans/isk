"""Gebruikers: A-17 (automatisch Lezer), FR-132 (create-user), gedeactiveerde gebruiker."""

import pytest
from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import Rol
from isk.persistence.models import AuditLog, Gebruiker
from isk.services.errors import NotAuthorizedError, ServiceError
from isk.services.users import create_or_update_user, list_users, resolve_user


def test_a17_onbekende_gebruiker_wordt_lezer(seeded: sessionmaker[Session]) -> None:
    actor = resolve_user(seeded, "DOMEIN\\nieuw")
    assert actor.rol is Rol.LEZER
    assert resolve_user(seeded, "domein\\NIEUW").gebruiker_id == actor.gebruiker_id
    with seeded() as session:
        gebruiker = session.get(Gebruiker, actor.gebruiker_id)
        assert gebruiker is not None
        assert gebruiker.laatst_gezien_op is not None
        acties = session.scalars(select(AuditLog.actie).filter_by(entiteit_type="gebruiker"))
        assert acties.all() == ["aanmaken"]


def test_a17_gedeactiveerde_gebruiker_krijgt_geen_toegang(seeded: sessionmaker[Session]) -> None:
    resolve_user(seeded, "DOMEIN\\weg")
    with seeded() as session, session.begin():
        session.execute(update(Gebruiker).values(actief=False))
    with pytest.raises(NotAuthorizedError, match="gedeactiveerd"):
        resolve_user(seeded, "DOMEIN\\weg")


@pytest.mark.parametrize("naam", ["", "   ", "x" * 101])
def test_a17_ongeldige_gebruikersnaam_wordt_geweigerd(
    seeded: sessionmaker[Session], naam: str
) -> None:
    with pytest.raises(ServiceError):
        resolve_user(seeded, naam)


def test_fr132_create_user_maakt_beheerder_en_wijzigt_rol(seeded: sessionmaker[Session]) -> None:
    eerste = create_or_update_user(seeded, "DOMEIN\\beheer", Rol.BEHEERDER, "Beheerder")
    assert eerste.aangemaakt
    assert eerste.actor.rol is Rol.BEHEERDER
    tweede = create_or_update_user(seeded, "domein\\beheer", Rol.INVOERDER, "Nieuwe naam")
    assert not tweede.aangemaakt
    assert (tweede.actor.rol, tweede.actor.weergavenaam) == (Rol.INVOERDER, "Nieuwe naam")
    with seeded() as session:
        velden = session.scalars(select(AuditLog.veld).filter_by(actie="wijzigen")).all()
    assert sorted(v or "" for v in velden) == ["rol", "weergavenaam"]
    assert [a.gebruikersnaam for a in list_users(seeded)] == ["DOMEIN\\beheer"]


def test_fr132_create_user_zonder_wijziging_schrijft_geen_audit(
    seeded: sessionmaker[Session],
) -> None:
    create_or_update_user(seeded, "DOMEIN\\x", Rol.LEZER, None)
    create_or_update_user(seeded, "DOMEIN\\x", Rol.LEZER, None)
    with seeded() as session:
        assert session.scalars(select(AuditLog.actie)).all() == ["aanmaken"]
