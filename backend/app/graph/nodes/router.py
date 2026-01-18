"""Router node for intent classification and routing."""
from typing import Literal

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from app.config import get_settings
from app.graph.state import ChatState

settings = get_settings()

# Intent classification prompt
ROUTER_SYSTEM_PROMPT = """You are an intent classifier. Analyze the user's message and classify it into one of the following categories:

1. "chat" - General conversation, greetings, chitchat, or questions that don't require external data
2. "search" - Questions requiring current/real-time information from the web (news, recent events, current prices, etc.)
3. "wikipedia" - Questions about factual knowledge, history, science, famous people, places, concepts
4. "rag" - Questions about specific documents, files, or internal knowledge base
5. "sql" - Questions requiring database queries (statistics, data analysis, reports, user data)

Respond with ONLY the category name in lowercase, nothing else.

Examples:
- "Hello, how are you?" -> chat
- "What's the latest news about AI?" -> search
- "Who was Albert Einstein?" -> wikipedia
- "What documents do we have about project X?" -> rag
- "How many users signed up last month?" -> sql
- "Tell me about the French Revolution" -> wikipedia
- "What's the current stock price of Apple?" -> search
"""


async def classify_intent(state: ChatState) -> ChatState:
    """Classify user intent using LLM."""
    # Get the last user message
    last_message = None
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage):
            last_message = msg.content
            break

    if not last_message:
        state.intent = "chat"
        state.current_node = "router"
        return state

    # Use LLM to classify intent
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=settings.openai_api_key,
    )

    response = await llm.ainvoke([
        {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
        {"role": "user", "content": last_message},
    ])

    intent = response.content.strip().lower()

    # Validate intent
    valid_intents = {"chat", "search", "wikipedia", "rag", "sql"}
    if intent not in valid_intents:
        intent = "chat"

    state.intent = intent
    state.current_node = "router"
    return state


def route_intent(state: ChatState) -> Literal["chat", "search", "wikipedia", "rag", "sql"]:
    """Route to the appropriate subgraph based on intent."""
    return state.intent
