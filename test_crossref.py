
from crossref_verifier import get_crossref_metadata


test_urls = [
    "https://doi.org/10.1038/s41586-020-2649-2",
    "https://www.nature.com/articles/s41586-020-2649-2",
    "https://doi.org/10.9999/invalid-doi-12345"
]

for url in test_urls:
    print("\nTesting:", url)

    metadata = get_crossref_metadata(url)

    if metadata:
        print("VERIFIED")
        print("Title:", metadata["title"])
        print("DOI:", metadata["doi"])
        print("Publisher:", metadata["publisher"])
    else:
        print("NOT VERIFIED")
