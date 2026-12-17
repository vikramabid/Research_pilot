
import pymupdf
from langchain_core.documents import Document


def load_pdf(pdf_path: str) -> list[Document]:
    """Load a PDF and extract text page by page."""

    documents = []

    try:
        pdf = pymupdf.open(pdf_path)

        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text().strip()

            if text:
                documents.append(
                    Document(
                        page_content=text,
                        metadata={
                            "source": pdf_path,
                            "page": page_number
                        }
                    )
                )

        pdf.close()

        print(
            f"[PDF Loader] Extracted {len(documents)} pages "
            f"from {pdf_path}"
        )

        return documents

    except Exception as error:
        print(f"[PDF Loader] Error loading PDF: {error}")
        return []
