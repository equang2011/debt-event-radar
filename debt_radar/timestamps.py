from datetime import datetime, timezone


def parse_acceptance_ts(value: str) -> datetime:
    """Parse SEC submissions acceptanceDateTime into a timezone-aware UTC datetime.

    Raises ValueError if the value is malformed or has no timezone.
    """
    dt = datetime.fromisoformat(value)

    if dt.tzinfo is None:
        raise ValueError(f"Timestamp has no timezone: {value!r}")
    dt = dt.astimezone(timezone.utc)
    return dt
