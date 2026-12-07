from pathlib import Path
import sqlite3

from debt_radar.db import init_db, save_exhibits
from debt_radar.exhibits import parse_exhibit_index, Exhibit

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_finds_the_credit_agreement():
    html = load("boeing_0000012927-25-000064-index.html")

    exhibits = parse_exhibit_index(html, "0000012927-25-000064")

    assert len(exhibits) == 1

    exhibit = exhibits[0]
    assert exhibit.exhibit_type == "EX-10.1"
    assert exhibit.document_name == "a202508aug258kex101.htm"
    assert exhibit.document_url == (
        "https://www.sec.gov/Archives/edgar/data/12927/000001292725000064/a202508aug258kex101.htm"
    )


def test_drawdown_without_ex10_returns_nothing():
    # The 2020 drawdown has only XBRL data files (EX-101.*), no EX-10.
    html = load("boeing_0000012927-20-000020-index.html")

    exhibits = parse_exhibit_index(html, "0000012927-20-000020")

    assert exhibits == []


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
        document_url="https://example.com/a1/ex101.htm",
    )

    saved = save_exhibits(conn, [in_a1, in_a2])
    assert saved == 2

    count = conn.execute("SELECT COUNT (*) from exhibits").fetchone()[0]
    assert count == 2
