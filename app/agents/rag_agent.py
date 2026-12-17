
from app.rag.embeddings import get_embeddings
from app.rag.vector_store import load_vector_store
from app.rag.retriever import get_retriever
from langchain_google_genai import ChatGoogleGenerativeAI


# Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    temperature=0,
    max_retries=3
)


def rag_agent(state):
    """Answer research questions using uploaded PDF documents."""

    question = state["question"]

    print("\n[RAG Agent] Retrieving relevant PDF information...")

    try:
        # Load embedding model
        embeddings = get_embeddings()

        # Load existing FAISS index
        vector_store = load_vector_store(embeddings)

        if vector_store is None:
            return {
                "answer": "No PDF documents have been indexed yet. Please upload and ingest a PDF first."
            }

        # Retrieve relevant chunks
        retriever = get_retriever(vector_store, k=5)
        documents = retriever.invoke(question)

        if not documents:
            return {
                "answer": "No relevant information was found in the uploaded PDFs."
            }

        # Prepare context with page references
        context = "\n\n".join(
            f"Source: {doc.metadata.get('source', 'Unknown')}\n"
            f"Page: {doc.metadata.get('page', 'Unknown')}\n"
            f"Content: {doc.page_content}"
            for doc in documents
        )

        prompt = f"""
You are ResearchPilot, an academic research assistant.

Answer the user's question using ONLY the provided PDF context.

Question:
{question}

PDF Context:
{context}

Instructions:
- Give a clear and accurate answer.
- Do not invent information.
- If the answer is not available in the context, say so.
- Include source filenames and page numbers for supporting information.
"""

        response = llm.invoke(prompt)

        answer = response.text

        print("[RAG Agent] Answer generated successfully.")

        return {
            "answer": answer,
            "research_sources": list(dict.fromkeys(
    doc.metadata.get("source", "Unknown")
    for doc in documents
))
        }

    except Exception as error:
        print(f"[RAG Agent] Error: {error}")

        return {
            "answer": f"PDF research failed: {error}"
        }
