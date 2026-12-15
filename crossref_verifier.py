
import re
import requests
from habanero import Crossref


def get_crossref_metadata(doi_or_url: str):
    """
    Verify a research publication using Crossref.
    Accepts a DOI or publisher URL.
    """

    try:
        doi_match = re.search(
            r"10\.\d{4,9}/[-._;()/:A-Z0-9]+",
            doi_or_url,
            re.IGNORECASE
        )

        doi = doi_match.group(0).rstrip(".,;") if doi_match else None

        # If DOI is not present, inspect publisher page metadata
        if not doi:
            response = requests.get(
                doi_or_url,
                headers={"User-Agent": "ResearchPilot/1.0"},
                timeout=15
            )
            response.raise_for_status()

            html = response.text

            patterns = [
                r'<meta[^>]+name=["\']citation_doi["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+property=["\']og:doi["\'][^>]+content=["\']([^"\']+)'
            ]

            for pattern in patterns:
                match = re.search(pattern, html, re.IGNORECASE)

                if match:
                    doi = match.group(1).strip()
                    break

        if not doi:
            return None

        # Verify DOI through Crossref
        cr = Crossref()
        result = cr.works(ids=doi)

        message = result.get("message", {})

        if not message:
            return None

        if message.get("DOI", "").lower() != doi.lower():
            return None

        title_list = message.get("title", [])

        if not title_list:
            return None

        authors = [
            f"{author.get('given', '')} {author.get('family', '')}".strip()
            for author in message.get("author", [])
        ]

        published = (
            message.get("published-print")
            or message.get("published-online")
            or {}
        )

        date_parts = published.get("date-parts", [[]])[0]
        publication_date = "-".join(
            str(part) for part in date_parts
        )

        return {
            "verified": True,
            "doi": message.get("DOI"),
            "title": title_list[0],
            "authors": authors,
            "published": publication_date,
            "publisher": message.get("publisher"),
            "url": f"https://doi.org/{message.get('DOI')}"
        }

    except Exception as error:
        if "404" not in str(error):
            print(f"[Crossref Verifier] Error: {error}")

        return None
