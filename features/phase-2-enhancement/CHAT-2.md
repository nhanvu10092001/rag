# CHAT-2: Search Trong Thread Messages

| Field | Value |
|-------|-------|
| **ID** | CHAT-2 |
| **Phase** | 2 |
| **Priority** | 🟢 Minor |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Tìm kiếm text trong messages của thread hiện tại.

## Files
| Action | File |
|--------|------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/router.py` | Thêm `GET /threads/{id}/messages/search?q=` |
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Thêm search bar + highlight results |

## Acceptance Criteria
- [ ] Search API trả về messages matching query
- [ ] FE highlight text matches
- [ ] Click result → scroll to message
