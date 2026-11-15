from datetime import date, datetime, timezone

from debt_radar.candidates import CandidateFiling, select_candidate_filings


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


def test_keeps_only_8ks_with_item_1_01_or_2_03():
    submissions = make_submissions(
        [
            row("A1", "8-K", "1.01,9.01"),
            row("A2", "10-Q", ""),
            row("A3", "8-K", "5.02,9.01"),
            row("A4", "8-K", "2.03"),
        ]
    )

    result = select_candidate_filings("12927", submissions)

    assert [c.accession for c in result] == ["A1", "A4"]


def test_excludes_amended_8ks():
    # Decision for v1: 8-K/A amends an earlier 8-K; skip it for now.
    submissions = make_submissions([row("A1", "8-K/A", "1.01")])

    assert select_candidate_filings("12927", submissions) == []


def test_candidate_fields_are_typed():
    submissions = make_submissions([row("A1", "8-K", "1.01,9.01")])

    candidate = select_candidate_filings("12927", submissions)[0]

    assert candidate == CandidateFiling(
        cik="12927",
        accession="A1",
        form="8-K",
        filing_date=date(2026, 10, 27),
        acceptance_ts=datetime(2026, 10, 27, 11, 30, 23, tzinfo=timezone.utc),
        items=("1.01", "9.01"),
        primary_document="A1.htm",
    )


def test_items_with_spaces_are_cleaned():
    submissions = make_submissions([row("A1", "8-K", "2.03, 9.01")])

    candidate = select_candidate_filings("12927", submissions)[0]

    assert candidate.items == ("2.03", "9.01")


def test_empty_submissions_return_no_candidates():
    assert select_candidate_filings("12927", make_submissions([])) == []
