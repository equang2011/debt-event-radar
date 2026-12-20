from pathlib import Path

from debt_radar.exhibits import parse_exhibit_index, is_kept

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_finds_the_credit_agreement():
    html = load("boeing_0000012927-25-000064-index.html")

    exhibits = parse_exhibit_index(html, "0000012927-25-000064")

    assert len(exhibits) == 2

    exhibit = next(e for e in exhibits if e.exhibit_type == "EX-10.1")
    assert exhibit.exhibit_type == "EX-10.1"
    assert exhibit.document_name == "a202508aug258kex101.htm"
    assert exhibit.document_url == (
        "https://www.sec.gov/Archives/edgar/data/12927/000001292725000064/a202508aug258kex101.htm"
    )


def test_drawdown_keeps_only_the_main_8k():
    # The 2020 drawdown has no exhibits in its document table, only the main 8-K.
    html = load("boeing_0000012927-20-000020-index.html")

    exhibits = parse_exhibit_index(html, "0000012927-20-000020")

    assert [e.exhibit_type for e in exhibits] == ["8-K"]


def test_is_kept_keeps_documents_and_drops_machine_files():
    assert is_kept("EX-10.1")
    assert is_kept("EX-4.1")
    assert is_kept("8-K")
    assert not is_kept("EX-101.SCH")
    assert not is_kept("XML")
