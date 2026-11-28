import sqlite3

import httpx

from debt_radar.db import init_db
from debt_radar.ingest import run_ingest


def make_submissions(rows):
    """Build a submissions dict in SEC's parallel-list shape from simple row dicts."""
    keys = [
        "accessionNumber",
        "form",
        "filingDate",
        "acceptanceDateTime",
        "items",
        "primaryDocument",
    ]
    return {"filings": {"recent": {k: [row[k] for row in rows] for k in keys}}}


def row(accession, form, items, accepted="2026-10-27T11:30:23.000Z"):
    return {
        "accessionNumber": accession,
        "form": form,
        "filingDate": accepted[:10],
        "acceptanceDateTime": accepted,
        "items": items,
        "primaryDocument": f"{accession}.htm",
    }


class FakeClient:
    """Stands in for EdgarClient: returns prepared submissions, no network."""

    def __init__(self, submissions_by_cik, failing_ciks=()):
        self.submissions_by_cik = submissions_by_cik
        self.failing_ciks = failing_ciks

    def get_submissions(self, cik):
        if cik in self.failing_ciks:
            raise httpx.ConnectError("simulated outage")

        return self.submissions_by_cik[cik]


def setup(failing_ciks=()):
    conn = sqlite3.connect(":memory:")
    init_db(conn)
    issuers = [{"name": "One", "cik": "1"}, {"name": "Two", "cik": "2"}]
    client = FakeClient(
        {
            "1": make_submissions([row("A1", "8-K", "1.01")]),
            "2": make_submissions([row("B1", "8-K", "2.03")]),
        },
        failing_ciks=failing_ciks,
    )
    return conn, client, issuers


def test_saves_candidates_from_every_issuer():
    conn = sqlite3.connect(":memory:")
    init_db(conn)
    issuers = [{"name": "One", "cik": "1"}, {"name": "Two", "cik": "2"}]
    client = FakeClient(
        {
            "1": make_submissions([row("A1", "8-K", "1.01")]),
            "2": make_submissions([row("B1", "8-K", "2.03")]),
        }
    )

    new_count = run_ingest(conn, client, issuers)
    assert new_count == 2

    count = conn.execute("SELECT COUNT(*) from filings").fetchone()[0]
    assert count == 2


def test_second_run_adds_nothing():
    conn = sqlite3.connect(":memory:")
    init_db(conn)

    issuers = [{"name": "One", "cik": "1"}, {"name": "Two", "cik": "2"}]
    client = FakeClient(
        {
            "1": make_submissions([row("A1", "8-K", "1.01")]),
            "2": make_submissions([row("B1", "8-K", "2.03")]),
        }
    )

    new_count = run_ingest(conn, client, issuers)
    assert new_count == 2

    count = conn.execute("SELECT COUNT(*) from filings").fetchone()[0]
    assert count == 2

    second_new_count = run_ingest(conn, client, issuers)
    assert second_new_count == 0

    count = conn.execute("SELECT COUNT(*) from filings").fetchone()[0]
    assert count == 2


def test_failing_issuer_is_skipped():
    conn = sqlite3.connect(":memory:")
    init_db(conn)

    issuers = [{"name": "One", "cik": "1"}, {"name": "Two", "cik": "2"}]

    client = FakeClient(
        {
            "1": make_submissions([row("A1", "8-K", "1.01")]),
            "2": make_submissions([row("B1", "8-K", "2.03")]),
        },
        failing_ciks={"1"},
    )

    new_count = run_ingest(conn, client, issuers)
    assert new_count == 1

    count = conn.execute("SELECT COUNT(*) from filings").fetchone()[0]
    assert count == 1
