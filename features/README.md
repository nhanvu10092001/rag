#  — Feature Tracking

> Mỗi feature được mô tả trong 1 file riêng biệt.  
> Khi thực hiện xong → cập nhật `Status` thành `✅ DONE` và ghi `Completed Date`.

## Trạng Thái Tổng Quan

| Icon | Trạng thái |
|------|-----------|
| ⬜ | `TODO` — Chưa bắt đầu |
| 🔄 | `IN PROGRESS` — Đang thực hiện |
| ✅ | `DONE` — Hoàn thành |
| ❌ | `CANCELLED` — Huỷ bỏ |

---

## Phase 1: Stabilization & Security

| # | Feature | File | Status |
|---|---------|------|--------|
| SEC-1 | Move API keys sang .env | [SEC-1.md](phase-1-stabilization/SEC-1.md) | ✅ DONE |
| SEC-2 | Rate limiting cho API | [SEC-2.md](phase-1-stabilization/SEC-2.md) | 🔄 IN PROGRESS |
| SEC-3 | Input validation (file size, content type) | [SEC-3.md](phase-1-stabilization/SEC-3.md) | ⬜ TODO |
| BUG-1 | Fix duplicate DB query trong image blurring | [BUG-1.md](phase-1-stabilization/BUG-1.md) | ✅ DONE |
| BUG-2 | Fix rag_config.py crash khi thiếu env | [BUG-2.md](phase-1-stabilization/BUG-2.md) | ✅ DONE |
| BUG-3 | Fix chat agent model hardcode | [BUG-3.md](phase-1-stabilization/BUG-3.md) | ⬜ TODO |
| BUG-4 | Fix useEffect dependency trong ChatbotApp | [BUG-4.md](phase-1-stabilization/BUG-4.md) | ⬜ TODO |
| BUG-5 | Clean up commented code & debug prints | [BUG-5.md](phase-1-stabilization/BUG-5.md) | ⬜ TODO |
| QUAL-1 | Tạo .env.example | [QUAL-1.md](phase-1-stabilization/QUAL-1.md) | ✅ DONE |
| QUAL-2 | Viết README.md đầy đủ | [QUAL-2.md](phase-1-stabilization/QUAL-2.md) | ⬜ TODO |
| QUAL-3 | Dockerfile + docker-compose | [QUAL-3.md](phase-1-stabilization/QUAL-3.md) | ⬜ TODO |

## Phase 2: Feature Enhancement

| # | Feature | File | Status |
|---|---------|------|--------|
| CHAT-1 | Thread rename / edit title | [CHAT-1.md](phase-2-enhancement/CHAT-1.md) | ⬜ TODO |
| CHAT-2 | Search trong thread messages | [CHAT-2.md](phase-2-enhancement/CHAT-2.md) | ⬜ TODO |
| CHAT-3 | RAG source citations | [CHAT-3.md](phase-2-enhancement/CHAT-3.md) | ⬜ TODO |
| CHAT-4 | Multi-model selection | [CHAT-4.md](phase-2-enhancement/CHAT-4.md) | ⬜ TODO |
| CHAT-5 | Chat history export | [CHAT-5.md](phase-2-enhancement/CHAT-5.md) | ⬜ TODO |
| CHAT-6 | Typing indicator & timestamps | [CHAT-6.md](phase-2-enhancement/CHAT-6.md) | ⬜ TODO |
| RAG-1 | File preview/download trong thread | [RAG-1.md](phase-2-enhancement/RAG-1.md) | ⬜ TODO |
| RAG-2 | Xóa file khỏi thread | [RAG-2.md](phase-2-enhancement/RAG-2.md) | ⬜ TODO |
| RAG-3 | Indexing progress real-time | [RAG-3.md](phase-2-enhancement/RAG-3.md) | ⬜ TODO |
| RAG-4 | Thêm file types (image OCR, audio) | [RAG-4.md](phase-2-enhancement/RAG-4.md) | ⬜ TODO |
| RAG-5 | Batch file upload | [RAG-5.md](phase-2-enhancement/RAG-5.md) | ⬜ TODO |
| FE-1 | Dark mode toggle | [FE-1.md](phase-2-enhancement/FE-1.md) | ⬜ TODO |
| FE-2 | Responsive mobile layout | [FE-2.md](phase-2-enhancement/FE-2.md) | ⬜ TODO |
| FE-3 | Toast notifications system | [FE-3.md](phase-2-enhancement/FE-3.md) | ⬜ TODO |
| FE-4 | Loading skeletons | [FE-4.md](phase-2-enhancement/FE-4.md) | ⬜ TODO |

