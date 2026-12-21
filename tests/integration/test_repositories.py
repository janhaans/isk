"""Repositories en databaseregels: FR-002, FR-084, FR-085, NFR-021, ADR-007, A-17."""

import pytest
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError
from tests.fixtures.beginwaarden import regelset_definities

from isk.domain.codes import RegelCode, Rol
from isk.persistence.models import (
    FileShare,
    Gebruiker,
    Isk,
    Kavel,
    KeuzelijstWaarde,
    NaamgevingsregelVersie,
    Product,
    ProductRegelversie,
    Vm,
)
from isk.persistence.repositories.gebruiker import add_user, get_by_username
from isk.persistence.repositories.product import (
    NewProduct,
    create_product,
    get_by_code,
    get_isk,
)
from isk.persistence.repositories.regelset import (
    actuele_versies,
    add_version,
    load_regelset,
    product_definities,
)


def _kavel_id(session: Session, code: str = "ALGEMEEN") -> int:
    return session.scalars(select(Kavel.id).filter_by(code=code)).one()


def _product(session: Session, gebruiker: Gebruiker, code: str = "zorro") -> Product:
    nieuw = NewProduct(productnaam=code.title(), product_code=code, kavel_id=_kavel_id(session))
    product = create_product(session, nieuw, gebruiker.id)
    session.commit()
    return product


def test_fr002_nieuw_product_krijgt_isk_in_dezelfde_transactie(
    session: Session, gebruiker: Gebruiker
) -> None:
    product = _product(session, gebruiker)
    isk = get_isk(session, product.id)
    assert (isk.laatste_hoofdversie, isk.laatste_subversie) == (0, 0)
    assert get_by_code(session, "zorro") is product


def test_fr002_isk_kan_niet_los_van_het_product_worden_verwijderd(
    session: Session, gebruiker: Gebruiker
) -> None:
    product = _product(session, gebruiker)
    with pytest.raises(IntegrityError, match="FR-002"):
        session.execute(delete(Isk).where(Isk.product_id == product.id))
    session.rollback()


def test_fr002_product_verwijderen_verwijdert_isk_en_regelset_maar_geen_versies(
    session: Session, gebruiker: Gebruiker
) -> None:
    product = _product(session, gebruiker)
    session.execute(delete(Product).where(Product.id == product.id))
    session.commit()
    assert session.scalar(select(func.count()).select_from(Isk)) == 0
    assert session.scalar(select(func.count()).select_from(ProductRegelversie)) == 0
    assert session.scalar(select(func.count()).select_from(NaamgevingsregelVersie)) == 13


def test_fr002_isk_zonder_product_kan_niet_bestaan(session: Session) -> None:
    with pytest.raises(IntegrityError):
        session.execute(
            text(
                "INSERT INTO isk (product_id, laatste_hoofdversie, laatste_subversie, "
                "aangemaakt_op, gewijzigd_op) VALUES (999, 0, 0, '2026-12-21', '2026-12-21')"
            )
        )
    session.rollback()


def test_product_code_is_uniek(session: Session, gebruiker: Gebruiker) -> None:
    _product(session, gebruiker)
    with pytest.raises(IntegrityError):
        _product(session, gebruiker)
    session.rollback()


def test_fr085_nieuw_product_legt_de_actuele_regelset_vast(
    session: Session, gebruiker: Gebruiker
) -> None:
    product = _product(session, gebruiker)
    assert product_definities(session, product.id) == regelset_definities()
    assert load_regelset(session, product.id).versies() == dict.fromkeys(RegelCode, 1)


def test_fr085_nieuwe_conventieversie_raakt_bestaand_product_niet(
    session: Session, gebruiker: Gebruiker
) -> None:
    bestaand = _product(session, gebruiker, "oud")
    definitie = dict(regelset_definities()[RegelCode.NC_09][1])
    definitie["varianten"] = [{"sjabloon": "ns-{product_code}-{omgeving}"}]
    versie = add_version(
        session, RegelCode.NC_09, definitie, toelichting="Test", gebruiker_id=gebruiker.id
    )
    session.commit()
    nieuw = _product(session, gebruiker, "nieuw")
    assert versie.versie == 2
    assert product_definities(session, bestaand.id)[RegelCode.NC_09][0] == 1
    assert product_definities(session, nieuw.id)[RegelCode.NC_09] == (2, definitie)


