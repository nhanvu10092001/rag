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

## 5. Chi Tiết Các Phase Đã Hoàn Thành

<details>
<summary><b>Phase 1 — Stabilization & Security</b> (Click để xem chi tiết)</summary>

#### SEC-1: Move API keys sang .env
```
Files cần sửa:
  - BE/rag_config.yaml      → Remove hardcoded keys, dùng placeholder
  - BE/rag_config.py         → Inject env vars vào config sau khi load YAML
  - .env.example             → [NEW] Template cho env vars
```

#### BUG-3: Fix chat agent model hardcode
```
File: BE/services/chatbot_app/chat/agent.py
Target: Dùng llm_utils_rag_config thay vì hardcode model name
```

#### CHAT-1: Thread rename
```
Backend: PATCH /threads/{thread_id}, thread_manager.rename_thread()
Frontend: Edit icon + inline edit cho thread title
```
</details>

<details>
<summary><b>Phase 2 — Feature Enhancement</b> (Click để xem chi tiết)</summary>

#### CHAT-3: RAG Source Citations
```
Backend: Include retrieved doc metadata trong response
Frontend: Parse citations và render as expandable cards
```

#### RAG-2: Xóa file khỏi thread
```
Backend: DELETE /threads/{thread_id}/files/{file_id} → xóa vectors + S3 + DB
Frontend: Delete button cho mỗi file chip
```

#### RAG-3: Indexing progress real-time
```
Backend: ThreadFile.indexing_status + BackgroundTasks
Frontend: Polling /threads/{thread_id}/files mỗi 3s
```

#### RAG-4: Support Images & Audio
```
Backend: GPT-4o Vision cho Image OCR, Whisper cho Audio Transcription
```
</details>

<details>
<summary><b>Phase 3 — Advanced AI</b> (Click để xem chi tiết)</summary>

#### AI-1: MCP Tools integration
```
Backend: llm-utils-mcp + llm-utils-mcp-io → bind vào StateGraph
Frontend: Tool call steps trong streaming
```

#### AI-2: Multi-agent workflow
```
Coordinator → Planner → Executor → Reviewer (SubagentRegistry)
```
</details>

---

## 6. Feature Roadmap — Phases Mới

### Phase 6: 🗣️ Real-time & Communication
> **Mục tiêu:** Nâng cấp giao tiếp real-time, hỗ trợ voice, và cải thiện UX chat

- [x] **RT-1:** WebSocket Chat — thay thế SSE bằng WebSocket cho bi-directional streaming ✅ `@antigravity`
- [ ] **RT-2:** Voice Chat — tích hợp Whisper STT + TTS (OpenAI / browser SpeechSynthesis)
- [x] **RT-3:** Typing indicator real-time — WebSocket-based "AI is typing..." với cancel support ✅ `@antigravity`
- [x] **RT-4:** Notification system — in-app + browser push notifications cho async tasks hoàn thành ✅ `@antigravity`
- [x] **RT-5:** Chat reactions & feedback — 👍👎 rating cho mỗi AI response (dùng cho RLHF data) ✅ `@antigravity`
- [x] **RT-6:** Thread sharing — chia sẻ thread read-only qua shareable link (public/team/private) ✅ `@antigravity`
- [ ] **RT-7:** Real-time collaboration — nhiều users cùng chat trong 1 shared thread

### Phase 7: 🧩 Intelligence & Extensibility
> **Mục tiêu:** Nâng cao trí tuệ AI, mở rộng khả năng tùy biến

- [x] **INT-1:** Prompt Templates Library — pre-built prompts cho coding, writing, analysis, translation ✅ `@antigravity`
- [x] **INT-2:** Chat Personas / Agents — pre-configured AI personalities (Code Expert, Data Analyst, Writer) ✅ `@antigravity`
- [x] **INT-3:** Knowledge Graph — Neo4j integration, entity extraction, relationship visualization ✅ `@antigravity`
- [x] **INT-4:** Chat branching / forking — fork conversation tại bất kỳ message nào, tạo "what-if" branches ✅ `@antigravity`
- [x] **INT-5:** Document comparison — so sánh 2+ documents bằng RAG, highlight khác biệt ✅ `@antigravity`
- [x] **INT-6:** Agentic RAG — agent tự quyết định retrieval strategy dựa trên query complexity ✅ `@antigravity`
- [x] **INT-7:** Plugin system — MCP-based extensible plugin architecture cho third-party tools ✅ `@antigravity`
- [x] **INT-8:** Multi-modal RAG — kết hợp text + image embeddings trong cùng vector store ✅ `@antigravity`
- [x] **INT-9:** Scheduled re-indexing — cron job tự động re-index documents khi source thay đổi ✅ `@antigravity`
- [x] **INT-10:** RAG Analytics Dashboard — visualize retrieval quality, chunk distribution, query patterns ✅ `@antigravity`

