
import os
from typing import TypedDict
from citation_verifier import verify_citations
from dotenv import load_dotenv
from langchain_tavily import TavilySearch
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from urllib.parse import urlparse
from arxiv_verifier import get_arxiv_metadata
from app.rag.ingestion import ingest_pdf
# ============================================================
# 1. LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()


# ============================================================
# 2. RESEARCH STATE
# ============================================================

class ResearchState(TypedDict):
    question: str
    plan: list[str]
    research_sources: list[str]
    search_results: list[str]
    answer: str
    next_action: str
    verified_sources: list[dict]


ACADEMIC_DOMAINS = [
    "arxiv.org",
    "aclweb.org",
    "aclanthology.org",
    "openreview.net",
    "proceedings.neurips.cc",
    "papers.nips.cc",
    "ieeexplore.ieee.org",
    "dl.acm.org",
    "link.springer.com",
    "sciencedirect.com",
    "nature.com",
    "science.org",
    "pubmed.ncbi.nlm.nih.gov",
    "jmlr.org",
    "aaai.org",
    "ijcai.org",
    "cvf.org",
    "proceedings.mlr.press"
]

def is_academic_source(url: str) -> bool:
    """
    Check whether a URL belongs to a recognized
    academic research platform or publisher.
    """

    if not url:
        return False

    try:
        domain = urlparse(url).hostname

        if not domain:
            return False

        domain = domain.lower()

        for academic_domain in ACADEMIC_DOMAINS:
            if (
                domain == academic_domain
                or domain.endswith("." + academic_domain)
            ):
                return True

        return False

    except Exception:
        return False

# ============================================================
# 3. RESPONSE HELPER
# ============================================================

def get_text_from_response(response) -> str:

    if isinstance(response, str):
        return response

    content = response.content if hasattr(response, "content") else response

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        texts = []

        for item in content:
            if isinstance(item, dict):
                text = item.get("text")
                if text:
                    texts.append(text)

            elif isinstance(item, str):
                texts.append(item)

        return " ".join(texts)

    return str(content)


# ============================================================
# 4. GEMINI MODEL
# ============================================================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    temperature=0,
    max_retries=3
)



# ============================================================
# 5. SUPERVISOR AGENT
# ============================================================

def supervisor_agent(state: ResearchState):

    question = state["question"].lower()

    print("\n[Supervisor] Deciding what to do...")

    pdf_keywords = [
        "uploaded pdf",
        "uploaded document",
        "uploaded paper",
        "this pdf",
        "this document",
        "from the pdf",
        "from the document",
        "in the pdf",
        "in the document",
        "pdf file",
        "local pdf"
    ]

    web_keywords = [
        "latest",
        "recent",
        "current",
        "news",
        "2026",
        "search the web",
        "latest research"
    ]

    analysis_keywords = [
        "analyze",
        "analyse",
        "compare",
        "comparison",
        "evaluate",
        "advantages",
        "disadvantages"
    ]

    if any(keyword in question for keyword in pdf_keywords):
        decision = "PDF_SEARCH"

    elif any(keyword in question for keyword in web_keywords):
        decision = "WEB_SEARCH"

    elif any(keyword in question for keyword in analysis_keywords):
        decision = "ANALYZE"

    else:
        decision = "PLAN"

    print(f"[Supervisor] Decision: {decision}")

    return {"next_action": decision}



# ============================================================
# 6. PLANNER AGENT
# ============================================================

def planner_agent(state: ResearchState):

    question = state["question"]

    print("\n[Planner] Creating research plan...")

    prompt = f"""
You are a research planning agent.

Break the following research question into
3 to 5 concrete research tasks.

Research question:
{question}

Return only the tasks as a numbered list.
"""

    response = llm.invoke(prompt)
    plan_text = get_text_from_response(response)

    plan = [
        line.strip()
        for line in plan_text.split("\n")
        if line.strip()
    ]

    print("[Planner] Research plan created.")

    for task in plan:
        print(f"  {task}")

    return {"plan": plan}


# ============================================================
# 7. RESEARCH AGENT
# ============================================================

def research_agent(state: ResearchState):

    question = state["question"]
    plan = state["plan"]

    print("\n[Research Agent] Analyzing research question...")

    prompt = f"""
You are ResearchPilot, an AI research assistant.

Research question:
{question}

Research plan:
{plan}

Follow the research plan and provide a structured
research analysis.

Include:

1. Explanation
2. Important findings
3. Challenges
4. Limitations
5. Future research directions

Clearly organize the response.
"""

    response = llm.invoke(prompt)

    print("[Research Agent] Analysis completed.")

    return {
        "answer": get_text_from_response(response)
    }


