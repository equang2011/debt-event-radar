"""HTTP client for SEC EDGAR: rate limiting, retries, and an on-disk cache."""

import hashlib
import time
from collections.abc import Callable
from pathlib import Path

import httpx

# Documents under /Archives/ never change once a filing is accepted, so they are
# safe to cache forever. Submissions JSON changes as new filings arrive, so it
# is always fetched fresh.
ARCHIVES_PREFIX = "https://www.sec.gov/Archives/"

# Temporary failures worth retrying: rate limited (429) or server trouble (5xx).
# Anything else (404 not found, 403 forbidden) will not fix itself.
RETRY_STATUSES = {429, 500, 502, 503, 504}


class EdgarClient:
    BASE_URL = "https://data.sec.gov"

    def __init__(
        self,
        user_agent: str,
        cache_dir: Path | None = None,
        transport: httpx.BaseTransport | None = None,
        min_interval: float = 0.15,
        max_retries: int = 3,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.client = httpx.Client(
            headers={"User-Agent": user_agent},
            timeout=15.0,
            transport=transport,
        )
        self.cache_dir = cache_dir
        self.min_interval = min_interval  # seconds between requests; SEC allows 10/s
        self.max_retries = max_retries
        self._sleep = sleep
        self._clock = clock
        self._last_request_at: float | None = None

    def get_submissions(self, cik: str) -> dict:
        cik = cik.strip().zfill(10)
        return self._get(f"{self.BASE_URL}/submissions/CIK{cik}.json").json()

    def get_text(self, url: str) -> str:
        cache_path = self._cache_path(url)
        if cache_path is not None and cache_path.exists():
            with cache_path.open(encoding="utf-8", newline="") as f:
                return f.read()

        text = self._get(url).text

        if cache_path is not None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = cache_path.with_suffix(".tmp")
            with tmp_path.open("w", encoding="utf-8", newline="") as f:
                f.write(text)
            tmp_path.replace(cache_path)
        return text

    def _get(self, url: str) -> httpx.Response:
        """GET with rate limiting, retrying temporary failures with backoff (1s, 2s, 4s)."""

        for i in range(0, self.max_retries + 1):
            is_last_attempt = i == self.max_retries
            self._wait_for_turn()

            try:
                response = self.client.get(url)
            except httpx.TransportError:
                if is_last_attempt:
                    raise
                self._sleep(2**i)
                continue

            if response.status_code in RETRY_STATUSES and not is_last_attempt:
                self._sleep(2**i)
                continue
            response.raise_for_status()
            return response

        # TODO 4: try to send the request
        #   if httpx.TransportError happens:
        #     on the last attempt, let it go up to the caller (section 5, bare raise)
        #     otherwise, sleep 2**attempt and go to the next attempt (continue)

        # TODO 5: if the status is worth retrying AND this isn't the last attempt:
        #     sleep 2**attempt and go to the next attempt

        # TODO 6: raise an error for any bad status, otherwise return the response

    def _wait_for_turn(self) -> None:
        """Sleep just long enough to keep min_interval between requests."""
        if self._last_request_at is not None:
            elapsed = self._clock() - self._last_request_at
            if elapsed < self.min_interval:
                self._sleep(self.min_interval - elapsed)
        self._last_request_at = self._clock()

    def _cache_path(self, url: str) -> Path | None:
        if self.cache_dir is None or not url.startswith(ARCHIVES_PREFIX):
            return None
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{key}.html"
