# RAG-1: File Preview/Download trong Thread

| Field | Value |
|-------|-------|
| **ID** | RAG-1 |
| **Phase** | 2 |
| **Priority** | 🟡 Important |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Preview và download files đã upload vào thread.

## Files
| Action | File |
|--------|------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/router.py` | `GET /threads/{id}/files/{file_id}/download` |
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Preview modal + download button |

## Acceptance Criteria
- [ ] Download file từ S3 qua presigned URL
- [ ] Preview PDF/text inline
- [ ] Download button cho mỗi file
