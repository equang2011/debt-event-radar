class ParentReference(BaseModel):
    title: str                      # "Five-Year Credit Agreement"
    dated_as_of: date | None
    administrative_agent: str | None

class DebtEvent(BaseModel):
    # Where it came from (links back to your pipeline)
    accession: str
    document_name: str
    acceptance_ts: datetime          # when the market could know

    # What kind of event
    event_type: ...                  # new facility? amendment? A&R? (a fixed list of choices)
    agreement_title: str
    effective_date: date | None      # "dated as of", which differs from acceptance_ts

    # The economics
    facility_amount: ...             # a number plus a currency
    maturity_date: date | None

    # The parties
    administrative_agent: str | None
    lead_arrangers: list[str]

    # Covenants
    financial_covenants: list[...]   # e.g. type plus threshold

    # Family linking (M2), captured now
    parent_title: str | None
    parent_date: date | None
    amendment_number: int | None