def test_fr084_actieve_versie_is_de_nieuwste(session: Session, gebruiker: Gebruiker) -> None:
    definitie = regelset_definities()[RegelCode.KT_04][1]
    add_version(session, RegelCode.KT_04, definitie, toelichting="x", gebruiker_id=gebruiker.id)
    session.commit()
    versies = actuele_versies(session)
    assert versies[RegelCode.KT_04].versie == 2
    assert versies[RegelCode.NC_01].versie == 1


@pytest.mark.parametrize("wijziging", ["update", "delete"])
def test_adr007_conventieversie_is_onveranderlijk(session: Session, wijziging: str) -> None:
    statement = (
        update(NaamgevingsregelVersie).values(definitie_json="{}")
        if wijziging == "update"
        else delete(NaamgevingsregelVersie)
    )
    with pytest.raises(IntegrityError, match="ADR-007"):
        session.execute(statement)
    session.rollback()


def test_fr085_regelset_rij_moet_bij_de_eigen_regel_horen(
    session: Session, gebruiker: Gebruiker
) -> None:
    product = _product(session, gebruiker)
    versies = actuele_versies(session)
    session.execute(delete(ProductRegelversie).where(ProductRegelversie.product_id == product.id))
    with pytest.raises(IntegrityError, match="FR-085"):
        session.add(
            ProductRegelversie(
                product_id=product.id,
                naamgevingsregel_id=versies[RegelCode.NC_01].naamgevingsregel_id,
                naamgevingsregel_versie_id=versies[RegelCode.NC_02].id,
            )
        )
        session.flush()
    session.rollback()


def test_nfr021_gelijktijdige_wijziging_wordt_geweigerd(
    session: Session, gebruiker: Gebruiker
) -> None:
    product = _product(session, gebruiker)
    session.execute(text("UPDATE product SET versie_teller = versie_teller + 1"))
    product.productnaam = "Andere naam"
    with pytest.raises(StaleDataError):
        session.flush()
    session.rollback()


def test_nfr021_wijziging_verhoogt_de_versie_teller(session: Session, gebruiker: Gebruiker) -> None:
    product = _product(session, gebruiker)
    product.productnaam = "Andere naam"
    session.commit()
    assert product.versie_teller == 2


def test_a17_gebruikersnaam_is_hoofdletterongevoelig(session: Session) -> None:
    add_user(session, "DOMEIN\\Jan", "Jan", Rol.LEZER)
    session.commit()
    gevonden = get_by_username(session, "domein\\jan")
    assert gevonden is not None
    assert gevonden.rol == Rol.LEZER
    assert get_by_username(session, "domein\\piet") is None
    with pytest.raises(IntegrityError):
        add_user(session, "domein\\JAN", "Jan", Rol.LEZER)
    session.rollback()


def test_omgeving_buiten_otap_wordt_door_de_database_geweigerd(
    session: Session, gebruiker: Gebruiker
) -> None:
    product = _product(session, gebruiker)
    tier1 = session.scalars(select(KeuzelijstWaarde.id).filter_by(code="TIER1")).one()
    session.add(
        Vm(
            server_naam="MS-APPX-A01",
            omgeving="X",
            tier_block_storage_id=tier1,
            eigenaar_product_id=product.id,
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_server_naam_en_file_share_zijn_uniek(session: Session, gebruiker: Gebruiker) -> None:
    product = _product(session, gebruiker)
    session.add_all(
        [
            FileShare(file_share="\\\\nas\\Share", eigenaar_product_id=product.id),
            FileShare(file_share="\\\\NAS\\share", eigenaar_product_id=product.id),
        ]
    )
    # Uniek zonder onderscheid in hoofdletters (§6.3.5).
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()
