# CHAT-3: RAG Source Citations

| Field | Value |
|-------|-------|
| **ID** | CHAT-3 |
| **Phase** | 2 |
| **Priority** | 🟡 Important |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Khi chatbot trả lời dựa trên RAG documents, hiển thị source citations (filename, page).

## Files
| Action | File |
|--------|------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/agent.py` | Include doc metadata trong response |
| ✏️ MODIFY | `BE/services/chatbot_app/chat/schemas.py` | Thêm citations field vào StreamChunk |
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Render citation cards dưới message |

## Acceptance Criteria
- [ ] Citations chứa filename + snippet
- [ ] FE render expandable citation cards
- [ ] Chỉ hiện citations khi dùng RAG tool
