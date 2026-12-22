"""AR-3 t/m AR-6 en VR-015: overschrijven, voorstel vastleggen, terugzetten en melding."""

from isk.domain.codes import Niveau, VeldStatusCode
from isk.domain.overrides import (
    Veld,
    accept_proposal,
    apply_derivation,
    check_override_drift,
    override,
    revert,
)

AUTO = Veld("ada-app-klant.msp.mhscibg.nl", afgeleide_waarde="ada-app-klant.msp.mhscibg.nl")


def test_ar001_automatisch_veld_volgt_afleiding() -> None:
    veld = apply_derivation(AUTO, "tst-app-klant.msp.mhscibg.nl")
    assert veld.waarde == veld.afgeleide_waarde == "tst-app-klant.msp.mhscibg.nl"
    assert veld.status is VeldStatusCode.AUTOMATISCH


def test_ar006_ontbrekende_invoer_maakt_automatisch_veld_leeg() -> None:
    assert apply_derivation(AUTO, None).waarde is None


def test_ar003_overschreven_veld_wordt_nooit_automatisch_aangepast() -> None:
    veld = override(AUTO, "tstada-klant-api.msp.mhscibg.nl")
    assert veld.status is VeldStatusCode.OVERSCHREVEN
    assert veld.afgeleide_waarde_bij_overschrijving == AUTO.afgeleide_waarde
    bijgewerkt = apply_derivation(veld, "nieuw.msp.mhscibg.nl")
    assert bijgewerkt.waarde == "tstada-klant-api.msp.mhscibg.nl"
    assert bijgewerkt.afgeleide_waarde == "nieuw.msp.mhscibg.nl"
    assert apply_derivation(veld, None).waarde == "tstada-klant-api.msp.mhscibg.nl"


def test_ar003_overschrijven_met_gelijke_waarde_blijft_overschreven() -> None:
    veld = override(AUTO, AUTO.waarde)
    assert veld.status is VeldStatusCode.OVERSCHREVEN
    assert check_override_drift(veld) is None


def test_ar004_terugzetten_geeft_actuele_afgeleide_waarde() -> None:
    veld = apply_derivation(override(AUTO, "handmatig"), "nieuw")
    teruggezet = revert(veld)
    assert teruggezet == Veld("nieuw", VeldStatusCode.AUTOMATISCH, "nieuw", None)


def test_fr023_vastgelegd_voorstel_wordt_niet_automatisch_aangepast() -> None:
    veld = accept_proposal(Veld[str](), "MS-APPP-A01")
    assert (veld.waarde, veld.status) == ("MS-APPP-A01", VeldStatusCode.VOORSTEL_OVERGENOMEN)
    later = apply_derivation(veld, "MS-APPP-A02")
    assert later.waarde == "MS-APPP-A01"
    assert check_override_drift(later) is None


def test_vr015_afgeleide_waarde_veranderd_sinds_overschrijven() -> None:
    veld = apply_derivation(override(AUTO, "handmatig"), "nieuw")
    bevinding = check_override_drift(veld)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.WAARSCHUWING
    assert bevinding.melding == (
        "De afgeleide waarde zou nu nieuw zijn (overschreven waarde: handmatig)."
    )


def test_vr015_lijstwaarden_en_lege_waarde_in_melding() -> None:
    pool: Veld[tuple[str, ...]] = Veld(("A",), afgeleide_waarde=("A",))
    veld = apply_derivation(override(pool, ("A",)), ("A", "B"))
    bevinding = check_override_drift(veld, ", ".join)  # type: ignore[arg-type]
    assert bevinding is not None
    assert "zou nu A, B zijn (overschreven waarde: A)" in bevinding.melding
    leeg = check_override_drift(apply_derivation(override(AUTO, None), "x"))
    assert leeg is not None
    assert "(overschreven waarde: (leeg))" in leeg.melding


def test_vr015_geen_melding_voor_automatisch_veld() -> None:
    assert check_override_drift(apply_derivation(AUTO, "anders")) is None
