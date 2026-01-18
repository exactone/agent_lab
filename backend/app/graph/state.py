"""LangGraph State definitions."""
from typing import Annotated, Any, Literal, Optional, Sequence
from uuid import UUID

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class ChatState(BaseModel):
    """Main chat state for the LangGraph workflow.

    This state is passed between nodes and tracks the conversation flow.
    """

    # Messages with automatic message merging
    messages: Annotated[Sequence[BaseMessage], add_messages] = Field(default_factory=list)

    # User context
    user_id: str = ""
    conversation_id: str = ""

    # Routing information
    intent: Literal["chat", "search", "wikipedia", "rag", "sql"] = "chat"

    # Tool/Subgraph results
    tool_results: Optional[dict[str, Any]] = None
    search_results: Optional[list[dict[str, Any]]] = None
    wiki_content: Optional[str] = None
    rag_context: Optional[list[str]] = None
    sql_results: Optional[list[dict[str, Any]]] = None

    # Error handling
    error: Optional[str] = None

    # Metadata for streaming
    current_node: str = ""


class SubgraphState(BaseModel):
    """State for subgraph operations.

    Used by search, wikipedia, rag, and sql subgraphs.
    """

    # Input from main graph
    query: str = ""
    original_message: str = ""

    # Rewritten query for better results
    rewritten_query: str = ""

    # Results
    raw_results: Optional[Any] = None
    processed_results: Optional[Any] = None
    final_answer: str = ""

    # Error handling
    error: Optional[str] = None