### Phase 8: 🌐 Enterprise & Scale
> **Mục tiêu:** Enterprise-grade features, scalability, và production hardening

- [ ] **ENT-1:** OAuth / SSO — Google, GitHub, Microsoft login + SAML/OIDC
- [x] **ENT-2:** API Gateway — Kong/Traefik cho centralized rate limiting, auth, routing ✅ `@antigravity`
- [x] **ENT-3:** API versioning — migrate tất cả endpoints sang `/api/v1/` prefix ✅ `@antigravity`
- [x] **ENT-4:** Multi-workspace isolation — mỗi organization có workspace riêng biệt (data isolation) ✅ `@antigravity`
- [ ] **ENT-5:** Test suite — pytest (BE) + Vitest (FE) với coverage ≥ 80%
- [ ] **ENT-6:** SDK / Client library — Python + TypeScript SDK cho  API
- [x] **ENT-7:** Webhook outgoing — gửi events (indexing done, new message) đến external services ✅ `@antigravity`
- [x] **ENT-8:** Data export & compliance — GDPR export, data retention policies, account deletion cascade ✅ `@antigravity`
- [ ] **ENT-9:** Horizontal scaling — Kubernetes manifests, message queue partitioning, read replicas

---

## 7. Chi Tiết Các Phase Mới

### Phase 6 — Chi tiết tasks chính

#### RT-1: WebSocket Chat
```
Mục tiêu: Thay SSE (EventSource) bằng WebSocket cho bi-directional, lower latency

Backend:
  - BE/services/chatbot_app/chat/ws_router.py → [NEW] WebSocket endpoint /chatbot/ws/{thread_id}
  - Reuse chat_agent.stream_chat() nhưng push qua WS thay vì SSE
  - Hỗ trợ client gửi "cancel" signal mid-stream
  - Connection pool management + heartbeat ping/pong

Frontend:
  - FE/src/hooks/useWebSocket.js → [NEW] Custom hook quản lý WS connection
  - FE/src/pages/ChatbotApp.jsx → Migrate từ EventSource sang WebSocket
  - Fallback về SSE nếu WS không available

Dependencies: Không cần thêm package BE (FastAPI built-in WebSocket)
```

#### RT-2: Voice Chat
```
Mục tiêu: Nói chuyện với AI bằng giọng nói, nhận phản hồi audio

Backend:
  - BE/services/chatbot_app/chat/voice_router.py → [NEW]
    - POST /chatbot/voice/transcribe → Whisper STT (audio → text)
    - POST /chatbot/voice/synthesize → TTS (text → audio)
  - Tích hợp OpenAI Whisper API hoặc local whisper.cpp
  - Tích hợp OpenAI TTS hoặc browser SpeechSynthesis API

Frontend:
  - FE/src/components/VoiceInput.jsx → [NEW] Microphone button + audio recording
  - FE/src/components/AudioPlayer.jsx → [NEW] Play TTS response
  - MediaRecorder API cho browser recording
  - Visual waveform indicator khi đang nói

Flow: User nói → Record audio → POST /voice/transcribe → text → Chat Agent → response text → TTS → Play audio
```

#### RT-5: Chat reactions & feedback
```
Mục tiêu: Thu thập feedback cho mỗi AI response (dùng cho model improvement)

Backend:
  - BE/services/chatbot_app/chat/models.py → Add MessageFeedback model
  - BE/services/chatbot_app/chat/router.py → POST /messages/{id}/feedback
  - Lưu: user_id, message_id, rating (1-5), feedback_text, timestamp
  - Export endpoint cho training data

Frontend:
  - FE/src/pages/ChatbotApp.jsx → 👍👎 buttons dưới mỗi AI message
  - Optional: text feedback modal khi click 👎

Database:
  - alembic migration cho message_feedback table
```

---

