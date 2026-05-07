# CHAT-1: Thread Rename / Edit Title

| Field | Value |
|-------|-------|
| **ID** | CHAT-1 |
| **Phase** | 2 — Feature Enhancement |
| **Priority** | 🟡 Important |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Cho phép user đổi tên thread. Hiện chỉ có create + delete, không có edit.

## Files
| Action | File | Chi tiết |
|--------|------|---------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/router.py` | Thêm `PATCH /chatbot/threads/{thread_id}` |
| ✏️ MODIFY | `BE/services/chatbot_app/chat/thread_manager.py` | Thêm `rename_thread()` |
| ✏️ MODIFY | `BE/services/chatbot_app/chat/schemas.py` | Thêm `UpdateThreadRequest` |
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Thêm inline edit cho thread title |

## Acceptance Criteria
- [ ] API `PATCH /chatbot/threads/{id}` cập nhật title
- [ ] Chỉ owner mới rename được
- [ ] FE: double-click hoặc edit icon → inline edit
- [ ] Title update real-time trong sidebar
