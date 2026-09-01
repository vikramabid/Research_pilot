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
    answer: str


# -----------------------------
# 2. Create Gemini LLM
# -----------------------------

llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    temperature=0
)


# -----------------------------
# 3. Define Agent Node
# -----------------------------

def research_agent(state: ResearchState):

    question = state["question"]

    prompt = f"""
You are ResearchPilot, an AI research assistant.

Answer the following research question clearly and accurately.

Question:
{question}

Provide:
1. A short explanation
2. Important points
3. Key challenges
4. Possible future directions
"""

    response = llm.invoke(prompt)

    return {
        "answer": response.content
    }


# -----------------------------
# 4. Build LangGraph
# -----------------------------

graph = StateGraph(ResearchState)

graph.add_node("research_agent", research_agent)

graph.add_edge(START, "research_agent")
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