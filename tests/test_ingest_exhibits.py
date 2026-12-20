import sqlite3
from pathlib import Path

import httpx

from debt_radar.db import init_db
from debt_radar.exhibits import index_url
from debt_radar.ingest import ingest_exhibits

FIXTURES = Path(__file__).parent / "fixtures"
WITH_EX10 = "0000012927-25-000064"
DRAWDOWN = "0000012927-20-000020"
UNKNOWN = "0000012927-24-000001"


def load(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


class FakePages:
    """Stands in for EdgarClient: serves pages from a dict, errors otherwise."""

    def __init__(self, pages):
        self.pages = pages

    def get_text(self, url):
        if url not in self.pages:
            raise httpx.HTTPError(f"no page for {url}")
        return self.pages[url]


def seed(conn, accession):
    conn.execute(
        "INSERT INTO filings (accession, cik, form, filing_date, acceptance_ts, items, primary_document) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            accession,
            "12927",
            "8-K",
            "2026-10-27",
            "2026-10-27T11:30:23+00:00",
            "1.01",
            "a.htm",
        ),
    )


def make_db(*accessions):
    conn = sqlite3.connect(":memory:")
    init_db(conn)
    for accession in accessions:
        seed(conn, accession)
    return conn


def test_ingest_saves_skips_failures_and_is_repeatable():
    conn = make_db(WITH_EX10, DRAWDOWN, UNKNOWN)
    client = FakePages(
        {
            index_url("12927", WITH_EX10): load(
                "boeing_0000012927-25-000064-index.html"
            ),
            index_url("12927", DRAWDOWN): load(
                "boeing_0000012927-20-000020-index.html"
            ),
        }
    )

    assert ingest_exhibits(conn, client) == (3, 1)
    assert ingest_exhibits(conn, client) == (0, 1)

    count = conn.execute("SELECT COUNT(*) FROM exhibits").fetchone()[0]
    assert count == 3


def test_page_without_a_document_table_is_skipped():
    conn = make_db(WITH_EX10, DRAWDOWN)
    client = FakePages(
        {
            index_url("12927", WITH_EX10): load(
                "boeing_0000012927-25-000064-index.html"
            ),
            index_url("12927", DRAWDOWN): "<html></html>",  # parser raises ValueError
        }
    )

    assert ingest_exhibits(conn, client) == (2, 1)
