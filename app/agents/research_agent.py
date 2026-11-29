import os
from dotenv import load_dotenv
from typing import TypedDict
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
def get_text_from_response(response) -> str:
    """
    Convert Gemini/LangChain response content
    into a plain text string.
    """

    # If already a string
    if isinstance(response, str):
        return response

    # Get content from LangChain response
    if hasattr(response, "content"):
        content = response.content
    else:
        content = response

    # If content is already a string
    if isinstance(content, str):
        return content

    # If Gemini returns structured content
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
# 3. GEMINI MODEL
# ============================================================

llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    temperature=0,
    max_retries=5
)


# ============================================================
# 4. SUPERVISOR AGENT
# ============================================================

def supervisor_agent(state: ResearchState):

    question = state["question"].lower()

    print("\n[Supervisor] Deciding what to do...")

    # Temporary rule-based routing.
    # This avoids Gemini API calls during development.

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

    return {
        "next_action": decision
    }
# ============================================================
# 5. PLANNER AGENT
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

    content = response.content

    # Gemini/LangChain may return structured content
    # instead of a plain string.
    if isinstance(content, list):

        plan_text = " ".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    else:

        plan_text = content

    plan = [
        line.strip()
        for line in plan_text.split("\n")
        if line.strip()
    ]

    print("[Planner] Research plan created.")

    for task in plan:
        print(f"  {task}")

    return {
        "plan": plan
    }


# ============================================================
# 6. RESEARCH AGENT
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


def web_search_agent(state: ResearchState):
    question = state["question"]

    print("\n[Web Search Agent] Searching the web...")
    print(f"[Web Search Agent] Query: {question}")

    # Initialize Tavily search
    search = TavilySearch(
        max_results=5,
        topic="general"
    )

    # Execute real web search
    results = search.invoke({
        "query": question
    })

    # Extract search results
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
        content = item.get("content", "No description available.")
        score = item.get("score", 0)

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

    # Build final search response
    answer = (
        f"# Web Research Results\n\n"
        f"**Research Question:** {question}\n\n"
        f"**Sources Found:** {len(search_results)}\n\n"
        + "\n".join(formatted_results)
    )

    print(
        f"[Web Search Agent] "
        f"Successfully retrieved {len(search_results)} results."
    )

    return {
        "answer": answer,
        "research_sources": research_sources
    }


def analysis_agent(state: ResearchState):

    question = state["question"]

    print("\n[Analysis Agent] Analysis path selected.")

    return {
        "answer": (
            "Analysis Agent selected.\n"
            f"Research question: {question}\n"
            "Dedicated analysis capabilities will be developed next."
        )
    }
# ============================================================
# 7. ROUTING FUNCTION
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
# 8. BUILD LANGGRAPH
# ============================================================

graph = StateGraph(ResearchState)

# Register nodes
graph.add_node("supervisor", supervisor_agent)
graph.add_node("planner", planner_agent)
graph.add_node("research_agent", research_agent)
graph.add_node("web_search", web_search_agent)
graph.add_node("analysis", analysis_agent)

# Starting point
graph.add_edge(START, "supervisor")

# Conditional routing
graph.add_conditional_edges(
    "supervisor",
    route_from_supervisor,
    {
        "planner": "planner",
        "web_search": "web_search",
        "analysis": "analysis"
    }
)

# PLAN path
graph.add_edge("planner", "research_agent")
graph.add_edge("research_agent", END)

# Other paths
graph.add_edge("web_search", END)
graph.add_edge("analysis", END)

# Compile
research_graph = graph.compile()





# ============================================================
# 11. RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    question = input(
        "\nEnter your research question: "
    )

    result = research_graph.invoke({

        "question": question,

        "plan": [],

        "research_sources": [],

        "answer": "",

        "next_action": ""
    })

    print("\n")
    print("==============================")
    print("ResearchPilot")
    print("==============================")

    print("\nFinal Answer:\n")
    print(get_text_from_response(result["answer"]))