# ============================================================
# 8. WEB SEARCH AGENT
# ============================================================



def web_search_agent(state: ResearchState):
    question = state["question"]

    print("\n[Web Search Agent] Searching the web...")
    print(f"[Web Search Agent] Query: {question}")

    try:
        search = TavilySearch(
            max_results=10,
            topic="general"
        )

        results = search.invoke({"query": question})
        print("\n[DEBUG] Raw Tavily response:")
        print(results)
        search_results = results.get("results", [])

        if not search_results:
            print("[Web Search Agent] No results found.")

            return {
                "answer": "No relevant web search results found.",
                "research_sources": [],
                "search_results": []
            }

        
        academic_results = []

        # Verify research papers using arXiv and Crossref
        for item in search_results:
            url = item.get("url", "")
            hostname = (urlparse(url).hostname or "").lower()

            # Accept only recognized academic paper URLs
            if not is_research_paper_url(url):
                continue

            metadata = None

            # Verification using arXiv API
            if hostname in ["arxiv.org", "www.arxiv.org"]:
                metadata = get_arxiv_metadata(url)

                if metadata:
                    item["verification_method"] = "arXiv API"

            # Verification using Crossref API
            else:
                metadata = get_crossref_metadata(url)

                if metadata:
                    item["verification_method"] = "Crossref API"

            # Accept only successfully verified publications
            if metadata:
                item["verified_metadata"] = metadata
                item["verification_status"] = "VERIFIED"

                academic_results.append(item)

                print(
                    f"[Web Search Agent] Verified paper: "
                    f"{metadata['title']} "
                    f"({item['verification_method']})"
                )
            else:
                print(
                    f"[Web Search Agent] Rejected unverified paper: {url}"
                )

        selected_results = academic_results

        print(
            f"[Web Search Agent] Verified research papers: "
            f"{len(selected_results)}"
        )


        if not selected_results:
            return {
                "answer": (
                    "No verified arXiv research papers were found. "
                    "Please try another research query."
                ),
                "research_sources": [],
                "search_results": []
            }


        formatted_results = []
        research_sources = []
        verified_sources = []

        
        for index, item in enumerate(selected_results, start=1):
            metadata = item.get("verified_metadata")

            title = (
                metadata["title"]
                if metadata
                else item.get("title", "Untitled")
            )

            url = item.get("url", "")
            content = item.get(
                "content",
                "No description available."
            )
            score = item.get("score", 0)

            if metadata:
                source_type = "Verified arXiv Record"

                metadata_text = f"""
        Verified Metadata:
        Paper ID: {metadata["paper_id"]}
        Authors: {", ".join(metadata["authors"])}
        Published: {metadata["published"]}
        Updated: {metadata["updated"]}
        Abstract: {metadata["abstract"][:1200]}
        PDF URL: {metadata["pdf_url"]}
        """
            elif item.get("verification_status") == "URL_PATTERN_ONLY":
                source_type = "Academic URL Pattern (Not API Verified)"
                metadata_text = "Metadata verification not performed."
            else:
                source_type = "General or Unverified Source"
                metadata_text = ""

            if url:
                research_sources.append(url)

                verified_sources.append({
                    "index": index,
                    "title": title,
                    "url": url,
                    "verification_method": item.get("verification_method"),
                    "metadata": metadata
                })

            formatted_results.append(
                f"""
        Source [{index}]
        Title: {title}
        URL: {url}
        Source Type: {source_type}
        Relevance Score: {score}

        {metadata_text}

        Tavily Content:
        {content}
        """
            )


        print(
            f"[Web Search Agent] Selected "
            f"{len(selected_results)} sources for synthesis."
        )

        return {
    "answer": "Web search and source filtering completed.",
    "research_sources": research_sources,
    "search_results": formatted_results,
    "verified_sources": verified_sources
}

    except Exception as error:
        print(f"[Web Search Agent] Error: {error}")

        return {
    "answer": "Web search and source filtering completed.",
    "research_sources": research_sources,
    "search_results": formatted_results,
    "verified_sources": verified_sources
}


import re

