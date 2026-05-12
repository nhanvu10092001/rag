# 🚀  — Multi-Service AI Platform

> RAG Chatbot · Image Processing · Multi-Agent Workflows · MCP Tools

 is a production-grade AI platform combining a **Retrieval-Augmented Generation (RAG) chatbot**, **image processing pipelines**, and **multi-agent AI workflows**. Users can upload documents (PDF, Excel, CSV, images, audio), have them indexed into a vector store, and chat with an AI assistant that retrieves contextual answers from those documents.

---

## 📋 Table of Contents

- [Architecture Overview](#architecture-overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [RAG Package Monorepo](#rag-package-monorepo)
- [Key Features](#key-features)
- [Setup & Installation](#setup--installation)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
- [Docker Deployment](#docker-deployment)
- [Monitoring & Observability](#monitoring--observability)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Platform                              │
│                                                                     │
│  ┌──────────┐    REST/SSE     ┌──────────────────────────────────┐  │
│  │  React   │ ◄──────────── ►│         FastAPI Backend           │  │
│  │  (Vite)  │                │                                    │  │
│  │          │                │  ┌─────────┐  ┌────────────────┐  │  │
│  │ • Chat   │                │  │  Auth   │  │  Chat Agent    │  │  │
│  │ • Image  │                │  │  (JWT)  │  │  (LangGraph)   │  │  │
│  │ • Admin  │                │  └─────────┘  └───────┬────────┘  │  │
│  │ • Dash   │                │                       │           │  │
│  └──────────┘                │  ┌────────────────────▼────────┐  │  │
│                              │  │      RAG Package (llm-utils) │  │  │
│                              │  │  • Indexing   • Query        │  │  │
│                              │  │  • Chunking   • Retrieval    │  │  │
│                              │  └───────────┬─────────────────┘  │  │
│                              └──────────────┼────────────────────┘  │
│                                             │                       │
│  ┌──────────┐  ┌──────────┐  ┌─────────────▼──────┐  ┌──────────┐ │
│  │  Redis   │  │  Kafka   │  │  PGVector / Qdrant │  │  MinIO   │ │
│  │  (Cache) │  │  (Queue) │  │  (Vector Store)    │  │  (S3)    │ │
│  └──────────┘  └──────────┘  └────────────────────┘  └──────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
User → FE (React) → BE (FastAPI)
                         ├── Auth (JWT + bcrypt) → PostgreSQL
                         ├── Chat Agent (LangGraph) → RAG Plugin → PGVector/Qdrant
                         │     ├── Streaming SSE response
                         │     ├── Tool calls: web search, calculator, vision, MCP I/O
                         │     └── File Upload → S3 → Background RAG Indexing
                         ├── Multi-Agent (Planner → Executor → Reviewer)
                         └── Image Processing → Kafka → Worker → S3/MongoDB
```

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 19, Vite 8, Material UI 7, Axios, React Router |
| **Backend** | Python, FastAPI, SQLAlchemy, LangChain, LangGraph |
| **AI / LLM** | OpenAI, Google Gemini, Anthropic Claude, Ollama, Qwen, vLLM, LM Studio |
| **RAG Engine** | LangChain RAG, Semantic Chunking, 8+ Retriever Strategies |
| **Vector DB** | PGVector (PostgreSQL), Qdrant |
| **Storage** | MinIO / S3 (boto3) |
| **Message Queue** | Apache Kafka |
| **Cache** | Redis |
| **Database** | PostgreSQL (auth, chat, vectors), MongoDB (image metadata) |
| **Auth** | JWT (HS256), bcrypt, Fernet encryption for API keys |
| **Monitoring** | Prometheus, Grafana, Promtail/Loki |
| **CI/CD** | GitHub Actions |

---

## Project Structure

```
rag/
├── BE/                              # Backend — FastAPI
│   ├── main.py                      # Entry point, CORS, routers, lifespan
│   ├── const.py                     # Environment variables & constants
│   ├── database.py                  # SQLAlchemy engine (PostgreSQL)
│   ├── rag_config.py                # YAML loader for RAG configuration
│   ├── rag_config.yaml              # RAG config: LLM, embeddings, chunking, retriever
│   ├── auth/                        # Authentication (JWT + bcrypt + Fernet)
│   │   ├── router.py                # Auth endpoints + multi-provider API key management
│   │   ├── service.py               # Business logic, encrypted key storage
│   │   ├── models.py                # Account SQLAlchemy model
│   │   ├── schemas.py               # Pydantic schemas
│   │   ├── crypto.py                # Fernet encryption for API keys
│   │   └── utils.py                 # JWT creation/verification, password hashing
│   ├── admin/                       # Admin dashboard (RBAC, user mgmt, analytics)
│   ├── team/                        # Team/org management
│   ├── middleware/                   # Rate limiting, RBAC, input validators
│   ├── models/                      # Shared DB models (AI models, audit, usage, teams)
│   ├── services/
│   │   ├── chatbot_app/
│   │   │   ├── chat/                # Core chat service
│   │   │   │   ├── agent.py         # LangGraph ChatAgent (638 lines)
│   │   │   │   ├── llm_factory.py   # Multi-provider LLM factory (9 providers)
│   │   │   │   ├── multi_agent.py   # Planner → Executor → Reviewer workflow
│   │   │   │   ├── router.py        # Chat endpoints (1057 lines)
│   │   │   │   ├── thread_manager.py # Thread CRUD, messages, search
│   │   │   │   ├── tools/           # Agent tools: RAG, web search, vision, MCP
│   │   │   │   ├── rag_evaluator.py # RAG quality evaluation (precision, recall)
│   │   │   │   └── media_processor.py # Image→Vision, Audio→Whisper preprocessing
│   │   │   ├── file_upload/         # Legacy file upload (Kafka)
│   │   │   └── webhook/             # Webhook receiver (Redis)
│   │   ├── image_app/               # Image processing service
│   │   │   ├── img_upload/          # Upload images to S3
│   │   │   ├── img_blurring/        # Image blurring (Kafka async)
│   │   │   ├── img_ocr/             # OCR: receipt/invoice + driving license
│   │   │   └── webhook/             # Webhook receiver
│   │   ├── model_service.py         # AI model registry & availability
│   │   ├── usage_service.py         # Token & API usage tracking
│   │   ├── audit_service.py         # Audit logging
│   │   └── team_service.py          # Team/org logic
│   └── misc/                        # Shared infra clients (Redis, MongoDB, S3, Kafka)
│
├── FE/                              # Frontend — React + Vite + MUI
│   └── src/
│       ├── App.jsx                  # Routes: SignIn, SignUp, Dashboard, Chat, Image, Admin
│       ├── pages/
│       │   ├── ChatbotApp.jsx       # Chat UI: threads, streaming SSE, file upload, markdown
│       │   ├── ImageApp.jsx         # Image upload, OCR, blurring UI
│       │   ├── Dashboard.jsx        # Account info & stats
│       │   ├── AdminDashboard.jsx   # Admin: users, usage analytics, audit logs
│       │   ├── Profile.jsx          # User settings & API key management
│       │   ├── Accounts.jsx         # Account management
│       │   ├── SignIn.jsx / SignUp.jsx # Authentication pages
│       │   └── ...
│       ├── context/                 # AuthContext, ThemeContext (dark mode)
│       ├── layouts/                 # DashboardLayout, ChatLayout
│       └── api/                     # Axios instance with JWT interceptor
│
├── RAG_package/                     # Modular LLM Utilities Monorepo
│   ├── packages/
│   │   ├── llm-utils-core/          # Base: TaskPlugin abstract, PluginLoader
│   │   ├── llm-utils-llm/           # LLM & Embeddings factories (OpenAI, Ollama)
│   │   ├── llm-utils-rag/           # RAG Plugin: index, query, delete, chunking, retrieval
│   │   ├── llm-utils-vector/        # Vector Store: PGVector & Qdrant providers
│   │   ├── llm-utils-subagent/      # SubagentRegistry, tool wrappers, graph helpers
│   │   └── llm-utils-mcp/           # MCP Server: tool registry, exporters
│   ├── Makefile                     # Build & install commands
│   └── pyproject.toml               # Workspace config
│
├── mq_packages/                     # Message Queue library (Kafka)
├── infra/                           # Grafana, Prometheus, Promtail configs
├── scripts/                         # Backup scripts (DB & full)
├── docker-compose.yml               # Full-stack: PGVector, Redis, Kafka, MinIO, BE, FE
├── docker-compose.monitoring.yml    # Prometheus + Grafana stack
├── docker-compose.prod.yml          # Production overrides
└── PLAN.md                          # Feature roadmap & development plan
```

---

## RAG Package Monorepo

The `RAG_package/` is a Python monorepo with 6 installable packages:

| Package | Purpose |
|---------|---------|
| **llm-utils-core** | `TaskPlugin` abstract class, plugin loader — the foundation |
| **llm-utils-llm** | `LLMFactory` & `EmbeddingsFactory` — creates LangChain models from config (OpenAI, Ollama) |
| **llm-utils-vector** | `VectorStoreManager` — sync/async providers for **PGVector** & **Qdrant** with connection pooling |
| **llm-utils-rag** | `RAGPlugin` — full RAG pipeline: indexing, querying, deletion with 8+ retriever strategies |
| **llm-utils-subagent** | `SubagentRegistry` — creates pluggable subagents (Simple/ReAct) as LangChain tools |
| **llm-utils-mcp** | MCP Server with tool registry and exporters for file I/O operations |

### RAG Pipeline Details

**Chunking strategies** (configurable via `rag_config.yaml`):
- Semantic chunking (embedding-based breakpoints with category detection)
- Standard `RecursiveCharacterTextSplitter`
- Code-aware chunking, Markdown-aware chunking, Contextual chunking

**Retriever strategies** (8+ types):
- `vector_store_retriever` — basic similarity/MMR/threshold search
- `hypothetical` — HyDE (Hypothetical Document Embeddings)
- `multi_query_retriever` — generates multiple query variants
- `contextual_compression_retriever` — LLMChainExtractor
- `contextual_compression_retriever_LLMChainFilter`
- `contextual_compression_retriever_ReRanking`
- `contextual_compression_retriever_Google_Search`
- `ensemble` — weighted combination of multiple retrievers
- `self_query_retriever` — metadata-aware structured queries

---

## Key Features

### 🤖 Chat Agent (LangGraph)
- **Multi-provider LLM support**: OpenAI, Google Gemini, Anthropic Claude, Qwen, Ollama, vLLM, HuggingFace TGI, LM Studio, custom OpenAI-compatible
- **Streaming SSE** responses with tool-use visibility
- **Thread management**: create, rename, delete, export (JSON/Markdown)
- **Message search** across all threads
- **Custom system prompts** per thread
- **Conversation summarization** for long threads (auto-triggered)
- **RAG source citations** in responses

### 📄 RAG Document Pipeline
- Upload files to threads → S3 → Background indexing via `RAGPlugin`
- Supported formats: PDF, Excel, CSV, plain text, images (Vision OCR), audio (Whisper transcription)
- Per-thread vector collections (PGVector/Qdrant)
- Real-time indexing status tracking (pending → indexing → completed/failed)
- File delete with vector cleanup

### 🧠 Multi-Agent Workflow (AI-2)
- **Coordinator** orchestrates: Planner → Executor → Reviewer
- Built with `llm-utils-subagent` `SubagentRegistry`
- Up to 2 revision rounds if reviewer finds issues
- Streams phase indicators to the UI

### 🔧 Agent Tools
- `rag_query` — search uploaded documents
- `web_search` — DuckDuckGo internet search
- `calculator` — safe math evaluation
- `get_current_datetime` — current date/time
- `analyze_image` — GPT-4o Vision for uploaded images
- MCP I/O tools — file read, directory list, file info (read-only)

### 🖼️ Image Processing
- Upload to S3 with PostgreSQL metadata
- OCR (receipt/invoice, driving license) via Kafka async workers
- Image blurring (sync + async modes)

### 🔐 Authentication & Security
- JWT (HS256) with bcrypt password hashing
- **Multi-provider API key management** — encrypted with Fernet, per-provider storage
- Rate limiting (SlowAPI)
- Input validation (file size, content type, filename length)
- RBAC (role-based access control)
- Audit logging

### 📊 Admin Dashboard
- User management & usage analytics
- Token usage tracking (prompt + completion estimates)
- Audit logs viewer
- AI model registry & activation management

### 🏗️ Infrastructure
- Docker Compose full-stack (PGVector, Redis, Kafka, MinIO, BE, FE)
- Prometheus metrics + Grafana dashboards
- Health check endpoints (liveness + readiness probes)
- Database backup scripts
- Alembic migrations

---

## Setup & Installation

### Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL 15+ (with pgvector extension)
- Redis
- MinIO (or S3-compatible storage)
- Kafka + Zookeeper
- (Optional) Ollama for local LLM support

### 1. RAG Package Setup

```bash
cd RAG_package
pip install -e packages/llm-utils-core
pip install -e packages/llm-utils-llm
pip install -e packages/llm-utils-vector
pip install -e packages/llm-utils-rag
pip install -e packages/llm-utils-subagent
pip install -e packages/llm-utils-mcp
# Or use the Makefile:
make install-all
```

### 2. Backend Setup

```bash
cd BE
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your credentials and API keys

# Run database migrations
alembic upgrade head

# Start the server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup

```bash
cd FE
npm install
# Set VITE_API_URL in .env if not default http://localhost:8000
npm run dev
```

### 4. Docker (Recommended)

```bash
# Start all infrastructure + app
docker-compose up -d

# With monitoring (Prometheus + Grafana)
docker-compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d
```

---

## Environment Variables

See `BE/.env.example` for the full list. Key variables:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET_KEY` | Secret for JWT token signing |
| `ENCRYPTION_KEY` | Fernet key for API key encryption |
| `FS_ENDPOINT`, `FS_ACCESS_KEY`, `FS_SECRET_KEY`, `FS_BUCKET` | MinIO/S3 credentials |
| `REDIS_HOST`, `REDIS_PORT` | Redis connection |
| `MQ_BROKER_URL` | Kafka bootstrap servers |
| `OPENAI_API_KEY` | Fallback OpenAI API key |
| `OLLAMA_BASE_URL` | Ollama server URL (default: `http://localhost:11434`) |
| `CORS_ORIGINS` | Allowed CORS origins (comma-separated) |

---

## API Reference

Full interactive docs available at `/docs` (Swagger) and `/redoc` (ReDoc) when the server is running.

### Authentication (`/auth`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Create account |
| POST | `/auth/login` | Login → JWT token |
| GET | `/auth/me` | Current user profile |
| GET | `/auth/api-keys` | List provider API keys (masked) |
| PUT | `/auth/api-keys/{provider}` | Set API key for a provider |
| DELETE | `/auth/api-keys/{provider}` | Remove a provider's API key |

### Chatbot (`/chatbot`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/chatbot/chat/stream` | Send message → SSE stream response |
| GET | `/chatbot/models` | List available AI models |
| POST | `/chatbot/threads` | Create new thread |
| GET | `/chatbot/threads` | List user's threads |
| PATCH | `/chatbot/threads/{id}` | Update thread title/system prompt |
| DELETE | `/chatbot/threads/{id}` | Delete a thread |
| GET | `/chatbot/threads/{id}/messages` | Get message history |
| POST | `/chatbot/threads/{id}/files` | Upload & index a document |
| GET | `/chatbot/threads/{id}/export` | Export as JSON or Markdown |
| GET | `/chatbot/messages/search?q=` | Search across all threads |

### Image (`/io`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/io/upload_file` | Upload image → async processing |
| GET | `/io/list_images` | List user's uploaded images |

### Admin (`/admin`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/users` | List all users (admin only) |
| GET | `/admin/usage` | Usage analytics |
| GET | `/admin/audit-logs` | Audit trail |

### System
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Liveness probe |
| GET | `/health/ready` | Readiness probe (checks PG, Redis, S3) |

---

## Docker Deployment

```bash
# Development (full stack)
docker-compose up -d

# Production
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# With monitoring
docker-compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d
```

Services included in `docker-compose.yml`:
- **db** — PGVector (PostgreSQL 17 with vector extension)
- **redis** — Redis 7 Alpine
- **minio** — MinIO S3-compatible storage (+ auto bucket creation)
- **zookeeper** + **kafka** — Confluent Kafka 7.5
- **backend** — FastAPI app (auto-runs Alembic migrations)
- **frontend** — React Vite dev server

---

## Monitoring & Observability

- **Prometheus** — metrics collection (`/metrics` endpoint via `prometheus-fastapi-instrumentator`)
- **Grafana** — dashboards for API latency, error rates, throughput
- **Promtail/Loki** — centralized log aggregation
- **Health checks** — `/health` (liveness) + `/health/ready` (readiness with dependency checks)
- **RAG Pipeline Metrics** — `MetricsCollector` tracks indexing/query stats, latencies, errors

---

## Development Notes

- **Coding Convention**: PEP 8 (Python), ESLint (JS/JSX)
- **Branch Strategy**: `main` → `develop` → `feature/*`
- **Commit Messages**: Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`)
- **API Docs**: Auto-generated at `/docs` (Swagger) and `/redoc`

---

## License

Private project — All rights reserved.