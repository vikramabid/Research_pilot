
def get_retriever(vector_store, k: int = 5):
    """Create a similarity-based document retriever."""

    retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k}
    )

    print(f"[Retriever] Initialized with top_k={k}.")

    return retriever
