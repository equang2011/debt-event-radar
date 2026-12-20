from datetime import date, datetime, timezone
import sqlite3

from debt_radar.candidates import CandidateFiling
from debt_radar.exhibits import Exhibit
from debt_radar.db import init_db, save_candidates, save_exhibits, start_run, finish_run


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
            "1.01,9.01",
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
            "1.01,9.01",
            "a1.htm",
        ),
    )

    count = conn.execute("SELECT COUNT(*) from filings").fetchone()[0]
    assert count == 2


def test_save_candidates_skips_already_stored_filings():
    conn = sqlite3.connect(":memory:")

    filing_a = CandidateFiling(
        cik="12927",
        accession="A1",
        form="8-K",
        filing_date=date(2026, 10, 27),
        acceptance_ts=datetime(2026, 10, 27, 11, 30, 23, tzinfo=timezone.utc),
        items=("1.01", "9.01"),
        primary_document="a1.htm",
    )
    filing_b = CandidateFiling(
        cik="12927",
        accession="B1",
        form="8-K",
        filing_date=date(2026, 10, 27),
        acceptance_ts=datetime(2026, 10, 27, 11, 30, 23, tzinfo=timezone.utc),
        items=("1.01", "9.01"),
        primary_document="a1.htm",
    )
    init_db(conn)

    new = save_candidates(conn, [filing_a, filing_b])
    assert new == 2

    second = save_candidates(conn, [filing_a, filing_b])
    assert second == 0

    count = conn.execute("SELECT COUNT (*) from filings").fetchone()[0]
    assert count == 2


def test_save_exhibit_skips_already_stored():
    conn = sqlite3.connect(":memory:")
    init_db(conn)

    first = Exhibit(
        accession="A1",
        exhibit_type="EX-10.1",
        description="credit agreement",
        document_name="ex101.htm",
        document_url="https://example.com/ex101.htm",
    )
    second = Exhibit(
        accession="A1",
        exhibit_type="EX-10.2",
        description="amendment",
        document_name="ex102.htm",
        document_url="https://example.com/ex102.htm",
    )

    first_count = save_exhibits(conn, [first, second])
    assert first_count == 2

    second_count = save_exhibits(conn, [first, second])
    assert second_count == 0

    count = conn.execute("SELECT COUNT (*) from exhibits").fetchone()[0]
    assert count == 2


def test_save_exhibits_allows_same_document_name_in_different_filings():
    conn = sqlite3.connect(":memory:")
    init_db(conn)

    in_a1 = Exhibit(
        accession="A1",
        exhibit_type="EX-10.1",
        description="credit agreement",
        document_name="ex101.htm",
        document_url="https://example.com/a1/ex101.htm",
    )
    in_a2 = Exhibit(
        accession="A2",
        exhibit_type="EX-10.1",
        description="credit agreement",
        document_name="ex101.htm",
        document_url="https://example.com/a2/ex101.htm",
    )

    saved = save_exhibits(conn, [in_a1, in_a2])
    assert saved == 2

    count = conn.execute("SELECT COUNT (*) from exhibits").fetchone()[0]
    assert count == 2


def test_finished_run_records_ok_status_counts_and_finish_time():
    conn = sqlite3.connect(":memory:")
    init_db(conn)

    run_id = start_run(conn)
    finish_run(conn, run_id, "ok", 5, 3, 1)

    row = conn.execute(
        "SELECT status, new_filings, new_exhibits, failed, finished_at, error "
        "FROM ingest_run WHERE id = ?",
        (run_id,),
    ).fetchone()
    assert row[0] == "ok"  # status
    assert row[1:4] == (5, 3, 1)  # the three counts, as a tuple
    assert row[4] is not None  # finished_at was set
    assert row[5] is None  # no error on a good run


def test_unfinished_run_stays_running_with_null_counts():
    conn = sqlite3.connect(":memory:")
    init_db(conn)

    run_id = start_run(conn)  # no finish_run: this is what a crash leaves

    row = conn.execute(
        "SELECT status, new_filings, new_exhibits, failed, finished_at, error "
        "FROM ingest_run WHERE id = ?",
        (run_id,),
    ).fetchone()  # same SELECT as above
    assert row[0] == "running"  # status is still 'running'
    assert row[1:4] == (None, None, None)  # finished_at and all three counts are None
