import sqlite3

from debt_radar.candidates import CandidateFiling
from debt_radar.exhibits import Exhibit


def init_db(conn: sqlite3.Connection) -> None:

    conn.execute("""
        CREATE TABLE IF NOT EXISTS filings (
            cik TEXT NOT NULL,
            accession TEXT PRIMARY KEY NOT NULL,
            form TEXT NOT NULL,
            filing_date TEXT NOT NULL,
            acceptance_ts TEXT NOT NULL,
            items TEXT NOT NULL,
            primary_document TEXT NOT NULL
            )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS exhibits (
            accession TEXT NOT NULL,
            exhibit_type TEXT NOT NULL,
            description TEXT NOT NULL,
            document_name TEXT NOT NULL,
            document_url TEXT NOT NULL,
            PRIMARY KEY (accession, document_name)
        )
    """)

    conn.commit()


def save_candidates(conn: sqlite3.Connection, candidates: list[CandidateFiling]) -> int:
    """Insert candidates, skipping ones already stored. Returns how many were new."""
    count = 0
    for c in candidates:
        # convert filing date, acceptance ts, items
        filing_date = c.filing_date.isoformat()
        acceptance_ts = c.acceptance_ts.isoformat()
        items = ",".join(c.items)

        cursor = conn.execute(
            "INSERT OR IGNORE INTO filings (accession,    cik, form, filing_date, acceptance_ts, items, primary_document) VALUES (?, ?, ?, ? ,? ,? ,?)",
            (
                c.accession,
                c.cik,
                c.form,
                filing_date,
                acceptance_ts,
                items,
                c.primary_document,
            ),
        )

        count += cursor.rowcount
    conn.commit()
    return count


def save_exhibits(conn: sqlite3.Connection, exhibits: list[Exhibit]) -> int:
    """Insert exhibits, skipping ones already stored. Returns how many were new."""
    count = 0
    for e in exhibits:

        cursor = conn.execute(
            "INSERT OR IGNORE INTO exhibits (accession, exhibit_type, description, document_name, document_url) VALUES (?, ?, ?, ? ,?)",
            (
                e.accession,
                e.exhibit_type,
                e.description,
                e.document_name,
                e.document_url,
            ),
        )
        count += cursor.rowcount
    conn.commit()
    return count
