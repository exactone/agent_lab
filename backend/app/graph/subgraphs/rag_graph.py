"""RAG subgraph for vector similarity search using pgvector."""
from typing import List

from langchain_core.messages import HumanMessage
from langchain_openai import OpenAIEmbeddings
from langgraph.graph import StateGraph, START, END
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

from app.config import get_settings
from app.db.models import Document
from app.graph.state import ChatState, SubgraphState

settings = get_settings()


async def generate_embedding(state: SubgraphState) -> SubgraphState:
    """Generate embedding for the query."""
    try:
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=settings.openai_api_key,
        )

        query_embedding = await embeddings.aembed_query(state.query)
        state.raw_results = {"embedding": query_embedding}

    except Exception as e:
        state.error = f"Embedding generation failed: {str(e)}"

    return state


async def vector_search(state: SubgraphState) -> SubgraphState:
    """Perform vector similarity search in pgvector."""
    if state.error or not state.raw_results:
        return state

    try:
        engine = create_async_engine(settings.database_url)
        async with AsyncSession(engine) as session:
            embedding = state.raw_results.get("embedding", [])

            if not embedding:
                state.error = "No embedding available for search"
                return state

            # Convert embedding to string format for pgvector
            embedding_str = "[" + ",".join(map(str, embedding)) + "]"

            # Perform similarity search using pgvector
            query = text("""
                SELECT id, title, content, source,
                       1 - (embedding <=> :embedding::vector) as similarity
                FROM documents
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> :embedding::vector
                LIMIT 5
            """)

            result = await session.execute(query, {"embedding": embedding_str})
            rows = result.fetchall()

            if rows:
                state.processed_results = [
                    {
                        "id": str(row.id),
                        "title": row.title,
                        "content": row.content[:500],  # Limit content length
                        "source": row.source,
                        "similarity": float(row.similarity),
                    }
                    for row in rows
                ]
            else:
                state.processed_results = []
                state.error = "No relevant documents found in the knowledge base"

    except Exception as e:
        state.error = f"Vector search failed: {str(e)}"
        state.processed_results = []

    finally:
        await engine.dispose()

    return state


def create_rag_subgraph() -> StateGraph:
    """Create the RAG subgraph."""
    graph = StateGraph(SubgraphState)

    graph.add_node("embed", generate_embedding)
    graph.add_node("search", vector_search)

    graph.add_edge(START, "embed")
    graph.add_edge("embed", "search")
    graph.add_edge("search", END)

    return graph.compile()


async def rag_node(state: ChatState) -> ChatState:
    """Main RAG node that runs the RAG subgraph."""
    state.current_node = "rag"

    # Get user query
    query = ""
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage):
            query = msg.content
            break

    # Run subgraph
    subgraph = create_rag_subgraph()
    subgraph_state = SubgraphState(query=query, original_message=query)

    result = await subgraph.ainvoke(subgraph_state)

    # Transfer results to main state
    if result.get("processed_results"):
        state.rag_context = [
            f"[{doc['title']}] {doc['content']}"
            for doc in result["processed_results"]
        ]
    else:
        state.rag_context = []

    if result.get("error"):
        state.error = result["error"]

    return state
