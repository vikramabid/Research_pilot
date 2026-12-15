

from arxiv_verifier import get_arxiv_metadata


test_urls = [
    "https://arxiv.org/abs/2404.18976",
    "https://arxiv.org/pdf/2404.18976",
    "https://arxiv.org/html/2404.18976",
    "https://arxiv.org/abs/9999.99999"
]

for url in test_urls:
    print("\nTesting:", url)

    metadata = get_arxiv_metadata(url)

    if metadata:
        print("VERIFIED")
        print("Paper ID:", metadata["paper_id"])
        print("Title:", metadata["title"])
    else:
        print("NOT VERIFIED")
