"""HTTP client for SEC EDGAR, with an on-disk cache for archive documents."""

import hashlib
from pathlib import Path

import httpx

# Documents under /Archives/ never change once a filing is accepted, so they are
# safe to cache forever. Submissions JSON changes as new filings arrive, so it
# is always fetched fresh.
ARCHIVES_PREFIX = "https://www.sec.gov/Archives/"


class EdgarClient:
    BASE_URL = "https://data.sec.gov"

    def __init__(
        self,
        user_agent: str,
        cache_dir: Path | None = None,
        transport: httpx.BaseTransport | None = None,
    ):
        self.client = httpx.Client(
            headers={"User-Agent": user_agent},
            timeout=15.0,
            transport=transport,
        )
        self.cache_dir = cache_dir

    def get_submissions(self, cik: str) -> dict:
        cik = cik.strip().zfill(10)
        response = self.client.get(f"{self.BASE_URL}/submissions/CIK{cik}.json")
        response.raise_for_status()
        return response.json()

    def get_text(self, url: str) -> str:
        cache_path = self._cache_path(url)
        if cache_path is not None and cache_path.exists():
            with cache_path.open(encoding="utf-8", newline="") as f:
                return f.read()

        response = self.client.get(url)
        response.raise_for_status()
        text = response.text

        if cache_path is not None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = cache_path.with_suffix(".tmp")
            with tmp_path.open("w", encoding="utf-8", newline="") as f:
                f.write(text)
            tmp_path.replace(cache_path)
        return text

    def _cache_path(self, url: str) -> Path | None:
        if self.cache_dir is None or not url.startswith(ARCHIVES_PREFIX):
            return None
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{key}.html"
