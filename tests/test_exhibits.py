from pathlib import Path

from debt_radar.exhibits import parse_exhibit_index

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
