# SEC-3: Input Validation (File Size, Content Type)

| Field | Value |
|-------|-------|
| **ID** | SEC-3 |
| **Phase** | 1 — Stabilization & Security |
| **Priority** | 🟡 Important |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

---

## Mô Tả

Cần thêm validation chặt hơn cho file upload: giới hạn file size, kiểm tra content type thực sự (không chỉ dựa vào MIME type header), và validate input message length.

---

## Files Cần Sửa

| Action | File | Chi tiết |
|--------|------|---------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/router.py` | Thêm file size limit, message length limit |
| ✏️ MODIFY | `BE/services/image_app/img_upload/router.py` | Thêm file size limit |
| ✏️ MODIFY | `BE/services/chatbot_app/chat/schemas.py` | Thêm validators cho ChatRequest |
| 🆕 NEW | `BE/middleware/validators.py` | Shared validation utilities |

---

## Chi Tiết Thay Đổi

### Validation Rules

| Item | Limit | Endpoint |
|------|-------|----------|
| Chat message length | Max 10,000 chars | `/chatbot/chat/stream` |
| Thread title length | Max 200 chars | `/chatbot/threads` |
| File upload size (chatbot) | Max 50MB | `/chatbot/threads/{id}/files` |
| File upload size (image) | Max 20MB | `/io/upload_file` |
| Filename length | Max 255 chars | All upload endpoints |

### `BE/services/chatbot_app/chat/schemas.py`
```python
from pydantic import BaseModel, Field, validator

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=10000)
    thread_id: Optional[str] = None

    @validator('message')
    def message_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty or whitespace only')
        return v.strip()
```

### File size check
```python
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

file_bytes = await file.read()
if len(file_bytes) > MAX_FILE_SIZE:
    raise HTTPException(status_code=413, detail=f"File size exceeds {MAX_FILE_SIZE // (1024*1024)}MB limit")
```

---

## Acceptance Criteria

- [ ] File > 50MB bị reject với HTTP 413
- [ ] Message > 10,000 chars bị reject
- [ ] Empty message bị reject
- [ ] Filename > 255 chars bị reject
- [ ] Content-type validation bằng magic bytes (không chỉ header)
