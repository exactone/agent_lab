"""Celery tasks for long-running operations."""
import asyncio
import json
from datetime import datetime, timezone
from typing import Any, Dict

from celery import states
from langchain_core.messages import HumanMessage
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

from app.config import get_settings
from app.db.models import AsyncTask, Conversation, Message
from app.graph import get_graph
from app.graph.state import ChatState
from worker.celery_app import celery_app

settings = get_settings()


def run_async(coro):
    """Helper to run async code in sync context."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _process_chat_task(
    task_id: str,
    user_id: str,
    message: str,
    conversation_id: str | None,
    update_progress,
) -> Dict[str, Any]:
    """Internal async function to process chat task."""
    engine = create_async_engine(settings.database_url)

    try:
        async with AsyncSession(engine) as session:
            # Update progress
            update_progress(10, "Initializing...")

            # Get or create conversation
            if conversation_id:
                result = await session.execute(
                    select(Conversation).where(
                        Conversation.id == conversation_id,
                        Conversation.user_id == user_id,
                    )
                )
                conversation = result.scalar_one_or_none()
            else:
                conversation = None

            if not conversation:
                conversation = Conversation(user_id=user_id)
                session.add(conversation)
                await session.commit()
                await session.refresh(conversation)

            # Save user message
            user_message = Message(
                conversation_id=conversation.id,
                role="user",
                content=message,
            )
            session.add(user_message)
            await session.commit()

            update_progress(20, "Processing message...")

            # Create state
            state = ChatState(
                messages=[HumanMessage(content=message)],
                user_id=user_id,
                conversation_id=str(conversation.id),
            )

            update_progress(30, "Running AI graph...")

            # Run graph
            graph = get_graph()
            result = await graph.ainvoke(state)

            update_progress(80, "Saving response...")

            # Extract assistant response
            assistant_content = ""
            if result.get("messages"):
                last_message = result["messages"][-1]
                if hasattr(last_message, "content"):
                    assistant_content = last_message.content

            # Save assistant message
            assistant_message = Message(
                conversation_id=conversation.id,
                role="assistant",
                content=assistant_content,
            )
            session.add(assistant_message)
            await session.commit()
            await session.refresh(assistant_message)

            update_progress(100, "Complete")

            return {
                "conversation_id": str(conversation.id),
                "message_id": str(assistant_message.id),
                "content": assistant_content,
                "intent": result.get("intent", "chat"),
            }

    finally:
        await engine.dispose()


@celery_app.task(bind=True, name="worker.tasks.process_long_chat")
def process_long_chat(
    self,
    task_id: str,
    user_id: str,
    message: str,
    conversation_id: str | None = None,
) -> Dict[str, Any]:
    """Process a long-running chat task asynchronously.

    This task is used when the estimated processing time exceeds
    the synchronous threshold (default 30 seconds).
    """

    def update_progress(progress: int, status: str):
        """Update task progress."""
        self.update_state(
            state="PROCESSING",
            meta={
                "progress": progress,
                "status": status,
            }
        )

    try:
        result = run_async(
            _process_chat_task(
                task_id=task_id,
                user_id=user_id,
                message=message,
                conversation_id=conversation_id,
                update_progress=update_progress,
            )
        )

        # Update task record in database
        run_async(_update_task_completed(task_id, result))

        return result

    except Exception as e:
        # Update task record with error
        run_async(_update_task_failed(task_id, str(e)))
        raise


async def _update_task_completed(task_id: str, result: Dict[str, Any]):
    """Update task record as completed."""
    engine = create_async_engine(settings.database_url)
    try:
        async with AsyncSession(engine) as session:
            await session.execute(
                update(AsyncTask)
                .where(AsyncTask.id == task_id)
                .values(
                    status="completed",
                    result=json.dumps(result),
                    progress=100,
                    completed_at=datetime.now(timezone.utc),
                )
            )
            await session.commit()
    finally:
        await engine.dispose()


async def _update_task_failed(task_id: str, error_message: str):
    """Update task record as failed."""
    engine = create_async_engine(settings.database_url)
    try:
        async with AsyncSession(engine) as session:
            await session.execute(
                update(AsyncTask)
                .where(AsyncTask.id == task_id)
                .values(
                    status="failed",
                    error_message=error_message,
                    completed_at=datetime.now(timezone.utc),
                )
            )
            await session.commit()
    finally:
        await engine.dispose()
