
import re
from urllib.parse import urlparse


def normalize_url(url: str) -> str:
    """Normalize URLs for comparison."""
    url = url.strip().rstrip(".,;)")
    return url.rstrip("/")


def verify_citations(answer: str, verified_sources: list):
    """Verify inline citations and their reference URLs."""

    # Support: ## References and ## 7. References
    sections = re.split(
        r"(?im)^[ \t]*#{1,6}[ \t]*(?:\d+\.[ \t]*)?References\b.*$",
        answer,
        maxsplit=1
    )

    if len(sections) < 2:
        return {
            "valid": False,
            "message": "References section not found.",
            "verified_citations": [],
            "missing_citations": [],
            "invalid_urls": []
        }

    report_body = sections[0]
    reference_text = sections[1]

    citation_numbers = set(
        re.findall(r"\[(\d+)\]", report_body)
    )

    verified_citations = []
    missing_citations = []
    invalid_urls = []

    # Support both [1] and 1. reference formats
    entry_pattern = re.compile(
        r"(?ms)^[ \t]*(?:[*+\-][ \t]*)?(?:\[(\d+)\]|(\d+)\.)[ \t]*"
        r"(.*?)(?=^[ \t]*(?:[*+\-][ \t]*)?(?:\[\d+\]|\d+\.)[ \t]|\Z)"
    )

    references = {}

    for match in entry_pattern.finditer(reference_text):
        number = match.group(1) or match.group(2)
        references[number] = match.group(3)

    for number in citation_numbers:

        source = next(
            (
                item for item in verified_sources
                if str(item.get("index")) == number
            ),
            None
        )

        if not source or number not in references:
            missing_citations.append(number)
            continue

        reference_entry = references[number]

        urls = re.findall(
            r"https?://[^\s<>`]+",
            reference_entry
        )

        if not urls:
            invalid_urls.append(number)
            continue

        reference_url = normalize_url(urls[0])
        source_url = normalize_url(source.get("url", ""))

        try:
            parsed = urlparse(reference_url)

            valid_format = (
                parsed.scheme in ["http", "https"]
                and bool(parsed.netloc)
            )

        except Exception:
            valid_format = False

        if not valid_format or reference_url != source_url:
            invalid_urls.append(number)
            continue

        verified_citations.append(number)

    all_valid = (
        not missing_citations
        and not invalid_urls
    )

    return {
        "valid": all_valid,
        "message": (
            "All citations and URLs are verified."
            if all_valid
            else "Some citations or reference URLs are invalid."
        ),
        "verified_citations": sorted(verified_citations, key=int),
        "missing_citations": sorted(missing_citations, key=int),
        "invalid_urls": sorted(invalid_urls, key=int)
    }
