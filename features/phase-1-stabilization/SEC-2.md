# SEC-2: Rate Limiting cho API

| Field | Value |
|-------|-------|
| **ID** | SEC-2 |
| **Phase** | 1 — Stabilization & Security |
| **Priority** | 🟡 Important |
| **Status** | 🔄 IN PROGRESS |
| **Created** | 2026-05-07 |
| **Completed** | — |

---

## Mô Tả

Hiện tại API không có rate limiting, dễ bị abuse (brute force login, spam chat requests, DDoS). Cần thêm rate limiting middleware.

---

## Files Cần Sửa

| Action | File | Chi tiết |
|--------|------|---------|
| 🆕 NEW | `BE/middleware/rate_limit.py` | Rate limiting middleware |
| ✏️ MODIFY | `BE/main.py` | Thêm middleware vào app |
| ✏️ MODIFY | `BE/requirements.txt` | Thêm `slowapi` |

---

## Chi Tiết Thay Đổi

### Option A: Dùng `slowapi` (recommended)

```python
# BE/middleware/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

# Các rate limit rules:
# - /auth/login: 5 requests/minute (chống brute force)
# - /auth/register: 3 requests/minute
# - /chatbot/chat/stream: 20 requests/minute per user
# - /chatbot/threads/{thread_id}/files: 10 requests/minute (upload limit)
# - General: 60 requests/minute
```

### `BE/main.py`
```python
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from middleware.rate_limit import limiter

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

---

## Acceptance Criteria

- [ ] Login endpoint giới hạn 5 req/min per IP
- [ ] Chat stream giới hạn 20 req/min per user
- [ ] File upload giới hạn 10 req/min per user
- [ ] Rate limit exceeded trả về HTTP 429
- [ ] Có custom error message cho rate limit
