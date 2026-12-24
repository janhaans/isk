"""Een tabel per Tier (S-03, besluit 1.30)."""

from isk.services.tables import TierTable, tables_per_tier


def test_s03_tabellen_in_vaste_volgorde_en_zonder_tier_achteraan() -> None:
    rijen = [("a", None), ("b", "BATCH"), ("c", "FE"), ("d", "BATCH")]
    tabellen = tables_per_tier(rijen, lambda r: (r[1], (r[1] or "").title()))
    assert tabellen == (
        TierTable("Tier Fe", (("c", "FE"),)),
        TierTable("Tier Batch", (("b", "BATCH"), ("d", "BATCH"))),
        TierTable("Zonder Tier", (("a", None),)),
    )
    assert tables_per_tier([], lambda _: (None, "")) == ()
