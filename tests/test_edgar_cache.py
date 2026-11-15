import httpx
import pytest

from debt_radar.edgar import EdgarClient

DOC_URL = "https://www.sec.gov/Archives/edgar/data/12927/000162828026067411/doc.htm"
BODY = "<html>line one\r\nline two</html>"


def make_client(cache_dir, calls, status=200):
    """Client whose 'network' is a fake that records each request."""

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(status, text=BODY)

    return EdgarClient(
        "test-agent test@example.com",
        cache_dir=cache_dir,
        transport=httpx.MockTransport(handler),
    )


def test_archive_document_is_fetched_once_and_cached_exactly(tmp_path):
    calls = []
    client = make_client(tmp_path, calls)

    fresh = client.get_text(DOC_URL)
    cached = client.get_text(DOC_URL)

    assert len(calls) == 1
    assert cached == fresh == BODY


def test_cache_persists_across_clients(tmp_path):
    calls = []
    make_client(tmp_path, calls).get_text(DOC_URL)
    make_client(tmp_path, calls).get_text(DOC_URL)

    assert len(calls) == 1


def test_non_archive_urls_are_not_cached(tmp_path):
    calls = []
    client = make_client(tmp_path, calls)
    url = "https://data.sec.gov/submissions/CIK0000012927.json"

    client.get_text(url)
    client.get_text(url)

    assert len(calls) == 2
    assert list(tmp_path.iterdir()) == []


def test_failed_request_is_not_cached(tmp_path):
    calls = []
    client = make_client(tmp_path, calls, status=404)

    with pytest.raises(httpx.HTTPStatusError):
        client.get_text(DOC_URL)

    assert list(tmp_path.iterdir()) == []
