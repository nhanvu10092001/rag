# CHAT-5: Chat History Export

| Field | Value |
|-------|-------|
| **ID** | CHAT-5 |
| **Phase** | 2 |
| **Priority** | 🟢 Minor |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Export chat history dạng JSON hoặc Markdown.

## Files
| Action | File |
|--------|------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/router.py` | `GET /threads/{id}/export?format=md` |
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Export button |

## Acceptance Criteria
- [ ] Export markdown format
- [ ] Export JSON format
- [ ] Download file từ browser
