# CHAT-4: Multi-Model Selection

| Field | Value |
|-------|-------|
| **ID** | CHAT-4 |
| **Phase** | 2 |
| **Priority** | 🟡 Important |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Cho phép user chọn model LLM (GPT-4o, GPT-4o-mini, Ollama) cho mỗi thread hoặc mỗi message.

## Files
| Action | File |
|--------|------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/agent.py` | Nhận model param, tạo LLM dynamic |
| ✏️ MODIFY | `BE/services/chatbot_app/chat/schemas.py` | Thêm `model` field vào ChatRequest |
| ✏️ MODIFY | `BE/services/chatbot_app/chat/router.py` | Pass model param |
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Model selector dropdown |

## Acceptance Criteria
- [ ] User chọn model từ dropdown
- [ ] API nhận model parameter
- [ ] Support: gpt-4o-mini, gpt-4o, ollama models
- [ ] Model hiển thị trong chat header
