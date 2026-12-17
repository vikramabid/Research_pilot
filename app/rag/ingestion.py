
from app.rag.pdf_loader import load_pdf
from app.rag.chunker import chunk_documents
from app.rag.embeddings import get_embeddings
from app.rag.vector_store import create_vector_store


def ingest_pdf(pdf_path: str):
    """Complete PDF ingestion pipeline."""

    print("\n[PDF Ingestion] Starting...")

    # Step 1: Load PDF
    documents = load_pdf(pdf_path)

    if not documents:
        print("[PDF Ingestion] No text extracted from PDF.")
        return None

    # Step 2: Split into chunks
    chunks = chunk_documents(documents)

    if not chunks:
        print("[PDF Ingestion] No chunks generated.")
        return None

    # Step 3: Generate embeddings
    embeddings = get_embeddings()

    # Step 4: Store vectors in FAISS
    vector_store = create_vector_store(chunks, embeddings)

    print("[PDF Ingestion] Completed successfully.")

    return vector_store