def is_research_paper_url(url: str) -> bool:
    """
    Check whether a URL looks like an individual
    research paper rather than a search or topic page.
    """

    if not is_academic_source(url):
        return False

    try:
        parsed = urlparse(url)
        domain = parsed.hostname.lower().removeprefix("www.")
        path = parsed.path.lower()
        query = parsed.query.lower()

        # arXiv individual papers
        if domain == "arxiv.org":
            return path.startswith(("/abs/", "/pdf/", "/html/"))

        # ACL Anthology paper identifiers
        if domain == "aclanthology.org":
            return bool(
                re.search(r"/\d{4}\.[a-z0-9-]+\.\d+", path)
            )

        # OpenReview individual submissions
        if domain == "openreview.net":
            return (
                path in ["/forum", "/pdf"]
                and "id=" in query
            )

        if domain == "nature.com":
            return bool(
                re.search(
                    r"/articles/[a-z0-9-]+$",
                    path
                )
            )

        # Science individual articles
        if domain == "science.org":
            return "/doi/" in path

        # IEEE individual documents
        if domain == "ieeexplore.ieee.org":
            return "/document/" in path

        # ACM individual publications
        if domain == "dl.acm.org":
            return "/doi/" in path

        # Springer individual articles or chapters
        if domain == "link.springer.com":
            return (
                "/article/" in path
                or "/chapter/" in path
            )

        # ScienceDirect individual articles
        if domain == "sciencedirect.com":
            return "/science/article/" in path

        # PubMed individual records
        if domain == "pubmed.ncbi.nlm.nih.gov":
            return bool(re.fullmatch(r"/\d+/?", path))

        # JMLR individual papers
        if domain == "jmlr.org":
            return "/papers/" in path

        # PMLR individual papers
        if domain == "proceedings.mlr.press":
            return path.endswith((".html", ".pdf"))

        # CVF conference papers
        if domain == "cvf.org":
            return "/content/" in path

        # Other recognized academic domains:
        # keep their domain classification for now.
        return True

    except Exception:
        return False

def research_synthesis_agent(state: ResearchState):
    question = state["question"]
    search_results = state["search_results"]

    print("\n[Research Synthesis Agent] Analyzing web sources...")

    if not search_results:
        return {
            "answer": "Synthesis could not be performed because no web sources were retrieved."
        }

    sources_text = "\n\n".join(search_results)

    prompt = f"""
You are ResearchPilot, an expert research synthesis agent.

Research Question:
{question}

Retrieved Web Sources:
{sources_text}

Your task is to synthesize the retrieved information into
a comprehensive research report.

Use the following structure:

1. Introduction
   Introduce the research topic.

2. Key Findings
   Explain the most important findings from the sources.

3. Comparative Analysis
   Compare different perspectives or approaches where relevant.

4. Challenges and Limitations
   Identify important challenges and limitations supported
   by the retrieved sources.

5. Research Gaps
   Identify areas that need further investigation.
   Clearly distinguish evidence from your own inference.

6. Conclusion
   Summarize the major findings.

7. References
   List the sources using their original source numbers,
   titles, and URLs.

Important Instructions:
- Use only the retrieved sources for factual claims.
- Add inline references such as [1], [2], and [3].
- Do not invent research papers, authors, statistics, or URLs.
- Do not claim that a source supports something it does not.
- If the sources do not provide enough evidence, say so.
- Clearly identify any inference or uncertainty.
- Write in clear, professional research language.
"""

    try:
        response = llm.invoke(prompt)
        answer = get_text_from_response(response)

        print("[Research Synthesis Agent] Report generated.")

        return {
            "answer": answer
        }

    except Exception as error:
        error_message = str(error)

        print(
            f"[Research Synthesis Agent] Error: {error_message}"
        )

        if "503" in error_message or "UNAVAILABLE" in error_message:
            answer = (
                "Gemini is temporarily unavailable due to high demand. "
                "Your verified research sources were retrieved successfully. "
                "Please try generating the report again later."
            )

        elif "429" in error_message or "RESOURCE_EXHAUSTED" in error_message:
            answer = (
                "Gemini API quota or rate limit has been reached. "
                "Please check your API quota or wait for it to reset."
            )

        else:
            answer = (
                f"Research synthesis failed: {error_message}"
            )

        return {"answer": answer}

# ============================================================
# 9. ANALYSIS AGENT
# ============================================================


# ============================================================
# 9. ANALYSIS AGENT
# ============================================================

