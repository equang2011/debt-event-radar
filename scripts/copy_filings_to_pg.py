"""One-off: copy filings from the SQLite database into Postgres."""

import sqlite3

import psycopg

from debt_radar.candidates import CandidateFiling
from debt_radar.pg import save_candidates

PG_DSN = (
    "host=127.0.0.1 port=5433 dbname=radar user=postgres password=dev"  # local only
)


def main() -> None:
    source = sqlite3.connect("data/radar.db")
    source.row_factory = sqlite3.Row  # rows behave like dicts

    candidates = []
    for row in source.execute("SELECT * FROM filings"):
        fields = dict(row)
        fields["items"] = tuple(fields["items"].split(","))
        candidates.append(CandidateFiling(**fields))

    with psycopg.connect(PG_DSN) as target:
        new = save_candidates(target, candidates)

    print(f"Read {len(candidates)} from SQLite, inserted {new} into Postgres")


if __name__ == "__main__":
    main()
