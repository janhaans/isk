"""Gebruikers: bepalen wie er werkt en de eerste beheerder aanmaken (FR-130 t/m FR-132, A-17)."""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import AuditActie, Rol
from isk.persistence.db import transaction, utcnow
from isk.persistence.models import Gebruiker
from isk.persistence.repositories.gebruiker import add_user, get_by_username
from isk.services.audit import AuditDoel, AuditWriter
from isk.services.context import Actor
from isk.services.errors import NotAuthorizedError, ServiceError

LAATST_GEZIEN_INTERVAL = timedelta(minutes=15)
"""`laatst_gezien_op` wordt hooguit zo vaak bijgewerkt, zodat lezen geen schrijfverkeer geeft."""
MAX_GEBRUIKERSNAAM = 100


@dataclass(frozen=True)
class UserResult:
    """Uitkomst van `create_or_update_user`."""

    actor: Actor
    aangemaakt: bool


def _actor(gebruiker: Gebruiker) -> Actor:
    return Actor(gebruiker.id, gebruiker.gebruikersnaam, gebruiker.weergavenaam, Rol(gebruiker.rol))


def _doel(gebruiker: Gebruiker) -> AuditDoel:
    return AuditDoel("gebruiker", gebruiker.id, gebruiker.gebruikersnaam)


def _validate_username(gebruikersnaam: str) -> str:
    naam = gebruikersnaam.strip()
    if not naam or len(naam) > MAX_GEBRUIKERSNAAM:
        raise ServiceError(f"Gebruikersnaam moet 1 tot {MAX_GEBRUIKERSNAAM} tekens lang zijn.")
    return naam


def _create(session: Session, naam: str, weergavenaam: str, rol: Rol) -> Gebruiker:
    gebruiker = add_user(session, naam, weergavenaam, rol)
    audit = AuditWriter(session, _actor(gebruiker))
    audit.record(AuditActie.AANMAKEN, _doel(gebruiker), nieuwe_waarde=rol.value)
    return gebruiker


def resolve_user(factory: sessionmaker[Session], gebruikersnaam: str) -> Actor:
    """A-17: geef de gebruiker bij een geauthenticeerde naam; een onbekende wordt Lezer.

    Args:
        factory: Sessiefabriek.
        gebruikersnaam: De naam uit de header van IIS of uit de dev-modus.

    Returns:
        De gebruiker.

    Raises:
        NotAuthorizedError: als de gebruiker gedeactiveerd is.
        ServiceError: bij een ongeldige gebruikersnaam.
    """
    naam = _validate_username(gebruikersnaam)
    with transaction(factory) as session:
        gebruiker = get_by_username(session, naam)
        if gebruiker is None:
            gebruiker = _create(session, naam, naam, Rol.LEZER)
        if not gebruiker.actief:
            raise NotAuthorizedError("Uw account is gedeactiveerd.")
        nu = utcnow()
        gezien = gebruiker.laatst_gezien_op
        if gezien is None or nu - gezien > LAATST_GEZIEN_INTERVAL:
            gebruiker.laatst_gezien_op = nu
        return _actor(gebruiker)


def create_or_update_user(
    factory: sessionmaker[Session], gebruikersnaam: str, rol: Rol, weergavenaam: str | None
) -> UserResult:
    r"""FR-132: maak een gebruiker aan of geef een bestaande gebruiker een rol (`isk create-user`).

    De CLI heeft geen ingelogde gebruiker; de auditregel staat daarom op naam van de gebruiker
    zelf.

    Args:
        factory: Sessiefabriek.
        gebruikersnaam: Bijv. `DOMEIN\beheerder`.
        rol: De rol.
        weergavenaam: Naam voor weergave; standaard de gebruikersnaam.

    Returns:
        De gebruiker en of hij nieuw is.

    Raises:
        ServiceError: bij een ongeldige gebruikersnaam.
    """
    naam = _validate_username(gebruikersnaam)
    with transaction(factory) as session:
        gebruiker = get_by_username(session, naam)
        if gebruiker is None:
            nieuw = _create(session, naam, weergavenaam or naam, rol)
            return UserResult(_actor(nieuw), aangemaakt=True)
        audit = AuditWriter(session, _actor(gebruiker))
        if gebruiker.rol != rol.value:
            audit.record(
                AuditActie.WIJZIGEN,
                _doel(gebruiker),
                veld="rol",
                oude_waarde=gebruiker.rol,
                nieuwe_waarde=rol.value,
            )
            gebruiker.rol = rol.value
        if weergavenaam and weergavenaam != gebruiker.weergavenaam:
            audit.record(
                AuditActie.WIJZIGEN,
                _doel(gebruiker),
                veld="weergavenaam",
                oude_waarde=gebruiker.weergavenaam,
                nieuwe_waarde=weergavenaam,
            )
            gebruiker.weergavenaam = weergavenaam
        gebruiker.actief = True
        return UserResult(_actor(gebruiker), aangemaakt=False)


def list_users(factory: sessionmaker[Session]) -> list[Actor]:
    """Geef alle actieve gebruikers, op naam (keuzelijst van de dev-modus, FR-131).

    Args:
        factory: Sessiefabriek.

    Returns:
        De gebruikers.
    """
    with factory() as session:
        gebruikers = session.scalars(
            select(Gebruiker).filter_by(actief=True).order_by(Gebruiker.gebruikersnaam)
        )
        return [_actor(g) for g in gebruikers]
