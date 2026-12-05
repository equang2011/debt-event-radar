# Experiment Log

## 2026-11-28
- Error policy (skip failed issuers, report), FakeClient tests for run_ingest, SEC User-Agent from .env.
- Exhibit fixtures saved via EdgarClient (browser "Save as" alters HTML and links, so fixtures must come through the production code path).
- Lesson: "EX-10" substring matches "EX-101" XBRL files, so the rule must be type.startswith("EX-10.").

## 2026-11-15
- Built: pip-installable package (`pip install -e ".[dev]"`); EdgarClient rate limiting (0.15s gap) and retries with backoff (1s/2s/4s) on 429/5xx/timeouts. 23 tests.
- Learned: pyproject sections belong to different tools; retry only temporary errors; time.monotonic for measuring gaps, wall clock for timestamps.
- Next: SQLite `filings` table and `save_candidates` (idempotent on accession).


## 2026-11-14

**Built**
- `parse_acceptance_ts()`: parses SEC `acceptanceDateTime`, rejects values with no timezone, normalizes to UTC. 7 tests.
- `EdgarClient` in `debt_radar/edgar.py` with an on-disk cache for `/Archives/` documents (immutable once accepted); submissions JSON is always fetched fresh. 4 tests, using a fake network (`httpx.MockTransport`).
- `CandidateFiling` (Pydantic) and `select_candidate_filings()`: 8-Ks tagged Item 1.01 or 2.03, typed fields. 5 tests. 16 tests total.
- Scripts switched to the new client.

**Metric**
- Boeing (CIK 12927): 111 8-Ks -> 23 candidates. The items filter removes ~80% of index-page fetches.
- First candidate (accepted 2026-08-28 20:43:54 UTC) matches the filing header checked by hand on 2026-11-11 (16:43:54 Eastern).

**Learned**
- `astimezone()` on a naive datetime silently assumes the machine's local timezone, so check for a timezone before converting. A test caught this.
- Windows needs the `tzdata` package for `zoneinfo`.
- Windows text mode turns `\n` into `\r\n` on write; the cache uses `newline=""` so cached text matches the original exactly.
- Every field read inside a loop over `recent` needs `[i]` (parallel lists).
- `("1.01",) != ["1.01"]`: tuples and lists are never equal.

**Open questions**
- Item 1.01 alone may flag non-financing agreements (e.g. 2024-10-31, items 1.01/3.03/5.03). Check precision at the exhibit level.
- 8-K/A excluded in v1; revisit if amendments carry financing exhibits.

**Next**
- Store candidates in a SQLite `filings` table.

## 2026-11-11

- used script to check acceptance time
- acceptance time is 4 hours ahead of time in header
- decision: Use the JSON acceptanceDateTime (verified UTC) to store

## 2026-11-09
- Learned: recent is a dict of parallel lists; acceptanceDateTime looks like UTC.
- Gotcha: python scripts/x.py fails; use python -m (sys.path[0] is the script's folder).
- Next: verify timestamp against filing header; parse_acceptance_ts() + test.


## 2026-08-29 — TF-IDF Logistic Regression v2

### Dataset
- 99 labeled EX-10 exhibits
- 39 positive / 60 negative
- 75/25 stratified train-test split

### Representation
- TF-IDF
- English stop words
- unigrams + bigrams
- 190,421 features

### Result
- 25/25 held-out predictions correct
- weakest positive probability: 0.508
- positive features included lender, borrower, administrative agent, revolving, credit
- negative features included award, shares, plan, employee, stock

### Interesting failure/risk
- 0.508 example was a securitization omnibus amendment.
- Likely harder because vocabulary differs from conventional corporate credit agreements.
- Random split may leak issuer/document-family similarity.

### Next experiment
- Evaluate on unseen issuer(s) rather than another random split.