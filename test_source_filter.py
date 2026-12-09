
from main import is_academic_source

test_urls = [
    "https://arxiv.org/abs/2601.12345",
    "https://aclanthology.org/2026.acl-long.10/",
    "https://openreview.net/forum?id=example",
    "https://medium.com/some-ai-article",
    "https://thelatestinai.com/topics/multimodal-ai",
    "https://www.nature.com/articles/example",
]

print("\nSOURCE QUALITY FILTER TEST\n")

for url in test_urls:
    result = is_academic_source(url)

    if result:
        print(f"ACADEMIC: {url}")
    else:
        print(f"GENERAL:  {url}")
