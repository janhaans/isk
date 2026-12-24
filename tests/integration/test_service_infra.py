"""Databases, clusters en loadbalancers door de services heen (FR-030, FR-047 t/m FR-050)."""

from dataclasses import replace

import pytest
from sqlalchemy import func, select
from tests.integration.infra_helpers import (
    MSSQL,
    MYSQL,
    database,
    dbs_vms,
    lb,
    lb_namen,
    pagina,
    wijzig_database,
    wijzig_object,
)
from tests.integration.vm_helpers import (
    ADA,
    DEL,
    Fabriek,
    audit,
    deel_vm,
    maak,
    teller,
    vm,
)

from isk.domain.codes import Niveau, Omgeving, VeldStatusCode
from isk.domain.derivation.tenant import GEEN
from isk.persistence.models import AuditLog, Base, Veldstatus
from isk.services.context import Actor
from isk.services.databases import (
    add_databases,
    database_deletion,
    database_form,
    delete_database,
)
from isk.services.derived_objects import (
    delete_object,
    field_revert_preview,
    infra_page,
    object_form,
    revert_object_field,
)
from isk.services.errors import (
    ConflictError,
    NotAuthorizedError,
    NotFoundError,
    ServiceError,
    ValidationFailedError,
)
from isk.services.infra_forms import InfraInvoer
from isk.services.product_deletion import delete_product, deletion_overview
from isk.services.products import get_product, update_product
from isk.services.sharing import VM_SOORT, unlink_object, unlink_preview
from isk.services.vms import list_vms

INFRATABELLEN = ("database", "loadbalancer", "availability_group", "innodb_cluster")


@pytest.fixture
def ada(seeded: Fabriek, invoerder: Actor) -> Fabriek:
    maak(seeded, invoerder, ADA)
    return seeded


def _ontkoppel(factory: Fabriek, actor: Actor, code: str, vm_id: int) -> None:
    stand = teller(factory, code)
    unlink_object(
        factory, actor, VM_SOORT, code, vm_id, versie_teller=stand, verwijderen_bevestigd=True
    )


