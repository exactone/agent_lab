"""Google Search subgraph using SerpAPI."""
from typing import Any

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

from app.config import get_settings
from app.graph.state import ChatState, SubgraphState

settings = get_settings()


async def rewrite_search_query(state: SubgraphState) -> SubgraphState:
    """Rewrite the query for better search results."""
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.openai_api_key,
    )

    response = await llm.ainvoke([
        {"role": "system", "content": "Rewrite the user's question as a concise, effective web search query. Output ONLY the search query, nothing else."},
        {"role": "user", "content": state.query},
    ])

    state.rewritten_query = response.content.strip()
    return state


async def execute_search(state: SubgraphState) -> SubgraphState:
    """Execute Google search using SerpAPI."""
    try:
        from serpapi import GoogleSearch

        params = {
            "q": state.rewritten_query or state.query,
            "api_key": settings.serpapi_key,
            "num": 5,
        }

        search = GoogleSearch(params)
        results = search.get_dict()

        # Extract organic results
        organic_results = results.get("organic_results", [])
        state.raw_results = [
            {
                "title": r.get("title", ""),
                "snippet": r.get("snippet", ""),
                "link": r.get("link", ""),
            }
            for r in organic_results[:5]
        ]

    except Exception as e:
        state.error = f"Search failed: {str(e)}"
        state.raw_results = []

    return state


def create_search_subgraph() -> StateGraph:
    """Create the search subgraph."""
    graph = StateGraph(SubgraphState)

    graph.add_node("rewrite", rewrite_search_query)
    graph.add_node("search", execute_search)

    graph.add_edge(START, "rewrite")
    graph.add_edge("rewrite", "search")
    graph.add_edge("search", END)

    return graph.compile()


async def search_node(state: ChatState) -> ChatState:
    """Main search node that runs the search subgraph."""
    state.current_node = "search"

    # Get user query
    query = ""
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage):
            query = msg.content
            break

    # Run subgraph
    subgraph = create_search_subgraph()
    subgraph_state = SubgraphState(query=query, original_message=query)

    result = await subgraph.ainvoke(subgraph_state)

    # Transfer results to main state
    state.search_results = result.get("raw_results", [])
    if result.get("error"):
        state.error = result["error"]

    return state
