# RAG-2: Xóa File Khỏi Thread

| Field | Value |
|-------|-------|
| **ID** | RAG-2 |
| **Phase** | 2 |
| **Priority** | 🟡 Important |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Xóa file đã upload khỏi thread: xóa vectors từ vector DB, xóa file từ S3, xóa record DB.

## Files
| Action | File |
|--------|------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/router.py` | `DELETE /threads/{id}/files/{file_id}` |
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Delete button trên file chip |

## Acceptance Criteria
- [ ] Xóa vectors từ PGVector/Qdrant
- [ ] Xóa file từ S3
- [ ] Xóa ThreadFile record
- [ ] FE update file list real-time
