# RAG-3: Indexing Progress Real-time

| Field | Value |
|-------|-------|
| **ID** | RAG-3 |
| **Phase** | 2 |
| **Priority** | 🟢 Minor |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Hiển thị progress khi indexing file (uploading → chunking → embedding → done).

## Files
| Action | File |
|--------|------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/router.py` | SSE progress events |
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Progress bar UI |

## Acceptance Criteria
- [ ] Progress updates via SSE
- [ ] Hiện chunk count real-time
- [ ] Error state khi indexing fail
