from collections import Counter

from app.rag.embeddings import get_embeddings
from app.rag.vector_store import load_vector_store

embeddings = get_embeddings()
store = load_vector_store(embeddings)

print("\nTotal indexed chunks:", store.index.ntotal)

print("\nChunks grouped by PDF:")

sources = Counter(
    doc.metadata.get("source")
    for doc in store.docstore._dict.values()
)

for source, count in sources.items():
    print(source, ":", count)