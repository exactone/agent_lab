"""Task schemas for async Celery tasks."""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    """Schema for creating an async task."""

    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[UUID] = None
    task_type: str = "chat"  # chat, search, rag, sql


class TaskStatus(BaseModel):
    """Schema for task status check."""

    task_id: UUID
    celery_task_id: str
    status: str  # pending, processing, completed, failed
    progress: int = 0
    error_message: Optional[str] = None


class TaskResponse(BaseModel):
    """Schema for task result."""

    task_id: UUID
    status: str
    result: Optional[Any] = None
    progress: int = 0
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
