"""FR-030 / AR-9: afgeleide objecten aanmaken en verwijderen op afleidingssleutel."""

from isk.domain.derivation.objects import plan_derived_objects


def test_fr030_ontbrekende_objecten_worden_aangemaakt() -> None:
    plan = plan_derived_objects(["LB:P:FE", "LB:P:BE"], {"LB:P:FE": False})
    assert plan.aanmaken == ("LB:P:BE",)
    assert plan.verwijderen == ()
    assert plan.behouden == ()


def test_fr030_vervallen_object_zonder_handmatige_gegevens_wordt_verwijderd() -> None:
    plan = plan_derived_objects([], {"LB:P:FE": False})
    assert plan.verwijderen == ("LB:P:FE",)
    assert plan.behouden == ()


def test_fr030_vervallen_object_met_handmatige_gegevens_blijft_staan() -> None:
    plan = plan_derived_objects([], {"LB:P:FE": True, "LB:A:FE": False})
    assert plan.behouden == ("LB:P:FE",)
    assert plan.verwijderen == ("LB:A:FE",)
    assert plan.aanmaken == ()
