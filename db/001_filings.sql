CREATE TABLE filings (
    accession        TEXT PRIMARY KEY,
    cik              TEXT NOT NULL,
    form             TEXT NOT NULL,
    filing_date      DATE NOT NULL,
    acceptance_ts    TIMESTAMPTZ NOT NULL,
    items            TEXT NOT NULL,
    primary_document TEXT NOT NULL
);