def test_us0303_database_in_alle_vier_de_omgevingen(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    namen = database(ada, invoerder, "tstada")
    assert namen == ("TSTADA_DEV", "TSTADA_TST", "TSTADA_ACC", "TSTADA_PRD")
    p = pagina(ada, "tstada")
    alles = infra_page(ada, "tstada")
    assert [r.obj.naam for r in alles.databases] == list(namen)
    assert [r.labels["omgeving"] for r in alles.availability_groups] == ["Acceptatie", "Productie"]
    (ag,) = p.availability_groups
    assert (ag.labels["ag_naam"], ag.labels["ag_listener_naam"]) == ("TSTADA_AG", "TSTADA_AGLP")
    assert ag.databases == ("TSTADA_PRD",)
    assert (p.databases[0].labels["cluster"], p.databases[0].labels["rdbms_licentie"]) == (
        "TSTADA_AG",
        "Standard",
    )
    assert pagina(ada, "tstada", "O").availability_groups == ()
    regels = [r for r in audit(ada, "database") if r.actie == "aanmaken"]
    assert [(r.entiteit_label, r.automatisch) for r in regels] == [(n, False) for n in namen]
    ags = [r for r in audit(ada, "availability_group") if r.actie == "aanmaken"]
    assert [r.automatisch for r in ags] == [True, True]
    assert len({r.correlatie_id for r in (*regels, *ags)}) == 1


def test_vr009_tweede_oltp_database_zonder_suffix_wordt_geweigerd(
    ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    with pytest.raises(ValidationFailedError) as exc:
        database(ada, invoerder, "tstada")
    melding = "Er is al een OLTP-database zonder Database_suffix. Vul een Database_suffix in."
    assert [(b.veld, b.melding) for b in exc.value.bevindingen] == [("database_suffix", melding)]
    # Ook met een eigen naam: de AG zou anders net zo heten als die van de eerste database.
    eigen = {f"database_naam_{o}": f"KLANT_{o}" for o in "OTAP"}
    with pytest.raises(ValidationFailedError, match="zonder Database_suffix"):
        database(ada, invoerder, "tstada", **eigen)
    assert len(pagina(ada, "tstada").databases) == 1
    namen = database(ada, invoerder, "tstada", database_suffix="report")
    assert namen[-1] == "TSTADA_REPORT_PRD"
    with pytest.raises(ValidationFailedError, match="al een OLTP-database met Database_suffix RE"):
        database(ada, invoerder, "tstada", database_suffix="report", **eigen)
    database(ada, invoerder, "tstada", database_suffix="klant", **eigen)
    ags = [r.labels["ag_naam"] for r in pagina(ada, "tstada").availability_groups]
    assert ags == ["TSTADA_AG", "TSTADA_KLANT_AG", "TSTADA_REPORT_AG"]


def test_vr009_eerste_database_opnieuw_toevoegen_mag_zonder_suffix(
    ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    namen = database(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada", database_suffix="LOG")
    eerste = next(r for r in pagina(ada, "tstada").databases if r.obj.naam == namen[-1])
    delete_database(ada, invoerder, "tstada", eerste.id, versie_teller=teller(ada, "tstada"))
    assert database(ada, invoerder, "tstada") == namen


def test_dr020_rapportage_naast_oltp_zonder_suffix(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    with pytest.raises(ValidationFailedError, match="nog geen rapportage-databaseserver") as exc:
        database(ada, invoerder, "tstada", database_rol="RAPPORTAGE")
    assert "DBE in de Server_naam" in exc.value.bevindingen[0].melding
    for letter in "OTAP":
        vm(ada, invoerder, "tstada", f"MS-DBE{letter}-A91")
    namen = database(ada, invoerder, "tstada", database_rol="RAPPORTAGE")
    assert list(namen) == [f"TSTADA_REPORTING_{o}" for o in ("DEV", "TST", "ACC", "PRD")]
    met_suffix = database(
        ada, invoerder, "tstada", database_rol="RAPPORTAGE", database_suffix="log"
    )
    assert met_suffix[-1] == "TSTADA_REPORTING_LOG_PRD"
    assert len(pagina(ada, "tstada").availability_groups) == 1


def test_us0304_loadbalancer_ontstaat_en_volgt_de_vms(ada: Fabriek, invoerder: Actor) -> None:
    vm(ada, invoerder, "tstada", "MS-WEBT-A01")
    assert lb_namen(ada, "tstada") == []
    eerste = vm(ada, invoerder, "tstada", "MS-WEBP-A01")
    tweede = vm(ada, invoerder, "tstada", "MS-WEBP-A02")
    r = lb(ada, "tstada", "tstada-productie-fe")
    assert r.labels["server_pool"] == "MS-WEBP-A01, MS-WEBP-A02"
    assert (r.labels["type_lb"], r.labels["beheer"], r.labels["server_poort"]) == (
        "F5",
        "Managed",
        "443 (HTTPS)",
    )
    _ontkoppel(ada, invoerder, "tstada", eerste)
    assert lb(ada, "tstada", "tstada-productie-fe").labels["server_pool"] == "MS-WEBP-A02"
    _ontkoppel(ada, invoerder, "tstada", tweede)
    assert lb_namen(ada, "tstada") == []


def test_dr019_server_pool_toont_en_accepteert_alleen_passende_vms(
    ada: Fabriek, invoerder: Actor
) -> None:
    for naam in ("MS-WEBP-A01", "MS-WEBP-A02", "MS-WEBA-A01", "MS-APPP-A01", "MS-DBSP-A91"):
        vm(ada, invoerder, "tstada", naam)

    def keuzes() -> list[str]:
        r = lb(ada, "tstada", "tstada-productie-fe")
        velden = object_form(ada, invoerder, "tstada", (r.obj.soort, r.id)).velden
        return [k.label for k in next(v for v in velden if v.naam == "server_pool").keuzes]

    assert keuzes() == ["MS-WEBP-A01", "MS-WEBP-A02"]
    r = lb(ada, "tstada", "tstada-productie-fe")
    with pytest.raises(ValidationFailedError, match="MS-APPP-A01 past niet bij deze loadbalancer"):
        wijzig_object(ada, invoerder, "tstada", r, server_pool=("MS-WEBP-A01", "MS-APPP-A01"))
    wijzig_object(ada, invoerder, "tstada", r, server_pool=("MS-WEBP-A01",))
    assert keuzes() == ["MS-WEBP-A01", "MS-WEBP-A02"]


def test_fr047_vaste_gegevens_van_een_loadbalancer(ada: Fabriek, invoerder: Actor) -> None:
    vm(ada, invoerder, "tstada", "MS-WEBP-A01")
    r = lb(ada, "tstada", "tstada-productie-fe")
    doel = (r.obj.soort, r.id)
    f = object_form(ada, invoerder, "tstada", doel)
    assert dict(f.vast) == {
        "LB_VIP_naam": "tstada-productie-fe",
        "Type_LB": "F5",
        "Tier": "FE",
        "Omgeving": "Productie",
        "Beheer": "Managed",
    }
    assert [v.naam for v in f.velden] == ["lb_vip", "server_poort", "server_pool"]
    anders = {"lb_vip_naam": "x", "type_lb": "EDGE_DEZI", "tier": "BE", "omgeving": "A"}
    anders |= {"beheer": "UNMANAGED", "server_poort": "80"}
    wijzig_object(ada, invoerder, "tstada", r, **anders)
    na = object_form(ada, invoerder, "tstada", doel)
    assert na.vast == f.vast
    assert lb(ada, "tstada", "tstada-productie-fe").labels["server_poort"].startswith("80")
    with pytest.raises(ServiceError, match="Tier ligt vast"):
        field_revert_preview(ada, invoerder, "tstada", doel, "tier")


def test_vr018_loadbalancer_met_vip_blijft_en_is_op_te_ruimen(
    ada: Fabriek, invoerder: Actor
) -> None:
    vm_id = vm(ada, invoerder, "tstada", "MS-WEBP-A01")
    r = lb(ada, "tstada", "tstada-productie-fe")
    doel = (r.obj.soort, r.id)
    with pytest.raises(ServiceError, match="nog nodig"):
        delete_object(ada, invoerder, "tstada", doel, versie_teller=teller(ada, "tstada"))
    wijzig_object(ada, invoerder, "tstada", r, lb_vip="192.0.2.10")
    _ontkoppel(ada, invoerder, "tstada", vm_id)
    r = lb(ada, "tstada", "tstada-productie-fe")
    assert r.vervallen
    assert {"VR-017", "VR-018"} <= {b.regel for b in r.bevindingen}
    delete_object(ada, invoerder, "tstada", doel, versie_teller=teller(ada, "tstada"))
    assert lb_namen(ada, "tstada") == []
    laatste = audit(ada, "loadbalancer")[-1]
    assert (laatste.actie, laatste.automatisch) == ("verwijderen", False)


def test_us0303_zonder_servers_is_een_database_niet_toe_te_voegen(
    ada: Fabriek, invoerder: Actor
) -> None:
    vm(ada, invoerder, "tstada", "MS-DBSO-A91")
    vm(ada, invoerder, "tstada", "MS-WEBA-A91")
    formulier = database_form(ada, invoerder, "tstada", InfraInvoer(MSSQL), None)
    assert [code for code, _ in formulier.zonder_server] == ["T", "A", "P"]
    with pytest.raises(ValidationFailedError) as exc:
        database(ada, invoerder, "tstada")
    velden = [b.veld for b in exc.value.bevindingen]
    assert velden == ["database_server_T", "cluster_members_A", "cluster_members_P"]
    assert exc.value.bevindingen[0].melding == (
        "In Test is er nog geen OLTP-databaseserver (een Windows-VM met DBS in de Server_naam). "
        "Voeg eerst die VM toe."
    )
    assert pagina(ada, "tstada", "O").databases == ()


def _server_keuzes(factory: Fabriek, actor: Actor, invoer: InfraInvoer) -> dict[str, list[str]]:
    formulier = database_form(factory, actor, "tstada", invoer, None)
    return {s.naam: [k.label for k in s.keuzes] for s in formulier.servers}


def test_vr011_alleen_servers_waar_de_database_op_mag_staan(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    for naam in ("MS-WEBO-A91", "MS-DBEO-A91", "MS-WEBP-A91", "MS-DBEP-A91", "LX-DBSO-A92"):
        vm(ada, invoerder, "tstada", naam)
    oltp = _server_keuzes(ada, invoerder, InfraInvoer(MSSQL))
    assert oltp["database_server_O"] == ["MS-DBSO-A91"]
    assert oltp["cluster_members_P"] == ["MS-DBSP-A91", "MS-DBSP-A92"]
    rapportage = InfraInvoer({**MSSQL, "database_rol": "RAPPORTAGE"})
    assert _server_keuzes(ada, invoerder, rapportage) == {
        "database_server_O": ["MS-DBEO-A91"],
        "database_server_T": [],
        "database_server_A": [],
        "database_server_P": ["MS-DBEP-A91"],
    }
    with pytest.raises(ValidationFailedError, match="MS-WEBO-A91 past niet"):
        database(ada, invoerder, "tstada", database_server_O="MS-WEBO-A91")


def test_vr011_wijzigen_toont_en_accepteert_alleen_passende_servers(
    ada: Fabriek, invoerder: Actor
) -> None:
    maak(ada, invoerder, DEL)
    dbs_vms(ada, invoerder, "tstada")
    vm(ada, invoerder, "tstada", "MS-WEBO-A91")
    for naam in ("MS-DBSO-A95", "MS-DBST-A95", "MS-WEBO-A95"):
        vm(ada, invoerder, "tstdel", naam)
    database(ada, invoerder, "tstada")
    r = pagina(ada, "tstada", "O").databases[0]
    (veld,) = database_form(ada, invoerder, "tstada", None, r.id).servers
    assert [k.label for k in veld.keuzes] == ["MS-DBSO-A91", "MS-DBSO-A95 (niet van dit product)"]
    with pytest.raises(ValidationFailedError, match="MS-WEBO-A91 past niet"):
        wijzig_database(ada, invoerder, "tstada", r.id, database_server="MS-WEBO-A91")
    wijzig_database(ada, invoerder, "tstada", r.id, database_server="MS-DBSO-A95")
    r = pagina(ada, "tstada", "O").databases[0]
    assert r.labels["database_server"] == "MS-DBSO-A95"
    ag = pagina(ada, "tstada").availability_groups[0]
    with pytest.raises(ValidationFailedError, match="past niet bij dit cluster"):
        wijzig_object(ada, invoerder, "tstada", ag, cluster_members=("MS-DBSO-A91",))


def test_dr029_servers_van_het_cluster_kiezen_bij_toevoegen(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    vm(ada, invoerder, "tstada", "MS-WEBP-A91")
    for leden, melding in (
        ((), "Kies een server in Productie"),
        (("MS-WEBP-A91",), "MS-WEBP-A91 past niet"),
    ):
        with pytest.raises(ValidationFailedError, match=melding):
            database(ada, invoerder, "tstada", cluster_members_P=leden)
    alle = ("MS-DBSA-A91", "MS-DBSA-A92")
    database(ada, invoerder, "tstada", cluster_members_A=alle, cluster_members_P=("MS-DBSP-A92",))
    acc, prd = infra_page(ada, "tstada").availability_groups
    assert acc.obj.cluster_members.status is VeldStatusCode.AUTOMATISCH  # type: ignore[union-attr]
    assert prd.obj.cluster_members.status is VeldStatusCode.OVERSCHREVEN  # type: ignore[union-attr]
    assert prd.labels["cluster_members"] == "MS-DBSP-A92"
    assert {b.onderdeel for b in prd.bevindingen} == {"TSTADA_AG in Productie"}
    regels = [r for r in audit(ada, "availability_group") if r.veld == "cluster_members"]
    assert [r.automatisch for r in regels] == [True, False]


def test_fr063_meer_passende_servers_en_geen_keuze_wordt_geweigerd(
    ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    vm(ada, invoerder, "tstada", "MS-DBSO-A92")
    with pytest.raises(ValidationFailedError) as exc:
        database(ada, invoerder, "tstada")
    assert [b.veld for b in exc.value.bevindingen] == ["database_server_O"]
    database(ada, invoerder, "tstada", database_server_O="MS-DBSO-A92")
    assert pagina(ada, "tstada", "O").databases[0].labels["database_server"] == "MS-DBSO-A92"


@pytest.mark.parametrize(
    ("velden", "veld"),
    [
        ({"rdbms_versie": None}, "rdbms_versie"),
        ({"database_rol": None}, "database_rol"),
        ({"rdbms": "ORACLE"}, "rdbms"),
        ({"database_suffix": "X" * 21}, "database_suffix"),
        ({"database_server_O": "MS-DBSO-X99"}, "database_server_O"),
    ],
)
def test_fr063_ar10_ongeldige_invoer_wordt_geweigerd(
    ada: Fabriek, invoerder: Actor, velden: dict[str, str | None], veld: str
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    with pytest.raises(ValidationFailedError) as exc:
        database(ada, invoerder, "tstada", **velden)
    assert veld in {b.veld for b in exc.value.bevindingen}
    assert pagina(ada, "tstada", "O").databases == ()


def test_fr048_wat_een_database_bepaalt_ligt_vast(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada", database_naam_O="oude_db")
    r = pagina(ada, "tstada", "O").databases[0]
    formulier = database_form(ada, invoerder, "tstada", None, r.id)
    assert formulier.vast == (
        ("Database_naam", "OUDE_DB"),
        ("Omgeving", "Ontwikkel"),
        ("Database_rol", "OLTP"),
        ("Database_suffix", ""),
        ("RDBMS", "MSSQL"),
    )
    assert formulier.kader == ()
    assert [v.naam for v in formulier.velden] == ["beheer", "rdbms_versie", "rdbms_licentie"]
    anders = {"omgeving": "P", "database_naam": "X", "database_suffix": "X", "rdbms": "MYSQL"}
    wijzig_database(
        ada, invoerder, "tstada", r.id, **{**anders, "database_rol": "RAPPORTAGE"}, beheer="MANAGED"
    )
    na = pagina(ada, "tstada", "O").databases[0]
    assert na.labels == {**r.labels, "beheer": "Managed"}
    for doe in (
        lambda: field_revert_preview(ada, invoerder, "tstada", ("database", r.id), "database_naam"),
        lambda: revert_object_field(
            ada,
            invoerder,
            "tstada",
            ("database", r.id),
            "database_naam",
            versie_teller=teller(ada, "tstada"),
        ),
    ):
        with pytest.raises(ServiceError, match="Database_naam ligt vast"):
            doe()
    with pytest.raises(NotFoundError):
        field_revert_preview(ada, invoerder, "tstada", ("database", r.id), "rdbms")


def test_dr020_afwijkende_naam_per_omgeving_bij_toevoegen(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    invoer = InfraInvoer({**MSSQL, "database_naam_P": "oude_db"})
    namen = database_form(ada, invoerder, "tstada", invoer, None).namen
    assert [(n.naam, n.waarde, n.automatisch and n.automatisch.code) for n in namen] == [
        ("database_naam_O", None, "TSTADA_DEV"),
        ("database_naam_T", None, "TSTADA_TST"),
        ("database_naam_A", None, "TSTADA_ACC"),
        ("database_naam_P", "OUDE_DB", "TSTADA_PRD"),
    ]
    opgeslagen = database(ada, invoerder, "tstada", database_naam_P="oude_db")
    assert opgeslagen == ("TSTADA_DEV", "TSTADA_TST", "TSTADA_ACC", "OUDE_DB")
    r = pagina(ada, "tstada").databases[0]
    assert "VR-023" in {b.regel for b in r.bevindingen}
    regels = [a for a in audit(ada, "database") if a.veld == "database_naam"]
    assert [a.automatisch for a in regels] == [True, True, True, False]
    with pytest.raises(ValidationFailedError) as exc:
        database(ada, invoerder, "tstada", database_suffix="X", database_naam_P="oude_db")
    assert [(b.veld, b.melding) for b in exc.value.bevindingen] == [
        ("database_naam_P", "Database_naam OUDE_DB bestaat al in Productie.")
    ]
    with pytest.raises(ValidationFailedError, match="langer dan 128"):
        database(ada, invoerder, "tstada", database_suffix="X", database_naam_P="A" * 129)


def test_fr024_ongewijzigd_opslaan_verandert_niets(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    voor = teller(ada, "tstada")
    for omgeving in "OP":
        r = pagina(ada, "tstada", omgeving).databases[0]
        wijzig_database(
            ada, invoerder, "tstada", r.id, database_server=r.labels["database_server"] or None
        )
    wijzig_object(ada, invoerder, "tstada", pagina(ada, "tstada").availability_groups[0])
    assert teller(ada, "tstada") == voor


def test_dr025_cluster_kiezen_in_het_databaseformulier(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada", database_suffix="LOG")
    p = pagina(ada, "tstada")
    prd, log = p.databases
    sleutel = prd.obj.cluster.waarde  # type: ignore[union-attr]
    with pytest.raises(ValidationFailedError, match="maar één database"):
        wijzig_database(ada, invoerder, "tstada", log.id, database_suffix="LOG", cluster=sleutel)
    wijzig_database(ada, invoerder, "tstada", log.id, database_suffix="LOG", cluster=GEEN)
    p = pagina(ada, "tstada")
    assert [ag.labels["ag_naam"] for ag in p.availability_groups] == ["TSTADA_AG"]
    velden = {v.naam: v for v in database_form(ada, invoerder, "tstada", None, log.id).velden}
    assert velden["cluster"].waarde == GEEN
    assert velden["cluster"].terugzetten
    wijzig_database(ada, invoerder, "tstada", log.id, database_suffix="LOG")
    assert len(pagina(ada, "tstada").availability_groups) == 2


def test_dr028_andere_database_kiezen_in_het_ag_formulier(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada", database_suffix="LOG")
    ag = pagina(ada, "tstada").availability_groups[0]
    log = next(d for d in pagina(ada, "tstada").databases if "LOG" in d.obj.naam)
    wijzig_object(ada, invoerder, "tstada", ag, databases=str(log.id))
    p = pagina(ada, "tstada")
    assert next(d for d in p.databases if d.id == log.id).obj.cluster.waarde == ag.obj.sleutel  # type: ignore[union-attr]
    with pytest.raises(ValidationFailedError, match="Database is verplicht"):
        wijzig_object(ada, invoerder, "tstada", ag, databases=None)
    with pytest.raises(ValidationFailedError, match="hoort niet bij dit product"):
        wijzig_object(ada, invoerder, "tstada", ag, databases="9999")


def test_dr030_innodb_cluster_met_twee_databases(ada: Fabriek, invoerder: Actor) -> None:
    for naam in ("O-A91", "T-A91", "A-A91", "P-A91", "P-A92", "P-A93"):
        vm(ada, invoerder, "tstada", f"LX-DBS{naam}")
    database(ada, invoerder, "tstada", **MYSQL)
    database(ada, invoerder, "tstada", database_suffix="LOG", **MYSQL)
    (cluster,) = pagina(ada, "tstada").innodb_clusters
    assert cluster.databases == ("TSTADA_LOG_PRD", "TSTADA_PRD")
    assert cluster.labels["cluster_members"] == "LX-DBSP-A91, LX-DBSP-A92, LX-DBSP-A93"
    wijzig_object(ada, invoerder, "tstada", cluster, cluster_members=("LX-DBSP-A91",))
    (cluster,) = pagina(ada, "tstada").innodb_clusters
    assert "VR-013" in {b.regel for b in cluster.bevindingen}
    formulier = object_form(ada, invoerder, "tstada", ("innodb_cluster", cluster.id))
    leden = next(v for v in formulier.velden if v.naam == "cluster_members")
    assert (leden.waarde, leden.terugzetten, len(leden.keuzes)) == (("LX-DBSP-A91",), True, 3)


def test_ar10_ag_met_eigen_waarden(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    ag = pagina(ada, "tstada").availability_groups[0]
    for velden in ({"ag_listener_poort": "99999"}, {"ag_listener_poort": "x"}):
        with pytest.raises(ValidationFailedError, match="getal van 1"):
            wijzig_object(ada, invoerder, "tstada", ag, **velden)
    with pytest.raises(ValidationFailedError, match="hoort niet bij dit product"):
        wijzig_object(ada, invoerder, "tstada", ag, cluster_members=("MS-DBSP-X99",))
    wijzig_object(
        ada, invoerder, "tstada", ag, omgeving="T", ag_listener_vip="geen-ip", ag_naam="eigen_ag"
    )
    ag = pagina(ada, "tstada", "T").availability_groups[0]
    assert ag.labels["ag_naam"] == "EIGEN_AG"
    assert {"VR-012", "VR-023", "AR-10"} <= {b.regel for b in ag.bevindingen}
    met_hand = [r for r in audit(ada, "availability_group") if r.veld == "ag_naam"]
    assert met_hand[-1].automatisch is False


def test_fr048_database_verwijderen_in_alle_omgevingen(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    namen = database(ada, invoerder, "tstada", database_naam_T="oude_db")
    log = database(ada, invoerder, "tstada", database_suffix="LOG")
    db = next(r for r in pagina(ada, "tstada", "T").databases if r.obj.naam == "OUDE_DB")
    gevolg = database_deletion(ada, invoerder, "tstada", db.id)
    assert gevolg.namen == namen
    assert gevolg.verdwijnt == ("AG TSTADA_AG in Acceptatie", "AG TSTADA_AG in Productie")
    with pytest.raises(ConflictError):
        delete_database(ada, invoerder, "tstada", db.id, versie_teller=0)
    weg = delete_database(ada, invoerder, "tstada", db.id, versie_teller=teller(ada, "tstada"))
    assert weg == namen
    over = infra_page(ada, "tstada")
    assert tuple(r.obj.naam for r in over.databases) == log
    assert {r.obj.naam for r in over.availability_groups} == {"TSTADA_LOG_AG"}
    with pytest.raises(NotFoundError):
        database_deletion(ada, invoerder, "tstada", db.id)
    verwijderd = [r for r in audit(ada, "database") if r.actie == "verwijderen"]
    assert [r.automatisch for r in verwijderd] == [False] * 4
    ags = [r for r in audit(ada, "availability_group") if r.actie == "verwijderen"]
    assert [r.automatisch for r in ags] == [True] * 2


def test_fr030_cluster_met_een_andere_database_blijft(ada: Fabriek, invoerder: Actor) -> None:
    for naam in ("O-A91", "T-A91", "A-A91", "P-A91"):
        vm(ada, invoerder, "tstada", f"LX-DBS{naam}")
    database(ada, invoerder, "tstada", **MYSQL)
    database(ada, invoerder, "tstada", database_suffix="LOG", **MYSQL)
    db = pagina(ada, "tstada").databases[0]
    gevolg = database_deletion(ada, invoerder, "tstada", db.id)
    assert gevolg.verdwijnt == ()
    assert len(gevolg.blijft) == 2


def test_fr042_vm_met_een_database_is_niet_te_verwijderen(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    ((vm_id, _),) = _vm_rijen(ada, "tstada", "O")
    melding = "Op deze VM staat TSTADA_DEV. Kies bij die database eerst een andere server."
    assert unlink_preview(ada, invoerder, VM_SOORT, "tstada", vm_id).blokkades == (melding,)
    with pytest.raises(ServiceError, match="Op deze VM staat TSTADA_DEV"):
        _ontkoppel(ada, invoerder, "tstada", vm_id)
    vm(ada, invoerder, "tstada", "MS-DBSO-A92")
    r = pagina(ada, "tstada", "O").databases[0]
    wijzig_database(ada, invoerder, "tstada", r.id, database_server="MS-DBSO-A92")
    _ontkoppel(ada, invoerder, "tstada", vm_id)
    assert [naam for _, naam in _vm_rijen(ada, "tstada", "O")] == ["MS-DBSO-A92"]


def test_fr042_laatste_server_van_een_cluster_blijft(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    eerste, tweede = (vm_id for vm_id, _ in _vm_rijen(ada, "tstada", "P"))
    _ontkoppel(ada, invoerder, "tstada", eerste)
    with pytest.raises(ServiceError, match="enige server van AG TSTADA_AG in Productie"):
        _ontkoppel(ada, invoerder, "tstada", tweede)
    db = pagina(ada, "tstada").databases[0]
    delete_database(ada, invoerder, "tstada", db.id, versie_teller=teller(ada, "tstada"))
    _ontkoppel(ada, invoerder, "tstada", tweede)
    assert _vm_rijen(ada, "tstada", "P") == []


def test_fr008_nieuwe_product_code_werkt_door_en_staat_in_het_overzicht(
    ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    vm(ada, invoerder, "tstada", "MS-WEBP-A01")
    database(ada, invoerder, "tstada")
    nieuw = replace(ADA, product_code="tstxyz")
    stand = teller(ada, "tstada")
    impact = update_product(
        ada, invoerder, "tstada", nieuw, versie_teller=stand, bevestigd=False
    ).impact
    assert impact is not None
    tekst = {r.nieuw for r in impact.afgeleid_wijzigt}
    assert {"TSTXYZ_PRD", "TSTXYZ_AG", "TSTXYZ_AGLP", "tstxyz-productie-fe"} <= tekst
    update_product(ada, invoerder, "tstada", nieuw, versie_teller=stand, bevestigd=True)
    p = pagina(ada, "tstxyz")
    assert p.databases[0].obj.naam == "TSTXYZ_PRD"
    assert p.loadbalancers[0].obj.naam == "tstxyz-productie-fe"


def test_fr102_d1_verwijderen_laat_de_objecten_van_d2_ongewijzigd(
    ada: Fabriek, invoerder: Actor, beheerder: Actor
) -> None:
    maak(ada, invoerder, DEL)
    dbs_vms(ada, invoerder, "tstada")
    for naam in ("MS-WEBP-A91", "MS-APPA-A91"):
        vm(ada, invoerder, "tstada", naam)
    vm(ada, invoerder, "tstdel", "MS-WEBP-A93")
    for r in [r for o in "OTAP" for r in _vm_rijen(ada, "tstada", o)]:
        if "DBS" in r[1]:
            deel_vm(ada, invoerder, "tstdel", r[0])
    database(ada, invoerder, "tstada")
    database(ada, invoerder, "tstdel")
    voor = {o: pagina(ada, "tstdel", o) for o in "OTAP"}
    overzicht = deletion_overview(ada, beheerder, "tstada").aantallen
    assert (overzicht["Databases"], overzicht["Availability Groups"]) == (4, 2)
    assert overzicht["Loadbalancers"] == 2
    delete_product(
        ada, beheerder, "tstada", bevestiging="tstada", versie_teller=teller(ada, "tstada")
    )
    assert {o: pagina(ada, "tstdel", o) for o in "OTAP"} == voor
    product_id = get_product(ada, "tstdel").product.id
    with ada() as session:
        for naam in INFRATABELLEN:
            kolom = Base.metadata.tables[naam].c.product_id
            assert set(session.scalars(select(kolom))) <= {product_id}
        tabel = Base.metadata.tables["loadbalancer"]
        lbs = session.scalar(select(func.count()).select_from(tabel))
        statussen = session.scalar(
            select(func.count()).select_from(Veldstatus).filter_by(entiteit_type="loadbalancer")
        )
        assert (lbs, statussen) == (1, 7)
        laatste = session.scalars(select(AuditLog).order_by(AuditLog.id.desc())).first()
        assert laatste is not None
        assert "Databases: 4" in (laatste.oude_waarde or "")


def _vm_rijen(factory: Fabriek, code: str, omgeving: str) -> list[tuple[int, str]]:
    return [(r.id, r.state.naam) for r in list_vms(factory, code, Omgeving(omgeving)).rijen]


def test_vr011_server_van_een_ander_product_mag_en_vervalt_met_dat_product(
    ada: Fabriek, invoerder: Actor, beheerder: Actor
) -> None:
    maak(ada, invoerder, DEL)
    vm_id = vm(ada, invoerder, "tstada", "MS-DBSO-A91")
    for naam in ("T-A93", "A-A93", "P-A93"):
        vm(ada, invoerder, "tstdel", f"MS-DBS{naam}")
    database(ada, invoerder, "tstdel", database_server_O="MS-DBSO-A91")
    r = pagina(ada, "tstdel", "O").databases[0]
    assert "VR-011" in {b.regel for b in r.bevindingen}
    with pytest.raises(ServiceError, match=r"Op deze VM staat TSTDEL_DEV \(tstdel\)"):
        _ontkoppel(ada, invoerder, "tstada", vm_id)
    assert deletion_overview(ada, beheerder, "tstada").verwijzingen == ("TSTDEL_DEV (tstdel)",)
    voor = teller(ada, "tstdel")
    delete_product(
        ada, beheerder, "tstada", bevestiging="tstada", versie_teller=teller(ada, "tstada")
    )
    r = pagina(ada, "tstdel", "O").databases[0]
    assert r.obj.database_server.status is VeldStatusCode.AUTOMATISCH  # type: ignore[union-attr]
    assert r.labels["database_server"] == ""
    assert Niveau.ONVOLLEDIG in {b.niveau for b in r.bevindingen}
    assert teller(ada, "tstdel") == voor + 1
    # DR-024: zodra er weer een passende server is, wordt hij ingevuld en blijft hij staan.
    vm(ada, invoerder, "tstdel", "MS-DBSO-A93")
    vm(ada, invoerder, "tstdel", "MS-DBSO-A94")
    r = pagina(ada, "tstdel", "O").databases[0]
    assert (r.labels["database_server"], r.bevindingen) == ("MS-DBSO-A93", ())


def test_fr130_lezer_mag_niets_wijzigen(ada: Fabriek, invoerder: Actor, lezer: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    db = pagina(ada, "tstada").databases[0]
    with pytest.raises(NotAuthorizedError):
        add_databases(ada, lezer, "tstada", InfraInvoer(MSSQL), versie_teller=1)
    with pytest.raises(NotAuthorizedError):
        delete_database(ada, lezer, "tstada", db.id, versie_teller=1)


def test_nfr021_verouderd_scherm_wordt_geweigerd(ada: Fabriek, invoerder: Actor) -> None:
    with pytest.raises(ConflictError):
        add_databases(ada, invoerder, "tstada", InfraInvoer(MSSQL), versie_teller=0)


def test_fr056_formulier_toont_alleen_waarden_van_het_rdbms(ada: Fabriek, invoerder: Actor) -> None:
    dbs_vms(ada, invoerder, "tstada")
    leeg = database_form(ada, invoerder, "tstada", None, None)
    assert {b.veld for b in leeg.ontbreekt} == {"database_rol", "rdbms", "rdbms_versie"}
    versies = {v.naam: v for v in leeg.velden}["rdbms_versie"]
    assert "2022 (MSSQL)" in [k.label for k in versies.keuzes]
    invoer = InfraInvoer({**MSSQL, "rdbms_versie": "8.4"})
    formulier = database_form(ada, invoerder, "tstada", invoer, None)
    versies = {v.naam: v for v in formulier.velden}["rdbms_versie"]
    assert (versies.waarde, [k.code for k in versies.keuzes]) == (None, ["2019", "2022", "2025"])
    assert {s.naam: s.waarde for s in formulier.servers} == {
        "database_server_O": None,
        "database_server_T": None,
        "cluster_members_A": ("MS-DBSA-A91", "MS-DBSA-A92"),
        "cluster_members_P": ("MS-DBSP-A91", "MS-DBSP-A92"),
    }
    assert formulier.zonder_server == ()
    assert "RDBMS_versie ontbreekt." not in {b.melding for b in formulier.bevindingen}
