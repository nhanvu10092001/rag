#  Platform — Project Plan & Feature Roadmap

> **Last updated:** 2026-05-07
> **Project:**  — Multi-service AI Platform (RAG Chatbot, Image Processing, MCP Tools)

---

## 📋 Mục Lục

1. [Tổng Quan Kiến Trúc](#1-tổng-quan-kiến-trúc)
2. [Trạng Thái Hiện Tại](#2-trạng-thái-hiện-tại)
3. [Vấn Đề Cần Sửa (Bugs & Tech Debt)](#3-vấn-đề-cần-sửa-bugs--tech-debt)
4. [Feature Roadmap](#4-feature-roadmap)
5. [Chi Tiết Từng Phase](#5-chi-tiết-từng-phase)
6. [Backlog / Ý Tưởng Tương Lai](#6-backlog--ý-tưởng-tương-lai)

---

## 1. Tổng Quan Kiến Trúc

### 1.1 Cấu Trúc Dự Án

```
rag/
├── BE/                          # Backend — FastAPI (Python)
│   ├── main.py                  # FastAPI entry point, CORS, routers
│   ├── const.py                 # Environment variables & constants
│   ├── database.py              # SQLAlchemy engine (PostgreSQL)
│   ├── rag_config.py            # YAML loader cho RAG configuration
│   ├── rag_config.yaml          # RAG config: LLM, embeddings, chunking, retriever
│   ├── auth/                    # Authentication module (JWT + bcrypt)
│   │   ├── models.py            # Account, UserSettings (SQLAlchemy)
│   │   ├── router.py            # Auth endpoints: login, register, me, settings
│   │   ├── service.py           # Business logic, encrypted API key management
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── crypto.py            # Fernet encryption for API keys
│   │   └── utils.py             # JWT creation/verification, password hashing
│   ├── services/
│   │   ├── chatbot_app/         # RAG Chatbot Service
│   │   │   ├── chat/            # Core chat — LangGraph agent, streaming, threads
│   │   │   ├── auto_quotation/  # Auto quotation via Kafka
│   │   │   ├── file_upload/     # Legacy file upload (Kafka pipeline)
│   │   │   └── webhook/         # Webhook receiver (Redis result store)
│   │   └── image_app/           # Image Processing Service
│   │       ├── img_upload/      # Upload images to S3
│   │       ├── img_blurring/    # Image blurring via Kafka
│   │       ├── img_ocr/         # OCR processing via Kafka
│   │       └── webhook/         # Webhook receiver
│   ├── misc/                    # Shared infrastructure clients
│   │   ├── redis.py             # Redis client
│   │   ├── db.py                # MongoDB async client
│   │   ├── file_storage.py      # S3/MinIO client (boto3)
│   │   └── app_mq.py            # Message Queue factory (Kafka)
│   └── alembic/                 # Database migrations
│
├── FE/                          # Frontend — React + Vite + MUI
│   └── src/
│       ├── App.jsx              # Routes: SignIn, SignUp, Dashboard, Chatbot, Image
│       ├── pages/
│       │   ├── ChatbotApp.jsx   # Chat UI: threads, streaming SSE, file upload, markdown
│       │   ├── ImageApp.jsx     # Image upload, OCR, blurring UI
│       │   ├── Dashboard.jsx    # Account info, stats cards
│       │   ├── Accounts.jsx     # Account management
│       │   ├── Profile.jsx      # User profile & settings
│       │   ├── SignIn.jsx       # Login page
│       │   └── SignUp.jsx       # Registration page
│       ├── api/authApi.js       # Axios instance with JWT interceptor
│       ├── context/AuthContext.jsx  # React auth context
│       ├── layouts/DashboardLayout/ # Sidebar dashboard layout
│       └── theme.js             # MUI theme customization
│
└── RAG_package/                 # Modular LLM Utilities Library (monorepo)
    ├── setup.py                 # Workspace-wide setup
    ├── Makefile                 # Build & install commands
    └── packages/
        ├── llm-utils-core/      # Base abstracts: TaskPlugin, PluginLoader
        ├── llm-utils-llm/       # LLM & Embeddings factories (OpenAI, Ollama)
        ├── llm-utils-rag/       # RAG Plugin: index, query, delete, chunking, retrieval
        ├── llm-utils-vector/    # Vector Store: PGVector, Qdrant providers
        ├── llm-utils-mcp/       # MCP Server: tool registry, exporters
        └── llm-utils-mcp-io/    # MCP I/O tools: file, directory operations
```

### 1.2 Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | FastAPI, SQLAlchemy, LangChain, LangGraph, PostgreSQL |
| **Frontend** | React 19, Vite 8, Material UI 7, Axios |
| **AI/LLM** | OpenAI GPT-4o-mini, Ollama (Qwen3), LangGraph Agent |
| **RAG** | LangChain RAG, PGVector / Qdrant, Semantic Chunking |
| **Vector DB** | PGVector (PostgreSQL), Qdrant |
| **Storage** | MinIO / S3 (boto3) |
| **Message Queue** | Kafka |
| **Cache** | Redis |
| **Database** | PostgreSQL (auth, chat), MongoDB (image metadata) |
| **Auth** | JWT (HS256), bcrypt, Fernet encryption |

### 1.3 Data Flow

```
User → FE (React) → BE (FastAPI)
                         ├── Auth (JWT) → PostgreSQL
                         ├── Chat Agent (LangGraph) → RAG Plugin → PGVector/Qdrant
                         │     ├── Streaming SSE response
                         │     └── File Upload → S3 → RAG Indexing
                         ├── Auto Quotation → Kafka → Worker → Redis → Webhook
                         └── Image Processing → Kafka → Worker → S3/MongoDB
```

---

## 2. Trạng Thái Hiện Tại

### ✅ Đã Hoàn Thành

| Feature | Trạng Thái | Ghi Chú |
|---------|-----------|---------|
| JWT Authentication (login, register, me) | ✅ Done | bcrypt + HS256 |
| Account CRUD (list, update, delete, change password) | ✅ Done | Admin + self-service |
| OpenAI API Key management (encrypted) | ✅ Done | Fernet encryption per user |
| Chat Agent (LangGraph + GPT-4o-mini) | ✅ Done | Streaming SSE |
| Chat Threads (create, list, delete, messages) | ✅ Done | PostgreSQL + LangGraph checkpointer |
| File Upload to Thread (S3 + RAG indexing) | ✅ Done | Per-thread RAG collection |
| RAG Pipeline (index, query, delete) | ✅ Done | Semantic & standard chunking |
| Multiple Retriever Strategies | ✅ Done | 8+ retriever types |
| Frontend Chat UI (threads, streaming, markdown) | ✅ Done | React + MUI |
| Image Upload (S3) | ✅ Done | PostgreSQL metadata |
| Image OCR (Receipt/Invoice + DL) | ✅ Done | Kafka async processing |
| Image Blurring | ✅ Done | Sync + async mode |
| Dashboard | ✅ Done | Account stats |
| Frontend Auth Flow | ✅ Done | Protected routes, token refresh |
| RAG Package (monorepo) | ✅ Done | 6 modular packages |
| MCP Server & Tools | ✅ Done | Tool registry, exporters |
| Alembic Migrations | ✅ Done | Database schema management |

### 🔄 Đang Triển Khai / Chưa Hoàn Thiện

| Feature | Trạng Thái | Ghi Chú |
|---------|-----------|---------|
| Movies Recommendation App | 🔄 Commented out | Routers disabled trong `main.py` |
| MCP Integration vào Chat Agent | 🔄 Partial | MCP packages có nhưng chưa wire vào agent |
| Ollama LLM support trong Chat | 🔄 Config only | `rag_config.yaml` có Ollama nhưng chat agent hardcode OpenAI |
| Thread rename/edit | ❌ Missing | Chỉ có create + delete |

---

## 3. Vấn Đề Cần Sửa (Bugs & Tech Debt)

### 🔴 Critical

| # | Vấn đề | File | Chi tiết |
|---|--------|------|---------|
| B1 | **API Key lộ trong YAML** | `rag_config.yaml:23,33` | OpenAI API key hardcode trong config file. Phải move sang `.env` |
| B2 | **Duplicate DB query** | `img_blurring/router.py:48,54` | `find_one()` được gọi 2 lần + `request_id` tạo 2 lần |
| B3 | **`rag_config.py` crash nếu thiếu env** | `rag_config.py:18` | `RAG_CONFIG_PATH` = None → crash khi open |

### 🟡 Important

| # | Vấn đề | File | Chi tiết |
|---|--------|------|---------|
| B4 | **Chat agent hardcode model** | `agent.py:262-263` | `gpt-4o-mini` hardcoded, không dùng config |
| B5 | **Thread message load khi `loading=True`** | `ChatbotApp.jsx:43` | `useEffect` dep trên `loading` gây re-fetch liên tục |
| B6 | **`SessionLocal()` leak potential** | `chat/router.py:150-157` | Tạo session mới trong stream generator nhưng error handling weak |
| B7 | **Commented-out scoped_arun** | `agent.py:272-289` | Code bị comment out, có thể gây file scope filtering không hoạt động |
| B8 | **Producer tạo mỗi request** | `img_ocr/router.py:75,156` | Kafka producer tạo mới mỗi request thay vì reuse |

### 🟢 Minor / Code Quality

| # | Vấn đề | File | Chi tiết |
|---|--------|------|---------|
| B9 | **Missing error handling** | `rag_config.py:18` | Không catch `FileNotFoundError` |
| B10 | **`datetime.utcnow()` deprecated** | `webhook/router.py:34` | Nên dùng `datetime.now(UTC)` |
| B11 | **Debug print statements** | `rag_plugin.py:473,489,492` | `print("DEBUG: ...")` cần remove |
| B12 | **`UserSettings` model unused** | `auth/models.py:22-29` | Duplicate với `Account.openai_api_key` |
| B13 | **README.md trống** | `README.md` | Chỉ có `# rag` |

---

## 4. Feature Roadmap

### Phase 1: 🛠️ Stabilization & Security (Ưu tiên cao)
> **Mục tiêu:** Sửa bugs critical, bảo mật, code quality

- [x] **SEC-1:** Move API keys từ `rag_config.yaml` sang `.env`
- [x] **SEC-2:** Thêm rate limiting cho API endpoints
- [x] **SEC-3:** Thêm input validation chặt hơn (file size limit, content type check)
- [x] **BUG-1:** Fix duplicate DB query trong image blurring
- [x] **BUG-2:** Fix `rag_config.py` crash khi thiếu env var
- [x] **BUG-3:** Fix chat agent model hardcode → dùng config
- [x] **BUG-4:** Fix `useEffect` dependency trong ChatbotApp
- [x] **BUG-5:** Clean up commented code, debug prints
- [x] **QUAL-1:** Thêm `.env.example` cho developers
- [x] **QUAL-2:** Viết `README.md` đầy đủ (setup, architecture, API docs)
- [x] **QUAL-3:** Thêm Dockerfile + docker-compose cho local development

### Phase 2: 🚀 Feature Enhancement (Core Features)
> **Mục tiêu:** Nâng cấp trải nghiệm chatbot và RAG

- [x] **CHAT-1:** Thread rename / edit title
- [x] **CHAT-2:** Search trong thread messages
- [x] **CHAT-3:** Hiển thị RAG source citations trong chat response
- [x] **CHAT-4:** Hỗ trợ multi-model selection (GPT-4o, GPT-4o-mini, Ollama models)
- [x] **CHAT-5:** Chat history export (JSON/Markdown)
- [x] **CHAT-6:** Typing indicator và message timestamps trong UI
- [x] **RAG-1:** File preview/download trong thread
- [x] **RAG-2:** Xóa file khỏi thread (+ delete vectors)
- [x] **RAG-3:** Hiển thị indexing progress/status real-time
- [x] **RAG-4:** Support thêm file types: images (OCR → text), audio (whisper)
- [x] **RAG-5:** Batch file upload (multiple files cùng lúc)
- [x] **FE-1:** Dark mode toggle
- [x] **FE-2:** Responsive mobile layout
- [x] **FE-3:** Toast notifications system
- [x] **FE-4:** Loading skeletons cho better UX

### Phase 3: 🧠 Advanced AI Features
> **Mục tiêu:** Nâng cao khả năng AI

- [x] **AI-1:** MCP Tools integration vào Chat Agent (file I/O, web search) ✅ `@antigravity`
- [x] **AI-2:** Multi-agent workflow (planner → executor → reviewer) ✅ `@antigravity`
- [x] **AI-3:** Conversation memory summarization (tóm tắt hội thoại dài) ✅ `@antigravity`
- [x] **AI-4:** RAG evaluation pipeline (precision, recall, faithfulness) ✅ `@antigravity`
- [x] **AI-5:** Custom system prompts per thread ✅ `@antigravity`
- [x] **AI-6:** Function calling với custom tools ✅ `@antigravity`
- [x] **AI-7:** Vision support (analyze uploaded images) ✅ `@antigravity`
- [x] **AI-8:** Streaming with tool use visibility (show "Searching documents..." steps) ✅ `@antigravity`

### Phase 4: 👥 Multi-tenancy & Admin
> **Mục tiêu:** Platform cho nhiều users/teams

- [x] **ADMIN-1:** Admin dashboard (user management, usage stats) ✅ `@antigravity`
- [x] **ADMIN-2:** Usage tracking & billing (token count, API calls) ✅ `@antigravity`
- [x] **ADMIN-3:** Role-based access control (RBAC) ✅ `@antigravity`
- [x] **ADMIN-4:** Shared knowledge bases across users/teams ✅ `@antigravity`
- [x] **ADMIN-5:** API key usage analytics ✅ `@antigravity`
- [x] **ADMIN-6:** Audit logs ✅ `@antigravity`

### Phase 5: 🏗️ Infrastructure & DevOps
> **Mục tiêu:** Production-ready deployment

- [x] **INFRA-1:** Docker Compose cho full stack (BE + FE + PG + Redis + MinIO + Kafka) ✅ `@antigravity`
- [x] **INFRA-2:** CI/CD pipeline (GitHub Actions) ✅ `@antigravity`
- [x] **INFRA-3:** Health check endpoints cho tất cả services ✅ `@antigravity`
- [x] **INFRA-4:** Centralized logging (ELK/Loki) ✅ `@antigravity`
- [x] **INFRA-5:** Monitoring & alerting (Prometheus + Grafana) ✅ `@antigravity`
- [x] **INFRA-6:** Auto-scaling configuration ✅ `@antigravity`
- [x] **INFRA-7:** Database backup strategy ✅ `@antigravity`
- [x] **INFRA-8:** API documentation (Swagger/ReDoc customization) ✅ `@antigravity`

---

## 5. Chi Tiết Từng Phase

### Phase 1 — Chi tiết tasks

#### SEC-1: Move API keys sang .env
```
Files cần sửa:
  - BE/rag_config.yaml      → Remove hardcoded keys, dùng placeholder
  - BE/rag_config.py         → Inject env vars vào config sau khi load YAML
  - .env.example             → [NEW] Template cho env vars
  
Steps:
  1. Tạo .env.example với tất cả required env vars
  2. Sửa rag_config.yaml → dùng placeholder "YOUR_OPENAI_KEY" 
  3. Sửa rag_config.py → override YAML values từ env vars
  4. Update .gitignore → thêm .env
```

#### BUG-3: Fix chat agent model hardcode
```
File: BE/services/chatbot_app/chat/agent.py (line 262-266)

Current:
  model = ChatOpenAI(model="gpt-4o-mini", temperature=0.7, api_key=api_key)

Target:
  llm_config = self.config or llm_utils_rag_config.get("llm", {})
  model_name = llm_config.get("openai", {}).get("model", "gpt-4o-mini")
  temperature = llm_config.get("openai", {}).get("temperature", 0.7)
  model = ChatOpenAI(model=model_name, temperature=temperature, api_key=api_key)
```

#### CHAT-1: Thread rename
```
Backend:
  - BE/services/chatbot_app/chat/router.py → thêm PATCH /threads/{thread_id}
  - BE/services/chatbot_app/chat/thread_manager.py → thêm rename_thread()
  - BE/services/chatbot_app/chat/schemas.py → thêm UpdateThreadRequest

Frontend:
  - FE/src/pages/ChatbotApp.jsx → thêm edit icon + inline edit cho thread title
```

---

### Phase 2 — Chi tiết tasks chính

#### CHAT-3: RAG Source Citations
```
Backend changes:
  - agent.py → Modify _call_model() để include retrieved doc metadata trong response
  - Thêm citation format: [Source: filename.pdf, Page: 3]
  
Frontend changes:
  - ChatbotApp.jsx → Parse citations trong markdown và render as expandable cards
```

#### RAG-2: Xóa file khỏi thread
```
Backend:
  - chat/router.py → thêm DELETE /threads/{thread_id}/files/{file_id}
  - Xóa vectors từ PGVector/Qdrant (dùng rag_plugin._delete_vectors)
  - Xóa file từ S3
  - Xóa record từ ThreadFile table

Frontend:
  - ChatbotApp.jsx → thêm delete button cho mỗi file chip
```

#### RAG-3: Hiển thị indexing progress real-time [DONE]
```
Backend:
  - chat/models.py → Update ThreadFile model: add `indexing_status` (pending, indexing, completed, failed)
  - alembic → Tạo migration script
  - chat/router.py → Move `chat_agent.index_file()` vào FastAPI `BackgroundTasks`
Frontend:
  - ChatbotApp.jsx → File upload xong hiện status "Đang xử lý". Polling `/threads/{thread_id}/files` mỗi 3s để update UI progress
```

#### RAG-4: Support file types (Images, Audio) [DONE]
```
Backend:
  - chat/router.py → Cập nhật `ALLOWED_FILE_TYPES` (thêm mp3, wav, v.v.)
  - Tích hợp GPT-4o Vision cho Image OCR / Description extraction
  - Tích hợp OpenAI Whisper API cho Audio Transcription trước khi RAG indexing
```

---

### Phase 3 — Chi tiết tasks chính

#### AI-1: MCP Tools integration
```
Backend:
  - Sử dụng package `llm-utils-mcp` và `llm-utils-mcp-io`
  - chat/agent.py → Initialize MCPServer, load tools (file I/O, web search)
  - Bind MCP tools vào StateGraph của chat agent
Frontend:
  - ChatbotApp.jsx → Hiển thị tool call steps trong quá trình streaming (AI-8)
```

---

## 6. Backlog / Ý Tưởng Tương Lai

| Idea | Priority | Description |
|------|----------|-------------|
| **Movies Recommendation App** | Low | Đã có code base (commented out), cần hoàn thiện |
| **Voice Chat** | Medium | WebSocket + Whisper STT + TTS |
| **Plugin Marketplace** | Low | MCP-based plugin system cho third-party tools |
| **Knowledge Graph** | Medium | Neo4j/NetworkX cho entity relationship extraction |
| **Fine-tuning Pipeline** | Low | Custom model fine-tuning trên uploaded documents |
| **Collaborative Editing** | Low | Multiple users cùng edit documents trong thread |
| **API Gateway** | Medium | Kong/Traefik cho rate limiting, auth, routing |
| **WebSocket Chat** | Medium | Replace SSE với WebSocket cho bi-directional streaming |
| **Prompt Templates** | Medium | Pre-built prompt templates cho different use cases |
| **Data Pipeline** | Low | Scheduled RAG re-indexing, document sync |

---

## 📌 Priority Matrix

```
                    High Impact
                       │
    ┌──────────────────┼──────────────────┐
    │  SEC-1, BUG-1-5  │  CHAT-1~6        │
    │  QUAL-1~3        │  RAG-1~3         │
    │  (Do First)      │  (Plan & Do)     │
    │                  │                  │
Low ├──────────────────┼──────────────────┤ High
Effort │  B9-B13          │  AI-1~8          │ Effort
    │  FE-1~4          │  ADMIN-1~6       │
    │  (Quick Wins)    │  (Strategic)     │
    │                  │                  │
    └──────────────────┼──────────────────┘
                       │
                    Low Impact
```

---

## ✏️ Ghi Chú Phát Triển

- **Coding Convention:** PEP 8 (Python), ESLint (JS/JSX)
- **Branch Strategy:** `main` → `develop` → `feature/*`
- **Commit Message:** Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`)
- **Test Framework:** pytest (BE), Vitest (FE) — *chưa có tests*
- **API Versioning:** Chưa áp dụng — nên thêm `/api/v1/` prefix

---

> 💡 **Next Step:** Hoàn thành các task còn lại của **Phase 2** (RAG-3, RAG-4) và chuẩn bị kiến trúc cho **Phase 3** (AI-1: MCP Tools Integration).
