from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from debt_radar.timestamps import parse_acceptance_ts

EASTERN = ZoneInfo("America/New_York")


def test_parses_sec_json_value_as_utc():
    ts = parse_acceptance_ts("2026-10-27T11:30:23.000Z")
    assert ts == datetime(2026, 10, 27, 11, 30, 23, tzinfo=timezone.utc)
    assert ts.utcoffset().total_seconds() == 0


def test_matches_filing_header_in_daylight_time():
    # Verified 2026-11-11: accession 0001628280-26-067411,
    # header ACCEPTANCE-DATETIME 20261027073023 (Eastern)
    ts = parse_acceptance_ts("2026-10-27T11:30:23.000Z")
    assert ts.astimezone(EASTERN).strftime("%Y%m%d%H%M%S") == "20261027073023"


def test_eastern_conversion_in_standard_time():
    # Constructed example: in winter, Eastern is UTC-5
    ts = parse_acceptance_ts("2026-12-01T15:00:00.000Z")
    assert ts.astimezone(EASTERN).hour == 10


def test_other_offsets_are_normalized_to_utc():
    ts = parse_acceptance_ts("2026-10-27T07:30:23-04:00")
    assert ts == datetime(2026, 10, 27, 11, 30, 23, tzinfo=timezone.utc)
    assert ts.tzinfo == timezone.utc


@pytest.mark.parametrize("bad", ["2026-10-27T11:30:23", "not a timestamp", ""])
def test_rejects_naive_or_malformed(bad):
    with pytest.raises(ValueError):
        parse_acceptance_ts(bad)
