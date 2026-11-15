from datetime import date, datetime

from pydantic import BaseModel

from debt_radar.timestamps import parse_acceptance_ts

FINANCING_ITEMS = {"1.01", "2.03"}


class CandidateFiling(BaseModel):
    cik: str
    accession: str

    form: str
    filing_date: date
    acceptance_ts: datetime
    items: tuple[str, ...]
    primary_document: str


def select_candidate_filings(cik: str, submissions: dict) -> list[CandidateFiling]:
    """Return 8-K filings tagged with a financing item (1.01 or 2.03)."""
    recent = submissions["filings"]["recent"]
    candidates = []

    for i in range(len(recent["form"])):
        # v1 skips 8-K/A amendments; exact match only.
        if recent["form"][i] != "8-K":
            continue

        items = tuple(
            part.strip() for part in recent["items"][i].split(",") if part.strip()
        )
        if not any(item in FINANCING_ITEMS for item in items):
            continue

        candidates.append(
            CandidateFiling(
                cik=cik,
                accession=recent["accessionNumber"][i],
                form=recent["form"][i],
                filing_date=recent["filingDate"][i],
                acceptance_ts=parse_acceptance_ts(recent["acceptanceDateTime"][i]),
                items=items,
                primary_document=recent["primaryDocument"][i],
            )
        )

    return candidates
