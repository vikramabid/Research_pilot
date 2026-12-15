
import arxiv
import re
from urllib.parse import urlparse


def get_arxiv_metadata(url: str):
    """
    Verify an arXiv paper URL and retrieve its metadata.
    Returns metadata if the paper exists; otherwise returns None.
    """

    try:
        parsed_url = urlparse(url)

        if parsed_url.hostname not in ["arxiv.org", "www.arxiv.org"]:
            return None

        match = re.search(r"/(?:abs|pdf|html)/([^/?#]+)", parsed_url.path)

        if not match:
            return None

        paper_id = match.group(1)
        paper_id = re.sub(r"\.pdf$", "", paper_id)
        paper_id = re.sub(r"v\d+$", "", paper_id)

        client = arxiv.Client()

        search = arxiv.Search(
            id_list=[paper_id],
            max_results=1
        )

        paper = next(client.results(search), None)

        if paper is None:
            return None

        return {
            "verified": True,
            "paper_id": paper.get_short_id(),
            "title": paper.title,
            "authors": [author.name for author in paper.authors],
            "published": paper.published.date().isoformat(),
            "updated": paper.updated.date().isoformat(),
            "abstract": paper.summary,
            "url": paper.entry_id,
            "pdf_url": paper.pdf_url
        }

    except Exception as error:
        print(f"[arXiv Verifier] Error: {error}")
        return None
