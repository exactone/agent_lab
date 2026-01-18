"""Wikipedia subgraph for factual knowledge queries."""
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

from app.config import get_settings
from app.graph.state import ChatState, SubgraphState

settings = get_settings()


async def extract_topic(state: SubgraphState) -> SubgraphState:
    """Extract the main topic/entity from the query for Wikipedia search."""
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.openai_api_key,
    )

    response = await llm.ainvoke([
        {"role": "system", "content": "Extract the main topic, person, place, or concept from the user's question for a Wikipedia search. Output ONLY the topic name, nothing else. Example: 'Who was Albert Einstein?' -> 'Albert Einstein'"},
        {"role": "user", "content": state.query},
    ])

    state.rewritten_query = response.content.strip()
    return state


async def fetch_wikipedia(state: SubgraphState) -> SubgraphState:
    """Fetch Wikipedia content for the topic."""
    try:
        import wikipediaapi

        wiki = wikipediaapi.Wikipedia(
            user_agent="LangGraphChatbot/1.0",
            language="en",
        )

        page = wiki.page(state.rewritten_query)

        if page.exists():
            # Get summary (first section) and limit length
            summary = page.summary[:2000] if len(page.summary) > 2000 else page.summary
            state.raw_results = {
                "title": page.title,
                "summary": summary,
                "url": page.fullurl,
            }
            state.processed_results = summary
        else:
            # Try search
            search_results = wiki.search(state.rewritten_query, results=3)
            if search_results:
                # Try first result
                first_result = search_results[0]
                page = wiki.page(first_result)
                if page.exists():
                    summary = page.summary[:2000] if len(page.summary) > 2000 else page.summary
                    state.raw_results = {
                        "title": page.title,
                        "summary": summary,
                        "url": page.fullurl,
                    }
                    state.processed_results = summary
                else:
                    state.error = f"No Wikipedia article found for '{state.rewritten_query}'"
            else:
                state.error = f"No Wikipedia article found for '{state.rewritten_query}'"

    except Exception as e:
        state.error = f"Wikipedia fetch failed: {str(e)}"

    return state


def create_wikipedia_subgraph() -> StateGraph:
    """Create the Wikipedia subgraph."""
    graph = StateGraph(SubgraphState)

    graph.add_node("extract_topic", extract_topic)
    graph.add_node("fetch_wiki", fetch_wikipedia)

    graph.add_edge(START, "extract_topic")
    graph.add_edge("extract_topic", "fetch_wiki")
    graph.add_edge("fetch_wiki", END)

    return graph.compile()


async def wikipedia_node(state: ChatState) -> ChatState:
    """Main Wikipedia node that runs the Wikipedia subgraph."""
    state.current_node = "wikipedia"

    # Get user query
    query = ""
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage):
            query = msg.content
            break

    # Run subgraph
    subgraph = create_wikipedia_subgraph()
    subgraph_state = SubgraphState(query=query, original_message=query)

    result = await subgraph.ainvoke(subgraph_state)

    # Transfer results to main state
    state.wiki_content = result.get("processed_results", "")
    if result.get("error"):
        state.error = result["error"]

    return state
