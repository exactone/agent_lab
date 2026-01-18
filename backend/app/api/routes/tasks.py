"""Async task API routes."""
import json
from typing import Optional
from uuid import UUID

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DbSession
from app.db.models import AsyncTask
from app.schemas.task import TaskCreate, TaskResponse, TaskStatus
from worker.celery_app import celery_app
from worker.tasks import process_long_chat

router = APIRouter()


@router.post("/", response_model=TaskStatus, status_code=202)
async def create_async_task(
    request: TaskCreate,
    current_user: CurrentUser,
    db: DbSession,
):
    """Create a new async task for long-running operations.

    Returns a task ID that can be used to poll for status.
    """
    # Create task record in database
    task = AsyncTask(
        user_id=current_user.id,
        celery_task_id="",  # Will be updated after Celery task is created
        task_type=request.task_type,
        input_data=json.dumps({
            "message": request.message,
            "conversation_id": str(request.conversation_id) if request.conversation_id else None,
        }),
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Create Celery task
    celery_task = process_long_chat.delay(
        task_id=str(task.id),
        user_id=str(current_user.id),
        message=request.message,
        conversation_id=str(request.conversation_id) if request.conversation_id else None,
    )

    # Update task with Celery task ID
    task.celery_task_id = celery_task.id
    await db.commit()

    return TaskStatus(
        task_id=task.id,
        celery_task_id=celery_task.id,
        status="pending",
        progress=0,
    )


@router.get("/{task_id}", response_model=TaskStatus)
async def get_task_status(
    task_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    """Get the status of an async task."""
    # Get task from database
    result = await db.execute(
        select(AsyncTask).where(
            AsyncTask.id == task_id,
            AsyncTask.user_id == current_user.id,
        )
    )
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Get Celery task status
    celery_result = AsyncResult(task.celery_task_id, app=celery_app)

    # Map Celery state to our status
    status = task.status
    progress = task.progress
    error_message = task.error_message

    if celery_result.state == "PENDING":
        status = "pending"
        progress = 0
    elif celery_result.state == "PROCESSING":
        status = "processing"
        meta = celery_result.info or {}
        progress = meta.get("progress", 0)
    elif celery_result.state == "SUCCESS":
        status = "completed"
        progress = 100
    elif celery_result.state == "FAILURE":
        status = "failed"
        error_message = str(celery_result.info) if celery_result.info else "Unknown error"

    # Update database if status changed
    if status != task.status or progress != task.progress:
        task.status = status
        task.progress = progress
        if error_message:
            task.error_message = error_message
        await db.commit()

    return TaskStatus(
        task_id=task.id,
        celery_task_id=task.celery_task_id,
        status=status,
        progress=progress,
        error_message=error_message,
    )


@router.get("/{task_id}/result", response_model=TaskResponse)
async def get_task_result(
    task_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    """Get the result of a completed async task."""
    # Get task from database
    result = await db.execute(
        select(AsyncTask).where(
            AsyncTask.id == task_id,
            AsyncTask.user_id == current_user.id,
        )
    )
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Check if task is completed
    if task.status not in ["completed", "failed"]:
        raise HTTPException(
            status_code=400,
            detail=f"Task is not yet completed. Current status: {task.status}"
        )

    # Parse result
    task_result = None
    if task.result:
        try:
            task_result = json.loads(task.result)
        except json.JSONDecodeError:
            task_result = task.result

    return TaskResponse(
        task_id=task.id,
        status=task.status,
        result=task_result,
        progress=task.progress,
        created_at=task.created_at,
        completed_at=task.completed_at,
    )


@router.delete("/{task_id}")
async def cancel_task(
    task_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    """Cancel a pending or processing task."""
    # Get task from database
    result = await db.execute(
        select(AsyncTask).where(
            AsyncTask.id == task_id,
            AsyncTask.user_id == current_user.id,
        )
    )
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.status in ["completed", "failed"]:
        raise HTTPException(
            status_code=400,
            detail="Cannot cancel a completed or failed task"
        )

    # Revoke Celery task
    celery_app.control.revoke(task.celery_task_id, terminate=True)

    # Update task status
    task.status = "failed"
    task.error_message = "Task cancelled by user"
    await db.commit()

    return {"message": "Task cancelled successfully"}
