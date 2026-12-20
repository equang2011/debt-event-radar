from urllib.parse import urljoin

from bs4 import BeautifulSoup
from pydantic import BaseModel

SEC_BASE_URL = "https://www.sec.gov"


def index_url(cik: str, accession: str) -> str:
    """URL of a filing's index page on EDGAR."""
    folder = accession.replace("-", "")
    return (
        f"{SEC_BASE_URL}/Archives/edgar/data/{int(cik)}/{folder}/{accession}-index.html"
    )


class Exhibit(BaseModel):
    accession: str
    exhibit_type: str
    description: str
    document_name: str
    document_url: str


DROPPED_PREFIXES = (
    "EX-101.",
    "EX-104",
)  # XBRL and cover-page data: machine files, not documents


def is_kept(exhibit_type: str) -> bool:
    """True for documents worth storing: the main 8-K and every exhibit except machine data."""
    clean = exhibit_type.strip()
    if clean.startswith(DROPPED_PREFIXES):
        return False
    return clean in ("8-K", "8-K/A") or clean.startswith("EX-")


def parse_exhibit_index(html: str, accession: str) -> list[Exhibit]:
    """Return the EX-10 exhibits listed in a filing's index page."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", summary="Document Format Files")

    if table is None:
        raise ValueError(f"No document table found for {accession}")

    exhibits = []
    for row in table.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) < 4:
            continue

        exhibit_type = cells[3].get_text(strip=True)
        if not is_kept(exhibit_type):
            continue

        description = cells[1].get_text(strip=True)
        link = cells[2].find("a")
        document_name = link.get_text(strip=True)
        document_url = urljoin(SEC_BASE_URL, link["href"])

        exhibits.append(
            Exhibit(
                accession=accession,
                exhibit_type=exhibit_type,
                description=description,
                document_name=document_name,
                document_url=document_url,
            )
        )

    return exhibits
