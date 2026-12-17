
import os
from langchain_community.vectorstores import FAISS


INDEX_PATH = "data/faiss_index"


def create_vector_store(chunks, embeddings):
    """Create or update the FAISS vector store."""

    os.makedirs(INDEX_PATH, exist_ok=True)

    existing_store = load_vector_store(embeddings)

    if existing_store is not None:
        existing_store.add_documents(chunks)
        vector_store = existing_store
        print("[Vector Store] Existing FAISS index updated.")

    else:
        vector_store = FAISS.from_documents(
            chunks,
            embeddings
        )
        print("[Vector Store] New FAISS index created.")

    vector_store.save_local(INDEX_PATH)

    print("[Vector Store] FAISS index saved.")

    return vector_store


def load_vector_store(embeddings):
    """Load an existing FAISS vector store."""

    if not os.path.exists(INDEX_PATH):
        return None

    if not os.path.exists(os.path.join(INDEX_PATH, "index.faiss")):
        return None

    vector_store = FAISS.load_local(
        INDEX_PATH,
        embeddings,
        allow_dangerous_deserialization=True
    )

    print("[Vector Store] Existing FAISS index loaded.")

    return vector_store