### Phase 7 — Chi tiết tasks chính

#### INT-1: Prompt Templates Library
```
Mục tiêu: Kho prompt templates sẵn có cho nhiều use cases

Backend:
  - BE/models/prompt_template.py → [NEW] PromptTemplate model (name, category, content, is_public, author_id)
  - BE/services/template_service.py → [NEW] CRUD + search
  - BE/services/chatbot_app/chat/router.py → GET /chatbot/templates, POST /chatbot/templates

Categories:
  - 💻 Coding: Code review, Debug, Explain, Refactor
  - ✍️ Writing: Email, Report, Proposal, Blog post
  - 📊 Analysis: Data analysis, Summarize, Compare
  - 🌐 Translation: Translate, Localize
  - 🎓 Education: Explain like I'm 5, Quiz generator, Flashcards
  - 🏢 Business: Meeting notes, Action items, SWOT analysis

Frontend:
  - FE/src/components/TemplateLibrary.jsx → [NEW] Browsable template gallery
  - Click template → auto-fill system prompt hoặc insert vào chat input
```

#### INT-3: Knowledge Graph
```
Mục tiêu: Trích xuất entities và relationships từ documents, visualize graph

Backend:
  - RAG_package/packages/llm-utils-rag/src/llm_utils_rag/services/kg_service.py → [NEW]
  - Dùng LLM để extract (entity, relationship, entity) triples từ chunks
  - Store trong Neo4j hoặc NetworkX (in-memory cho MVP)
  - API: GET /chatbot/threads/{id}/knowledge-graph

Frontend:
  - FE/src/components/KnowledgeGraph.jsx → [NEW] Interactive graph visualization (D3.js / react-force-graph)
  - Node = entity, Edge = relationship
  - Click node → show related chunks

Integration với RAG:
  - Agent có thể query KG để tìm related entities trước khi vector search
  - Hybrid retrieval: KG + Vector Store
```

#### INT-6: Agentic RAG
```
Mục tiêu: Agent tự chọn retrieval strategy dựa trên query complexity

Backend:
  - BE/services/chatbot_app/chat/tools/adaptive_rag_tool.py → [NEW]
  - Flow:
    1. Classify query: simple lookup | multi-hop | comparative | analytical
    2. Simple → vector_store_retriever (k=3)
    3. Multi-hop → multi_query_retriever + ensemble
    4. Comparative → parallel retrieval across multiple files
    5. Analytical → HyDE + contextual_compression + reranking
  - Self-reflection: kiểm tra retrieved docs có relevant không, retry với strategy khác nếu cần

RAG_package:
  - llm_utils_rag/services/adaptive_retrieval.py → [NEW] Strategy selector
  - Config: rag_config.yaml → thêm section `adaptive_retrieval`
```

#### INT-10: RAG Analytics Dashboard
```
Mục tiêu: Dashboard visualize RAG pipeline performance

Backend:
  - BE/services/rag_analytics.py → [NEW] Aggregate metrics từ MetricsCollector
  - Endpoints:
    - GET /admin/rag/stats → indexing/query counts, avg latency, error rates
    - GET /admin/rag/chunks → chunk distribution per collection
    - GET /admin/rag/queries → recent queries with scores, latency

Frontend:
  - FE/src/pages/AdminDashboard.jsx → Tab mới "RAG Analytics"
  - Charts: query latency over time, chunks per document, retrieval score distribution
  - Dùng Recharts hoặc Chart.js
```

---

### Phase 8 — Chi tiết tasks chính

#### ENT-1: OAuth / SSO
```
Mục tiêu: Đăng nhập qua Google, GitHub, Microsoft

Backend:
  - BE/auth/oauth_router.py → [NEW] OAuth2 callback endpoints
  - BE/auth/oauth_service.py → [NEW] Provider-specific logic
  - Dùng authlib hoặc python-social-auth
  - Providers: Google, GitHub, Microsoft (OIDC)
  - Link OAuth account với existing local account

Frontend:
  - FE/src/pages/SignIn.jsx → thêm "Continue with Google/GitHub/Microsoft" buttons
  - OAuth redirect flow

Database:
  - alembic migration: oauth_accounts table (provider, provider_user_id, user_id)
```

