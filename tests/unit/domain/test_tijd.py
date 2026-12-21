"""Weergave van tijdstippen in Europe/Amsterdam (NFR-041, A-42)."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from isk.domain.tijd import format_datum_tijd, to_amsterdam


@pytest.mark.parametrize(
    ("utc", "verwacht"),
    [
        (datetime(2026, 1, 15, 12, 0, tzinfo=UTC), "15-01-2026 13:00"),
        (datetime(2026, 7, 1, 12, 0, tzinfo=UTC), "01-07-2026 14:00"),
        # Zomertijd begint op de laatste zondag van maart om 01:00 UTC (29-03-2026).
        (datetime(2026, 3, 29, 0, 59, tzinfo=UTC), "29-03-2026 01:59"),
        (datetime(2026, 3, 29, 1, 0, tzinfo=UTC), "29-03-2026 03:00"),
        # Zomertijd eindigt op de laatste zondag van oktober om 01:00 UTC (25-10-2026).
        (datetime(2026, 10, 25, 0, 59, tzinfo=UTC), "25-10-2026 02:59"),
        (datetime(2026, 10, 25, 1, 0, tzinfo=UTC), "25-10-2026 02:00"),
        (datetime(2026, 12, 31, 23, 30, tzinfo=UTC), "01-01-2027 00:30"),
    ],
)
def test_nfr041_tijdstip_wordt_in_amsterdamse_tijd_getoond(utc: datetime, verwacht: str) -> None:
    assert format_datum_tijd(utc) == verwacht


def test_nfr041_tijdstip_in_andere_tijdzone_wordt_omgerekend() -> None:
    newyork = datetime(2026, 1, 15, 7, 0, tzinfo=UTC).astimezone(timezone(timedelta(hours=-5)))
    assert to_amsterdam(newyork).hour == 8


def test_nfr041_leeg_tijdstip_geeft_lege_tekst() -> None:
    assert format_datum_tijd(None) == ""


def test_nfr041_tijdstip_zonder_tijdzone_wordt_geweigerd() -> None:
    with pytest.raises(ValueError, match="tijdzone"):
        to_amsterdam(datetime(2026, 1, 1, 12, 0))