def analysis_agent(state: ResearchState):

    question = state["question"]

    print("\n[Analysis Agent] Analyzing the topic...")

    prompt = f"""
You are ResearchPilot, an expert AI analysis agent.

Analyze the following question carefully:

{question}

Your task is to provide a detailed and balanced analysis.

Structure your response using these sections:

1. Introduction
   Briefly explain the concepts being analyzed.

2. Advantages
   Explain the major advantages of each concept.

3. Disadvantages
   Explain the limitations and disadvantages.

4. Comparison
   Compare the concepts using relevant technical criteria.
   Use a Markdown table where appropriate.

5. Practical Applications
   Explain when each approach should be used.

6. Conclusion
   Provide a balanced conclusion based on the comparison.

Important instructions:
- Use technically accurate explanations.
- Avoid unsupported claims and fabricated statistics.
- Explain technical terms clearly.
- Highlight important trade-offs.
- Do not invent research citations.
"""

    try:
        response = llm.invoke(prompt)

        answer = get_text_from_response(response)

        print("[Analysis Agent] Analysis completed.")

        return {
            "answer": answer
        }

    except Exception as error:

        print(f"[Analysis Agent] Error: {error}")

        return {
            "answer": f"Analysis failed: {error}"
        }


# ============================================================
# 10. ROUTING FUNCTION
# ============================================================

def route_from_supervisor(state: ResearchState):

    action = state["next_action"]

    if action == "PLAN":
        return "planner"

    elif action == "WEB_SEARCH":
        return "web_search"

    elif action == "ANALYZE":
        return "analysis"

    elif action == "PDF_SEARCH":
        return "pdf_search"

    return "planner"


# ============================================================
# CITATION VERIFICATION AGENT
# ============================================================

def citation_verification_agent(state: ResearchState):

    print("\n[Citation Verification Agent] Verifying citations...")

    answer = state.get("answer", "")
    verified_sources = state.get("verified_sources", [])

    result = verify_citations(answer, verified_sources)

    print(f"[Citation Verification Agent] Status: {result['message']}")
    print(f"[Citation Verification Agent] Verified: {result['verified_citations']}")
    print(f"[Citation Verification Agent] Missing: {result['missing_citations']}")
    print(f"[Citation Verification Agent] Invalid URLs: {result['invalid_urls']}")

    if not result["valid"]:
        answer += (
            "\n\n## Citation Verification Warning\n"
            "Some citations or reference URLs could not be verified. "
            f"Missing citations: {result['missing_citations']}. "
            f"Invalid URLs: {result['invalid_urls']}."
        )

    return {
        "answer": answer
    }


# ============================================================
# 11. BUILD LANGGRAPH
# ============================================================

from app.agents.rag_agent import rag_agent

graph = StateGraph(ResearchState)

graph.add_node("supervisor", supervisor_agent)
graph.add_node("planner", planner_agent)
graph.add_node("research_agent", research_agent)
graph.add_node("research_synthesis", research_synthesis_agent)
graph.add_node("citation_verification", citation_verification_agent)
graph.add_node("web_search", web_search_agent)
graph.add_node("analysis", analysis_agent)
graph.add_node("rag_agent", rag_agent)

graph.add_edge(START, "supervisor")

graph.add_conditional_edges(
    "supervisor",
    route_from_supervisor,
    {
        "planner": "planner",
        "web_search": "web_search",
        "analysis": "analysis",
        "pdf_search": "rag_agent"
    }
)

graph.add_edge("planner", "research_agent")
graph.add_edge("research_agent", END)

graph.add_edge("web_search", "research_synthesis")
graph.add_edge("research_synthesis", "citation_verification")
graph.add_edge("citation_verification", END)

graph.add_edge("analysis", END)
graph.add_edge("rag_agent", END)

research_graph = graph.compile()



# ============================================================
# 12. RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    print("\n================================")
    print("       RESEARCHPILOT")
    print("   Autonomous Research Agent")
    print("================================")
    pdf_path = input(
        "\nEnter PDF path (or press Enter to skip): "
    ).strip()

    if pdf_path:
        print("\n[ResearchPilot] Ingesting PDF...")
        ingest_pdf(pdf_path)

    question = input("\nEnter your research question: ").strip()

    if not question:
        print("Please enter a valid research question.")
        raise SystemExit(1)

    initial_state = {
        
        "question": question,
        "plan": [],
        "research_sources": [],
        "search_results": [],
        "verified_sources": [],
        "answer": "",
        "next_action": ""
    }

    result = research_graph.invoke(initial_state)

    print("\n================================")
    print("          FINAL ANSWER")
    print("================================\n")

    print(result["answer"])

    if result["research_sources"]:
        print("\nResearch Sources:")

        for source in result["research_sources"]:
            print(f"- {source}")
