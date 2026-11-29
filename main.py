
import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_tavily import TavilySearch
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END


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
    answer: str
    next_action: str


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

    if any(keyword in question for keyword in web_keywords):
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
            max_results=5,
            topic="general"
        )

        results = search.invoke({"query": question})

        search_results = results.get("results", [])

        if not search_results:
            return {
                "answer": "No relevant web search results found.",
                "research_sources": []
            }

        formatted_results = []
        research_sources = []

        for index, item in enumerate(search_results, start=1):

            title = item.get("title", "Untitled")
            url = item.get("url", "")
            content = item.get(
                "content",
                "No description available."
            )
            score = item.get("score", 0)

            if url:
                research_sources.append(url)

            formatted_results.append(
                f"""
### {index}. {title}

**URL:** {url}

**Relevance Score:** {score:.3f}

**Content:**
{content}
"""
            )

        answer = (
            f"# Web Research Results\n\n"
            f"**Research Question:** {question}\n\n"
            f"**Sources Found:** {len(search_results)}\n\n"
            + "\n".join(formatted_results)
        )

        print(
            f"[Web Search Agent] Successfully retrieved "
            f"{len(search_results)} results."
        )

        return {
            "answer": answer,
            "research_sources": research_sources
        }

    except Exception as error:

        print(f"[Web Search Agent] Error: {error}")

        return {
            "answer": f"Web search failed: {error}",
            "research_sources": []
        }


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

    return "planner"


# ============================================================
# 11. BUILD LANGGRAPH
# ============================================================

graph = StateGraph(ResearchState)

graph.add_node("supervisor", supervisor_agent)
graph.add_node("planner", planner_agent)
graph.add_node("research_agent", research_agent)
graph.add_node("web_search", web_search_agent)
graph.add_node("analysis", analysis_agent)

graph.add_edge(START, "supervisor")

graph.add_conditional_edges(
    "supervisor",
    route_from_supervisor,
    {
        "planner": "planner",
        "web_search": "web_search",
        "analysis": "analysis"
    }
)

graph.add_edge("planner", "research_agent")
graph.add_edge("research_agent", END)

graph.add_edge("web_search", END)
graph.add_edge("analysis", END)

research_graph = graph.compile()


# ============================================================
# 12. RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    print("\n================================")
    print("       RESEARCHPILOT")
    print("   Autonomous Research Agent")
    print("================================")

    question = input("\nEnter your research question: ").strip()

    if not question:
        print("Please enter a valid research question.")
        raise SystemExit(1)

    initial_state = {
        "question": question,
        "plan": [],
        "research_sources": [],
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
