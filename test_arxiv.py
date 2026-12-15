
import arxiv

# Create arXiv search client
client = arxiv.Client()

# Search for research papers
search = arxiv.Search(
    query="multimodal artificial intelligence",
    max_results=3,
    sort_by=arxiv.SortCriterion.Relevance
)

print("\nARXIV RESEARCH PAPER METADATA\n")

for paper in client.results(search):
    print("=" * 60)
    print("TITLE:", paper.title)
    print("AUTHORS:", ", ".join(author.name for author in paper.authors))
    print("PUBLISHED:", paper.published.date())
    print("UPDATED:", paper.updated.date())
    print("ABSTRACT:", paper.summary[:500], "...")
    print("URL:", paper.entry_id)
    print("PDF:", paper.pdf_url)
    print("=" * 60)
