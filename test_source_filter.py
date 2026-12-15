

from main import is_research_paper_url

test_urls = [
    "https://arxiv.org/abs/2601.12345",
    "https://aclanthology.org/2026.acl-long.10/",
    "https://openreview.net/forum?id=example",
    "https://www.nature.com/articles/example",
    "https://www.nature.com/search?q=Multimodal+AI",
    "https://thelatestinai.com/topics/multimodal-understanding?page=11",
    "https://medium.com/some-ai-article",
]

print("\nRESEARCH PAPER URL VALIDATION\n")

for url in test_urls:
    result = is_research_paper_url(url)

    print(
        f"{'PAPER URL' if result else 'NOT VERIFIED'}: {url}"
    )
