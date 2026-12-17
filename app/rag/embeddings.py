
from langchain_huggingface import HuggingFaceEmbeddings


def get_embeddings():
    """Initialize the embedding model."""

    embeddings = HuggingFaceEmbeddings(
        model_name="BAAI/bge-small-en-v1.5"
    )

    print("[Embeddings] Model loaded successfully.")

    return embeddings
