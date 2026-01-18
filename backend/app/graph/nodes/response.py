"""Response node for generating final answers with context."""
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from app.config import get_settings
from app.graph.state import ChatState

settings = get_settings()


RESPONSE_SYSTEM_PROMPT = """You are a helpful AI assistant. Generate a comprehensive response based on the provided context.
Be accurate, cite sources when available, and be clear about what you know vs. what you found from tools.

If there's an error or no results, explain this politely and suggest alternatives."""


async def response_node(state: ChatState) -> ChatState:
    """Generate final response incorporating tool/subgraph results."""
    state.current_node = "response"

    # Build context from tool results
    context_parts = []

    if state.search_results:
        context_parts.append("Web Search Results:")
        for i, result in enumerate(state.search_results[:5], 1):
            context_parts.append(f"{i}. {result.get('title', 'N/A')}: {result.get('snippet', 'N/A')}")
            if result.get('link'):
                context_parts.append(f"   Source: {result['link']}")

    if state.wiki_content:
        context_parts.append(f"\nWikipedia Content:\n{state.wiki_content}")

    if state.rag_context:
        context_parts.append("\nRelevant Documents:")
        for i, doc in enumerate(state.rag_context[:3], 1):
            context_parts.append(f"{i}. {doc}")

    if state.sql_results:
        context_parts.append("\nDatabase Query Results:")
        for row in state.sql_results[:10]:
            context_parts.append(f"  {row}")

    if state.error:
        context_parts.append(f"\nNote: An error occurred: {state.error}")

    context = "\n".join(context_parts) if context_parts else "No additional context available."

    # Get the original user query
    user_query = ""
    for msg in reversed(state.messages):
        if hasattr(msg, "type") and msg.type == "human":
            user_query = msg.content
            break

    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0.7,
        api_key=settings.openai_api_key,
        streaming=True,
    )

    messages = [
        {"role": "system", "content": RESPONSE_SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context}\n\nUser Question: {user_query}\n\nPlease provide a helpful response based on the above context."},
    ]

    response = await llm.ainvoke(messages)

    # Add response to messages
    state.messages = list(state.messages) + [AIMessage(content=response.content)]

    return state
