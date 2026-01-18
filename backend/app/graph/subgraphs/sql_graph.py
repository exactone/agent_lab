"""SQL subgraph for database queries using natural language."""
import json
import re
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

from app.config import get_settings
from app.graph.state import ChatState, SubgraphState

settings = get_settings()

# Allowed tables for querying (security measure)
ALLOWED_TABLES = ["users", "conversations", "messages", "documents", "async_tasks"]

# Schema information for the LLM
DB_SCHEMA = """
Available tables:
1. users (id UUID, email VARCHAR, created_at TIMESTAMP)
2. conversations (id UUID, user_id UUID, title VARCHAR, created_at TIMESTAMP)
3. messages (id UUID, conversation_id UUID, role VARCHAR, content TEXT, created_at TIMESTAMP)
4. documents (id UUID, title VARCHAR, content TEXT, source VARCHAR, created_at TIMESTAMP)
5. async_tasks (id UUID, user_id UUID, status VARCHAR, task_type VARCHAR, progress INT, created_at TIMESTAMP)

Note: Only SELECT queries are allowed. No INSERT, UPDATE, DELETE, or DROP.
"""


async def generate_sql(state: SubgraphState) -> SubgraphState:
    """Generate SQL query from natural language."""
    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0,
        api_key=settings.openai_api_key,
    )

    prompt = f"""You are a SQL expert. Convert the user's natural language question into a PostgreSQL SELECT query.

{DB_SCHEMA}

Rules:
1. ONLY generate SELECT queries - never INSERT, UPDATE, DELETE, DROP, or any data modification
2. Use proper PostgreSQL syntax
3. Include appropriate JOINs when needed
4. Limit results to 100 rows max
5. Return ONLY the SQL query, no explanations

User question: {state.query}

SQL Query:"""

    response = await llm.ainvoke([{"role": "user", "content": prompt}])
    sql = response.content.strip()

    # Remove markdown code blocks if present
    sql = re.sub(r"^```sql\s*", "", sql)
    sql = re.sub(r"\s*```$", "", sql)
    sql = sql.strip()

    state.rewritten_query = sql
    return state


async def validate_sql(state: SubgraphState) -> SubgraphState:
    """Validate the SQL query for safety."""
    sql = state.rewritten_query.lower()

    # Check for dangerous operations
    dangerous_keywords = [
        "insert", "update", "delete", "drop", "truncate",
        "alter", "create", "grant", "revoke", "exec",
        "execute", "--", ";--", "/*", "*/",
    ]

    for keyword in dangerous_keywords:
        if keyword in sql:
            state.error = f"Unsafe SQL detected: {keyword} operations are not allowed"
            return state

    # Verify it's a SELECT query
    if not sql.strip().startswith("select"):
        state.error = "Only SELECT queries are allowed"
        return state

    return state


async def execute_sql(state: SubgraphState) -> SubgraphState:
    """Execute the validated SQL query."""
    if state.error:
        return state

    try:
        engine = create_async_engine(settings.database_url)
        async with AsyncSession(engine) as session:
            # Add LIMIT if not present
            sql = state.rewritten_query
            if "limit" not in sql.lower():
                sql = f"{sql} LIMIT 100"

            result = await session.execute(text(sql))
            rows = result.fetchall()
            columns = result.keys()

            # Convert to list of dicts
            state.processed_results = [
                dict(zip(columns, row))
                for row in rows
            ]

            # Convert non-serializable types
            for row in state.processed_results:
                for key, value in row.items():
                    if hasattr(value, "isoformat"):  # datetime
                        row[key] = value.isoformat()
                    elif hasattr(value, "hex"):  # UUID
                        row[key] = str(value)

    except Exception as e:
        state.error = f"SQL execution failed: {str(e)}"
        state.processed_results = []

    finally:
        await engine.dispose()

    return state


def create_sql_subgraph() -> StateGraph:
    """Create the SQL subgraph."""
    graph = StateGraph(SubgraphState)

    graph.add_node("generate", generate_sql)
    graph.add_node("validate", validate_sql)
    graph.add_node("execute", execute_sql)

    graph.add_edge(START, "generate")
    graph.add_edge("generate", "validate")
    graph.add_edge("validate", "execute")
    graph.add_edge("execute", END)

    return graph.compile()


async def sql_node(state: ChatState) -> ChatState:
    """Main SQL node that runs the SQL subgraph."""
    state.current_node = "sql"

    # Get user query
    query = ""
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage):
            query = msg.content
            break

    # Run subgraph
    subgraph = create_sql_subgraph()
    subgraph_state = SubgraphState(query=query, original_message=query)

    result = await subgraph.ainvoke(subgraph_state)

    # Transfer results to main state
    state.sql_results = result.get("processed_results", [])
    if result.get("error"):
        state.error = result["error"]

    return state
