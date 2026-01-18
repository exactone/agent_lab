"""Chat node for general conversation."""
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI

from app.config import get_settings
from app.graph.state import ChatState

settings = get_settings()

CHAT_SYSTEM_PROMPT = """You are a helpful, friendly AI assistant. Engage in natural conversation with the user.
Be concise but informative. If you don't know something, say so honestly.
You can help with general questions, explanations, creative writing, and casual chat."""


async def chat_node(state: ChatState) -> ChatState:
    """Handle general chat conversations."""
    state.current_node = "chat"

    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0.7,
        api_key=settings.openai_api_key,
        streaming=True,
    )

    # Prepare messages
    messages = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]

    for msg in state.messages:
        if hasattr(msg, "type"):
            if msg.type == "human":
                messages.append({"role": "user", "content": msg.content})
            elif msg.type == "ai":
                messages.append({"role": "assistant", "content": msg.content})

    response = await llm.ainvoke(messages)

    # Add response to messages
    state.messages = list(state.messages) + [AIMessage(content=response.content)]

    return state
