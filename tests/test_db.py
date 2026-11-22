import sqlite3
from debt_radar.db import init_db


def test_init_db_is_repeatable_and_keys_on_accession():

    conn = sqlite3.connect(":memory:")

    init_db(conn)
    init_db(conn)

    conn.execute(
        "INSERT INTO filings (accession, cik, form, filing_date, acceptance_ts, items, primary_document) "
        "VALUES (?, ?, ?, ? ,? ,? ,?)",
        (
            "A1",
            "12927",
            "8-K",
            "2026-10-27",
            "2026-10-27T11:30:23+00:00",
            "1.01, 9.01",
            "a1.htm",
        ),
    )

    conn.execute(
        "INSERT INTO filings (accession, cik, form, filing_date, acceptance_ts, items, primary_document) "
        "VALUES (?, ?, ?, ? ,? ,? ,?)",
        (
            "A2",
            "12927",
            "8-K",
            "2026-10-27",
            "2026-10-27T11:30:23+00:00",
            "1.01, 9.01",
            "a1.htm",
        ),
    )

    count = conn.execute("SELECT COUNT(*) from filings").fetchone()[0]
    assert count == 2
