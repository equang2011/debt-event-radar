"""Postgres storage. Will replace db.py once everything is moved over."""

import psycopg

from debt_radar.candidates import CandidateFiling


def save_candidates(conn: psycopg.Connection, candidates: list[CandidateFiling]) -> int:
    """Insert candidates, skipping ones already stored. Returns how many were new."""
    count = 0
    for c in candidates:
        cursor = conn.execute(
            """INSERT INTO filings
                   (accession, cik, form, filing_date, acceptance_ts, items, primary_document)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (accession) DO NOTHING""",
            (
                c.accession,
                c.cik,
                c.form,
                c.filing_date,
                c.acceptance_ts,
                ",".join(c.items),
                c.primary_document,
            ),
        )
        count += cursor.rowcount
    conn.commit()
    return count
