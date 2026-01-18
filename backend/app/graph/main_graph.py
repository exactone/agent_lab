"""Main LangGraph workflow combining router and subgraphs."""
from functools import lru_cache

from langgraph.graph import StateGraph, START, END

from app.graph.state import ChatState
from app.graph.nodes.router import classify_intent, route_intent
from app.graph.nodes.chat import chat_node
from app.graph.nodes.response import response_node
from app.graph.subgraphs.search_graph import search_node
from app.graph.subgraphs.wikipedia_graph import wikipedia_node
from app.graph.subgraphs.rag_graph import rag_node
from app.graph.subgraphs.sql_graph import sql_node


def create_main_graph() -> StateGraph:
    """Create the main chatbot graph with routing and subgraphs.

    Graph Architecture:
    ```
    [START] → [Router] → ─┬─→ [Chat Node] ────────→ [END]
                          ├─→ [Search Node] ──────→ [Response] → [END]
                          ├─→ [Wikipedia Node] ───→ [Response] → [END]
                          ├─→ [RAG Node] ─────────→ [Response] → [END]
                          └─→ [SQL Node] ─────────→ [Response] → [END]
    ```
    """
    graph = StateGraph(ChatState)

    # Add nodes
    graph.add_node("router", classify_intent)
    graph.add_node("chat", chat_node)
    graph.add_node("search", search_node)
    graph.add_node("wikipedia", wikipedia_node)
    graph.add_node("rag", rag_node)
    graph.add_node("sql", sql_node)
    graph.add_node("response", response_node)

    # Start with router
    graph.add_edge(START, "router")

    # Conditional routing based on intent
    graph.add_conditional_edges(
        "router",
        route_intent,
        {
            "chat": "chat",
            "search": "search",
            "wikipedia": "wikipedia",
            "rag": "rag",
            "sql": "sql",
        },
    )

    # Chat goes directly to END (it generates its own response)
    graph.add_edge("chat", END)

    # Other nodes go through response node for answer generation
    graph.add_edge("search", "response")
    graph.add_edge("wikipedia", "response")
    graph.add_edge("rag", "response")
    graph.add_edge("sql", "response")

    # Response goes to END
    graph.add_edge("response", END)

    return graph


@lru_cache(maxsize=1)
def get_graph():
    """Get compiled graph instance (cached)."""
    graph = create_main_graph()
    return graph.compile()