## Phase 3: Advanced AI

| # | Feature | File | Status |
|---|---------|------|--------|
| AI-1 | MCP Tools integration | [AI-1.md](phase-3-ai/AI-1.md) | ⬜ TODO |
| AI-2 | Multi-agent workflow | [AI-2.md](phase-3-ai/AI-2.md) | ⬜ TODO |
| AI-3 | Conversation memory summarization | [AI-3.md](phase-3-ai/AI-3.md) | ⬜ TODO |
| AI-4 | RAG evaluation pipeline | [AI-4.md](phase-3-ai/AI-4.md) | ⬜ TODO |
| AI-5 | Custom system prompts per thread | [AI-5.md](phase-3-ai/AI-5.md) | ⬜ TODO |
| AI-6 | Function calling với custom tools | [AI-6.md](phase-3-ai/AI-6.md) | ⬜ TODO |
| AI-7 | Vision support | [AI-7.md](phase-3-ai/AI-7.md) | ⬜ TODO |
| AI-8 | Streaming tool use visibility | [AI-8.md](phase-3-ai/AI-8.md) | ⬜ TODO |

## Phase 4: Multi-tenancy & Admin

| # | Feature | File | Status |
|---|---------|------|--------|
| ADMIN-1 | Admin dashboard | [ADMIN-1.md](phase-4-admin/ADMIN-1.md) | ⬜ TODO |
| ADMIN-2 | Usage tracking & billing | [ADMIN-2.md](phase-4-admin/ADMIN-2.md) | ⬜ TODO |
| ADMIN-3 | RBAC (Role-based access) | [ADMIN-3.md](phase-4-admin/ADMIN-3.md) | ⬜ TODO |
| ADMIN-4 | Shared knowledge bases | [ADMIN-4.md](phase-4-admin/ADMIN-4.md) | ⬜ TODO |
| ADMIN-5 | API key usage analytics | [ADMIN-5.md](phase-4-admin/ADMIN-5.md) | ⬜ TODO |
| ADMIN-6 | Audit logs | [ADMIN-6.md](phase-4-admin/ADMIN-6.md) | ⬜ TODO |

## Phase 5: Infrastructure & DevOps

| # | Feature | File | Status |
|---|---------|------|--------|
| INFRA-1 | Docker Compose full stack | [INFRA-1.md](phase-5-infra/INFRA-1.md) | ⬜ TODO |
| INFRA-2 | CI/CD pipeline | [INFRA-2.md](phase-5-infra/INFRA-2.md) | ⬜ TODO |
| INFRA-3 | Health check endpoints | [INFRA-3.md](phase-5-infra/INFRA-3.md) | ⬜ TODO |
| INFRA-4 | Centralized logging | [INFRA-4.md](phase-5-infra/INFRA-4.md) | ⬜ TODO |
| INFRA-5 | Monitoring & alerting | [INFRA-5.md](phase-5-infra/INFRA-5.md) | ⬜ TODO |
| INFRA-6 | Auto-scaling | [INFRA-6.md](phase-5-infra/INFRA-6.md) | ⬜ TODO |
| INFRA-7 | Database backup | [INFRA-7.md](phase-5-infra/INFRA-7.md) | ⬜ TODO |
| INFRA-8 | API documentation | [INFRA-8.md](phase-5-infra/INFRA-8.md) | ⬜ TODO |
