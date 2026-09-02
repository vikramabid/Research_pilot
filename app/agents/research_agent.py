import os

from dotenv import load_dotenv
from typing import TypedDict

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END


# Load environment variables
load_dotenv()


# -----------------------------
# 1. Define Agent State
# -----------------------------

class ResearchState(TypedDict):
    question: str
    plan: list[str]
    answer: str


# -----------------------------
# 2. Create Gemini LLM
# -----------------------------

llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    max_retries=5
)

def planner_agent(state: ResearchState):
    question = state["question"]

    prompt = f"""
You are a research planning agent.

Break the following research question into
3 to 5 concrete research tasks.

Research question:
{question}

Return only the tasks as a numbered list.
"""

    try:
        response = llm.invoke(prompt)

        plan_text = response.content

        plan = [
            line.strip()
            for line in plan_text.split("\n")
            if line.strip()
        ]

        return {"plan": plan}

    except Exception as e:
        print(f"Planner error: {e}")
        return {
            "plan": [
                "Identify the key concepts related to the research question",
                "Review existing research and approaches",
                "Analyze important challenges and limitations",
                "Identify research gaps",
                "Suggest future research directions"
            ]
        }
# -----------------------------
# 3. Define Agent Node
# -----------------------------

def research_agent(state: ResearchState):

    question = state["question"]
    plan = state["plan"]

    prompt = f"""
    You are ResearchPilot, an AI research assistant.

    Research question:
    {question}

    Research plan:
    {plan}

    Follow the research plan and provide a structured answer.

    Include:
    1. Explanation
    2. Important findings
    3. Challenges
    4. Limitations
    5. Future research directions
    """

    response = llm.invoke(prompt)

    return {
        "answer": response.content
    }


# -----------------------------
# 4. Build LangGraph
# -----------------------------

graph = StateGraph(ResearchState)

graph.add_node("planner", planner_agent)
graph.add_node("research_agent", research_agent)

graph.add_edge(START, "planner")
graph.add_edge("planner", "research_agent")
graph.add_edge("research_agent", END)

research_graph = graph.compile()


# -----------------------------
# 5. Run Agent
# -----------------------------

if __name__ == "__main__":

    question = input("\nEnter your research question: ")

    result = research_graph.invoke({
    "question": question,
    "answer": ""
})

    print("\n==============================")
    print("ResearchPilot")
    print("==============================\n")

    print(result["answer"])