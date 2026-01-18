# LangGraph Chatbot

A full-stack AI chatbot application built with LangGraph, FastAPI, and React. Features intelligent routing to specialized tools including web search, Wikipedia, RAG (vector search), and SQL database queries.

## Features

- **Intelligent Intent Routing**: Automatically routes queries to the appropriate tool based on context
- **Web Search**: Real-time web search using SerpAPI/Google Search
- **Wikipedia Integration**: Factual knowledge lookup from Wikipedia
- **RAG (Vector Search)**: Document similarity search using pgvector
- **SQL Queries**: Natural language to SQL conversion for database queries
- **SSE Streaming**: Real-time streaming responses with tool execution indicators
- **Async Task Processing**: Celery-based background processing for long-running tasks
- **JWT Authentication**: Secure user authentication

## Tech Stack

### Backend
- Python 3.12
- FastAPI
- LangGraph / LangChain
- SQLAlchemy + AsyncPG
- PostgreSQL + pgvector
- Celery + RabbitMQ
- Redis

### Frontend
- React 18
- TypeScript
- Vite
- TailwindCSS
- Zustand (State Management)

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   React     │────▶│   FastAPI    │────▶│   LangGraph     │
│   Frontend  │◀────│   Backend    │◀────│   Main Graph    │
└─────────────┘ SSE └──────────────┘     └────────┬────────┘
                           │                      │
                    ┌──────┴──────┐      ┌───────┴────────┐
                    │             │      │   Router Node   │
              ┌─────┴─────┐ ┌─────┴─────┐└───────┬────────┘
              │PostgreSQL │ │  Celery   │        │
              │+ pgvector │ │  Worker   │   ┌────┴────────────────┐
              └───────────┘ └───────────┘   │                     │
                                      ┌─────┴─────┐ ┌─────┴─────┐ ┌──────┴──────┐
                                      │  Search   │ │ Wikipedia │ │  RAG / SQL  │
                                      │ Subgraph  │ │ Subgraph  │ │  Subgraphs  │
                                      └───────────┘ └───────────┘ └─────────────┘
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- OpenAI API Key
- (Optional) SerpAPI Key for web search

### Setup

1. **Clone and configure environment:**

```bash
cd agent_lab
cp .env.example .env
# Edit .env and add your API keys
```

2. **Start all services:**

```bash
docker-compose up -d
```

3. **Access the application:**

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- RabbitMQ Management: http://localhost:15672

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key for LLM | Yes |
| `SERPAPI_KEY` | SerpAPI key for web search | No |
| `JWT_SECRET_KEY` | Secret key for JWT tokens | Yes |
| `DATABASE_URL` | PostgreSQL connection string | Auto |
| `REDIS_URL` | Redis connection string | Auto |
| `RABBITMQ_URL` | RabbitMQ connection string | Auto |

## Project Structure

```
agent_lab/
├── docker-compose.yml      # Container orchestration
├── .env.example            # Environment template
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml      # Python dependencies
│   ├── app/
│   │   ├── main.py         # FastAPI entry point
│   │   ├── config.py       # Settings management
│   │   ├── api/routes/     # API endpoints
│   │   ├── core/           # Security, exceptions
│   │   ├── db/             # Database models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   └── graph/          # LangGraph components
│   │       ├── main_graph.py
│   │       ├── state.py
│   │       ├── nodes/
│   │       └── subgraphs/
│   └── worker/             # Celery tasks
│
└── frontend/
    ├── Dockerfile
    ├── package.json
    └── src/
        ├── api/            # API clients
        ├── components/     # React components
        ├── hooks/          # Custom hooks
        ├── pages/          # Page components
        ├── store/          # Zustand stores
        └── types/          # TypeScript types
```

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get JWT token
- `GET /api/auth/me` - Get current user info

### Chat
- `POST /api/chat/stream` - Stream chat response (SSE)
- `POST /api/chat/` - Synchronous chat
- `GET /api/chat/conversations` - List conversations
- `GET /api/chat/conversations/{id}` - Get conversation with messages

### Tasks (Async)
- `POST /api/tasks/` - Create async task
- `GET /api/tasks/{id}` - Get task status
- `GET /api/tasks/{id}/result` - Get task result
- `DELETE /api/tasks/{id}` - Cancel task

## Development

### Local Development (without Docker)

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Running Tests

```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm run test
```

## LangGraph Flow

The chatbot uses a main graph with conditional routing:

1. **Router Node**: Classifies user intent (chat, search, wikipedia, rag, sql)
2. **Conditional Routing**: Routes to appropriate subgraph
3. **Subgraph Execution**: Specialized processing for each intent
4. **Response Node**: Generates final response with context

```
[START] → [Router] → ─┬─→ [Chat Node] ────────→ [END]
                      ├─→ [Search Subgraph] ──→ [Response] → [END]
                      ├─→ [Wikipedia Subgraph] → [Response] → [END]
                      ├─→ [RAG Subgraph] ─────→ [Response] → [END]
                      └─→ [SQL Subgraph] ─────→ [Response] → [END]
```

## License

MIT
