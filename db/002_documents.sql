CREATE TABLE documents (
    accession     TEXT NOT NULL REFERENCES filings (accession),
    exhibit_type  TEXT NOT NULL,
    description   TEXT NOT NULL,
    document_name TEXT NOT NULL,
    document_url  TEXT NOT NULL,
    PRIMARY KEY (accession, document_name)
);