"""Chat schemas."""
from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Schema for chat request."""

    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[UUID] = None


class MessageResponse(BaseModel):
    """Schema for a single message."""

    id: UUID
    role: str
    content: str
    tool_calls: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    """Schema for conversation with messages."""

    id: UUID
    title: str
    created_at: datetime
    messages: List[MessageResponse] = []

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    """Schema for non-streaming chat response."""

    conversation_id: UUID
    message: MessageResponse
    intent: str


class StreamEvent(BaseModel):
    """Schema for SSE stream events."""

    type: str  # token, tool_start, tool_end, error, done
    content: Optional[str] = None
    name: Optional[str] = None
    result: Optional[Any] = None
    conversation_id: Optional[str] = None
    message_id: Optional[str] = None
