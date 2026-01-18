"""Chat API routes with SSE streaming support."""
import json
from typing import AsyncGenerator
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.db.models import User
from app.graph import get_graph
from app.graph.state import ChatState
from app.schemas.chat import ChatRequest, ChatResponse, ConversationResponse, StreamEvent
from app.services.chat_service import ChatService

router = APIRouter()


async def generate_sse_events(
    state: ChatState,
    chat_service: ChatService,
    conversation_id: UUID,
) -> AsyncGenerator[str, None]:
    """Generate SSE events from LangGraph stream."""
    graph = get_graph()

    try:
        # Stream events from the graph
        async for event in graph.astream_events(state, version="v2"):
            event_type = event.get("event", "")
            event_name = event.get("name", "")
            event_data = event.get("data", {})

            # Handle different event types
            if event_type == "on_chat_model_stream":
                # Token streaming from LLM
                chunk = event_data.get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    sse_event = StreamEvent(
                        type="token",
                        content=chunk.content,
                    )
                    yield f"data: {sse_event.model_dump_json()}\n\n"

            elif event_type == "on_chain_start":
                # Node started
                if event_name in ["search", "wikipedia", "rag", "sql"]:
                    sse_event = StreamEvent(
                        type="tool_start",
                        name=event_name,
                    )
                    yield f"data: {sse_event.model_dump_json()}\n\n"

            elif event_type == "on_chain_end":
                # Node completed
                if event_name in ["search", "wikipedia", "rag", "sql"]:
                    output = event_data.get("output", {})
                    result_summary = None

                    if event_name == "search" and output.get("search_results"):
                        result_summary = f"Found {len(output['search_results'])} results"
                    elif event_name == "wikipedia" and output.get("wiki_content"):
                        result_summary = "Wikipedia content retrieved"
                    elif event_name == "rag" and output.get("rag_context"):
                        result_summary = f"Found {len(output['rag_context'])} relevant documents"
                    elif event_name == "sql" and output.get("sql_results"):
                        result_summary = f"Query returned {len(output['sql_results'])} rows"

                    sse_event = StreamEvent(
                        type="tool_end",
                        name=event_name,
                        result=result_summary,
                    )
                    yield f"data: {sse_event.model_dump_json()}\n\n"

        # Get final state
        final_state = await graph.ainvoke(state)

        # Save assistant message to database
        if final_state.get("messages"):
            last_message = final_state["messages"][-1]
            if hasattr(last_message, "content"):
                await chat_service.add_message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=last_message.content,
                )

        # Send done event
        sse_event = StreamEvent(
            type="done",
            conversation_id=str(conversation_id),
        )
        yield f"data: {sse_event.model_dump_json()}\n\n"

    except Exception as e:
        # Send error event
        sse_event = StreamEvent(
            type="error",
            content=str(e),
        )
        yield f"data: {sse_event.model_dump_json()}\n\n"


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    """Stream chat response using SSE."""
    chat_service = ChatService(db)

    # Get or create conversation
    conversation = await chat_service.get_or_create_conversation(
        user_id=current_user.id,
        conversation_id=request.conversation_id,
    )

    # Save user message
    await chat_service.add_message(
        conversation_id=conversation.id,
        role="user",
        content=request.message,
    )

    # Get conversation history
    messages = await chat_service.get_conversation_messages(
        conversation_id=conversation.id,
        user_id=current_user.id,
    )

    # Convert to LangChain messages
    lc_messages = []
    for msg in messages:
        if msg.role == "user":
            lc_messages.append(HumanMessage(content=msg.content))
        # Note: AI messages are handled internally by the graph

    # Add current message
    lc_messages.append(HumanMessage(content=request.message))

    # Create initial state
    state = ChatState(
        messages=lc_messages,
        user_id=str(current_user.id),
        conversation_id=str(conversation.id),
    )

    return StreamingResponse(
        generate_sse_events(state, chat_service, conversation.id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/", response_model=ChatResponse)
async def chat_sync(
    request: ChatRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    """Synchronous chat endpoint (non-streaming)."""
    chat_service = ChatService(db)

    # Get or create conversation
    conversation = await chat_service.get_or_create_conversation(
        user_id=current_user.id,
        conversation_id=request.conversation_id,
    )

    # Save user message
    await chat_service.add_message(
        conversation_id=conversation.id,
        role="user",
        content=request.message,
    )

    # Create state
    state = ChatState(
        messages=[HumanMessage(content=request.message)],
        user_id=str(current_user.id),
        conversation_id=str(conversation.id),
    )

    # Run graph
    graph = get_graph()
    result = await graph.ainvoke(state)

    # Save assistant message
    assistant_content = ""
    if result.get("messages"):
        last_message = result["messages"][-1]
        if hasattr(last_message, "content"):
            assistant_content = last_message.content

    message = await chat_service.add_message(
        conversation_id=conversation.id,
        role="assistant",
        content=assistant_content,
    )

    return ChatResponse(
        conversation_id=conversation.id,
        message=message,
        intent=result.get("intent", "chat"),
    )


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    current_user: CurrentUser,
    db: DbSession,
):
    """List all conversations for the current user."""
    chat_service = ChatService(db)
    conversations = await chat_service.get_user_conversations(current_user.id)
    return conversations


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    """Get a specific conversation with messages."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_or_create_conversation(
        user_id=current_user.id,
        conversation_id=conversation_id,
    )

    messages = await chat_service.get_conversation_messages(
        conversation_id=conversation.id,
        user_id=current_user.id,
    )

    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        messages=messages,
    )
