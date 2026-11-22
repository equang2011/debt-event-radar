import httpx
import pytest

from debt_radar.edgar import EdgarClient

DOC_URL = "https://www.sec.gov/Archives/edgar/data/12927/000162828026067411/doc.htm"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK0000012927.json"
BODY = "<html>line one\r\nline two</html>"


class FakeClock:
    """Stands in for real time: sleeping just moves the clock forward, instantly."""

    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def make_client(cache_dir, responses, fake, max_retries=3):
    """Client whose network replays `responses` in order and records each request.

    Each item is a status code (int) or an exception class to raise.
    """
    calls = []

    def handler(request):
        calls.append(str(request.url))
        item = responses[min(len(calls), len(responses)) - 1]
        if isinstance(item, type) and issubclass(item, Exception):
            raise item("simulated failure", request=request)
        return httpx.Response(item, text=BODY)

    client = EdgarClient(
        "test-agent test@example.com",
        cache_dir=cache_dir,
        transport=httpx.MockTransport(handler),
        sleep=fake.sleep,
        clock=fake.clock,
        max_retries=max_retries,
    )
    return client, calls


# --- Cache ---------------------------------------------------------------


def test_archive_document_is_fetched_once_and_cached_exactly(tmp_path):
    client, calls = make_client(tmp_path, [200], FakeClock())

    fresh = client.get_text(DOC_URL)
    cached = client.get_text(DOC_URL)

    assert len(calls) == 1
    assert cached == fresh == BODY


def test_cache_persists_across_clients(tmp_path):
    first, first_calls = make_client(tmp_path, [200], FakeClock())
    second, second_calls = make_client(tmp_path, [200], FakeClock())

    first.get_text(DOC_URL)
    second.get_text(DOC_URL)

    assert len(first_calls) == 1
    assert len(second_calls) == 0


def test_non_archive_urls_are_not_cached(tmp_path):
    client, calls = make_client(tmp_path, [200], FakeClock())

    client.get_text(SUBMISSIONS_URL)
    client.get_text(SUBMISSIONS_URL)

    assert len(calls) == 2
    assert list(tmp_path.iterdir()) == []


def test_failed_request_is_not_cached(tmp_path):
    client, _ = make_client(tmp_path, [404], FakeClock())

    with pytest.raises(httpx.HTTPStatusError):
        client.get_text(DOC_URL)

    assert list(tmp_path.iterdir()) == []


# --- Rate limiting ---------------------------------------------------------


def test_back_to_back_requests_wait_min_interval(tmp_path):
    fake = FakeClock()
    client, _ = make_client(tmp_path, [200], fake)

    client.get_text(SUBMISSIONS_URL)
    client.get_text(SUBMISSIONS_URL)

    assert fake.sleeps == [pytest.approx(0.15)]


def test_no_wait_when_enough_time_has_passed(tmp_path):
    fake = FakeClock()
    client, _ = make_client(tmp_path, [200], fake)

    client.get_text(SUBMISSIONS_URL)
    fake.now += 1.0
    client.get_text(SUBMISSIONS_URL)

    assert fake.sleeps == []


def test_cache_hits_do_not_wait(tmp_path):
    fake = FakeClock()
    client, _ = make_client(tmp_path, [200], fake)

    client.get_text(DOC_URL)
    client.get_text(DOC_URL)  # served from disk

    assert fake.sleeps == []


# --- Retries ---------------------------------------------------------------


def test_temporary_error_is_retried_with_backoff(tmp_path):
    fake = FakeClock()
    client, calls = make_client(tmp_path, [503, 503, 200], fake)

    assert client.get_text(SUBMISSIONS_URL) == BODY
    assert len(calls) == 3
    assert fake.sleeps == [1, 2]


def test_timeout_is_retried(tmp_path):
    fake = FakeClock()
    client, calls = make_client(tmp_path, [httpx.ReadTimeout, 200], fake)

    assert client.get_text(SUBMISSIONS_URL) == BODY
    assert len(calls) == 2


def test_not_found_is_not_retried(tmp_path):
    fake = FakeClock()
    client, calls = make_client(tmp_path, [404], fake)

    with pytest.raises(httpx.HTTPStatusError):
        client.get_text(SUBMISSIONS_URL)

    assert len(calls) == 1
    assert fake.sleeps == []


def test_gives_up_after_max_retries(tmp_path):
    fake = FakeClock()
    client, calls = make_client(tmp_path, [503], fake)

    with pytest.raises(httpx.HTTPStatusError):
        client.get_text(SUBMISSIONS_URL)

    assert len(calls) == 4  # first try + 3 retries
    assert fake.sleeps == [1, 2, 4]


def test_retry_429_response_succeeds(tmp_path):
    fake = FakeClock()

    client, calls = make_client(tmp_path, [429, 200], fake)

    assert client.get_text(SUBMISSIONS_URL) == BODY
    assert len(calls) == 2
    assert fake.sleeps == [1]


def test_max_retries_equals_zero(tmp_path):
    fake = FakeClock()

    client, calls = make_client(tmp_path, [429, 200], fake, max_retries=0)

    with pytest.raises(httpx.HTTPStatusError):
        client.get_text(SUBMISSIONS_URL)

    assert len(calls) == 1
    assert fake.sleeps == []


"""


Test 2 (a bit harder): max_retries=0 means one attempt and no retries. make_client doesn’t accept max_retries, so you’ll need to build the EdgarClient yourself in the test, or add a parameter to make_client. That design choice is yours.
"""