#### ENT-3: API Versioning
```
Mục tiêu: Migrate sang /api/v1/ prefix, hỗ trợ backward compatibility

Backend:
  - BE/main.py → Tạo versioned router group
  - Tất cả routers: /auth → /api/v1/auth, /chatbot → /api/v1/chatbot, etc.
  - Giữ old endpoints nhưng redirect (301) hoặc deprecation warning header
  - API version header: X-API-Version

Frontend:
  - FE/src/api/authApi.js → Update base URL to /api/v1/
```

#### ENT-6: Test Suite
```
Mục tiêu: Coverage ≥ 80% cho cả BE và FE

Backend (pytest):
  - tests/test_auth.py → Auth endpoints (register, login, API keys)
  - tests/test_chat.py → Chat endpoints (threads, messages, streaming)
  - tests/test_rag.py → RAG pipeline (indexing, querying, deletion)
  - tests/test_admin.py → Admin endpoints
  - tests/conftest.py → Test fixtures (test DB, mock S3, mock Kafka)
  - Coverage: pytest-cov

Frontend (Vitest):
  - src/__tests__/ChatbotApp.test.jsx
  - src/__tests__/AuthContext.test.jsx
  - src/__tests__/api.test.js
  - Coverage: @vitest/coverage-v8

CI:
  - .github/workflows/test.yml → Run tests on PR
```

---

## 8. Backlog / Ý Tưởng Tương Lai

| Idea | Priority | Description |
|------|----------|-------------|
| **Movies Recommendation App** | Low | Đã có code base (commented out), cần hoàn thiện |
| **Code Interpreter** | Medium | Sandboxed Python/JS execution trong chat (giống ChatGPT Code Interpreter) |
| **Video Processing** | Low | Upload video → extract frames → Vision analysis → RAG indexing |
| **Deeplink / Embed Widget** | Medium | Embeddable chat widget cho external websites (`<script>` tag) |
| **Mobile App** | Medium | React Native app cho iOS/Android |
| **PDF Annotation** | Low | Highlight + annotate PDFs trực tiếp trong thread, sync với RAG chunks |
| **A/B Testing Models** | Low | So sánh response quality giữa 2 models cho cùng query |
| **Conversation Templates** | Low | Pre-defined multi-turn conversation flows (guided chat) |
| **Self-hosted LLM Manager** | Medium | UI quản lý Ollama models: pull, delete, monitor VRAM usage |
| **RAG Playground** | Medium | Interactive UI test retrieval strategies, xem chunks, tune parameters |

---

## 📌 Priority Matrix (Updated)

```
                      High Impact
                         │
    ┌────────────────────┼────────────────────┐
    │                    │                    │
    │  RT-1 (WebSocket)  │  INT-1 (Templates) │
    │  RT-5 (Feedback)   │  INT-6 (AgenticRAG)│
    │  ENT-3 (API ver)   │  ENT-1 (OAuth)     │
    │  ENT-6 (Tests)     │  INT-3 (KG)        │
    │                    │                    │
    │  (Do First)        │  (Plan & Do)       │
    │                    │                    │
Low ├────────────────────┼────────────────────┤ High
Effort│                    │                    │ Effort
    │  RT-3 (Typing)     │  RT-2 (Voice)      │
    │  RT-4 (Notif)      │  INT-7 (Plugins)   │
    │  RT-6 (Sharing)    │  INT-8 (Multimodal)│
    │  INT-10 (RAG Dash) │  ENT-4 (Workspace) │
    │                    │  ENT-5 (Fine-tune) │
    │  (Quick Wins)      │  (Strategic)       │
    │                    │                    │
    └────────────────────┼────────────────────┘
                         │
                      Low Impact
```

---

## ✏️ Ghi Chú Phát Triển

- **Coding Convention:** PEP 8 (Python), ESLint (JS/JSX)
- **Branch Strategy:** `main` → `develop` → `feature/*`
- **Commit Message:** Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`)
- **Test Framework:** pytest (BE), Vitest (FE) — *chưa có tests, ưu tiên ENT-6*
- **API Versioning:** Chưa áp dụng — ưu tiên ENT-3 trong Phase 8

---

> 💡 **Next Step:** Bắt đầu **Phase 6** với **RT-1 (WebSocket Chat)** và **RT-5 (Chat Feedback)** — hai task có impact cao nhất và effort vừa phải. Song song triển khai **INT-1 (Prompt Templates)** từ Phase 7 vì không có dependency.
