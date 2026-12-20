from datetime import datetime, timezone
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

    conn.execute("""
        CREATE TABLE IF NOT EXISTS ingest_run (
            id INTEGER PRIMARY KEY,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            status TEXT NOT NULL CHECK (status IN ('running', 'ok', 'failed')),
            new_filings INTEGER,
            new_exhibits INTEGER,
            failed INTEGER,
            error TEXT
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


def start_run(conn) -> int:
    """Record that a run started. Returns its id."""
    started_at = datetime.now(timezone.utc).isoformat()
    cursor = conn.execute(
        "INSERT INTO ingest_run (started_at, status) VALUES (?, ?)",
        (started_at, "running"),
    )
    conn.commit()
    return cursor.lastrowid


def finish_run(
    conn, run_id, status, new_filings, new_exhibits, failed, error=None
) -> None:
    """Record how a run ended."""
    finished_at = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """UPDATE ingest_run
           SET finished_at = ?, status = ?, new_filings = ?,
               new_exhibits = ?, failed = ?, error = ?
           WHERE id = ?""",
        (finished_at, status, new_filings, new_exhibits, failed, error, run_id),
    )
    conn.commit()
