import sqlite3

from debt_radar.candidates import CandidateFiling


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
    conn.commit()


def save_candidates(conn: sqlite3.Connection, candidates: list[CandidateFiling]) -> int:
    """Insert candidates, skipping ones already stored. Returns how many were new."""
    pass
