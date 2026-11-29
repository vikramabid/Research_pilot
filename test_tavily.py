
import os
from dotenv import load_dotenv
from langchain_tavily import TavilySearch

load_dotenv()

search = TavilySearch(
    max_results=5,
    topic="general"
)

results = search.invoke({
    "query": "Latest research papers on multimodal AI"
})

print("\nTAVILY SEARCH RESULTS\n")
print(results)
