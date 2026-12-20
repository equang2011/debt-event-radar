"""Run the pipeline: fetch submissions, select candidates, save them."""

import os
import sqlite3
from dotenv import load_dotenv
from pathlib import Path

import httpx


from debt_radar.candidates import select_candidate_filings
from debt_radar.db import init_db, save_candidates, save_exhibits, start_run, finish_run
from debt_radar.edgar import EdgarClient
from debt_radar.exhibits import index_url, parse_exhibit_index

ISSUERS = [
    {"name": "Boeing", "cik": "12927"},
    {"name": "Ford Motor", "cik": "37996"},
    {"name": "AT&T", "cik": "732717"},
    {"name": "HCA Healthcare", "cik": "860730"},
    {"name": "Delta Air Lines", "cik": "27904"},
    {"name": "Devon Energy", "cik": "1090012"},
    {"name": "Pioneer Natural Resources", "cik": "1038357"},
    {"name": "Simon Property Group", "cik": "1063761"},
    {"name": "Macys", "cik": "794367"},
    {"name": "Salesforce", "cik": "1108524"},
    {"name": "Oracle", "cik": "1341439"},
    {"name": "Anywhere Real Estate", "cik": "1398987"},
    {"name": "CIT Group", "cik": "1171825"},
]

DB_PATH = Path("data/radar.db")
CACHE_DIR = Path("data/raw")


def run_ingest(conn, client, issuers) -> int:
    """Fetch, select and save candidates for each issuer. Returns total new filings."""
    total_new = 0
    for issuer in issuers:
        name, cik = issuer["name"], issuer["cik"]

        try:
            submissions = client.get_submissions(cik)

            candidates = select_candidate_filings(cik, submissions)
            new = save_candidates(conn, candidates)
            total_new += new

            print(f"{name} ({cik}): {len(candidates)} candidates, {new} new")
        except httpx.HTTPError as e:
            print(f"FAILED {name} ({cik}): {e}")

    return total_new


def ingest_exhibits(conn, client) -> tuple[int, int]:  # 1. new return type
    """Fetch each stored filing's index page and save its EX-10 exhibits.

    Returns (new exhibits, failed filings)."""
    rows = conn.execute(
        "SELECT cik, accession FROM filings ORDER by accession"
    ).fetchall()
    total = 0
    failed = 0  # 2. start a counter
    for cik, accession in rows:
        try:
            html = client.get_text(index_url(cik, accession))
            exhibits = parse_exhibit_index(html, accession)
            total += save_exhibits(conn, exhibits)
        except (httpx.HTTPError, ValueError) as e:
            print(f"FAILED {accession}: {e}")
            failed += 1  # 3. count it
    return total, failed  #    and return both


def main() -> None:
    load_dotenv()
    user_agent = os.environ.get("SEC_USER_AGENT")

    if not user_agent:
        raise SystemExit("Set SEC_USER_AGENT in a .env file (see .env.example)")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    init_db(conn)
    client = EdgarClient("debt-event-radar ericwquang@gmail.com", cache_dir=CACHE_DIR)
    run_id = start_run(conn)

    try:
        total = run_ingest(conn, client, ISSUERS)
        print(f"Total new filings: {total}")

        exhibits_new, exhibits_failed = ingest_exhibits(conn, client)
        print(f"Total new exhibits: {exhibits_new} ({exhibits_failed} filings failed)")

        finish_run(conn, run_id, "ok", total, exhibits_new, exhibits_failed)

    except Exception as e:
        finish_run(conn, run_id, "failed", None, None, None, error=repr(e))
        raise


if __name__ == "__main__":
    main()
