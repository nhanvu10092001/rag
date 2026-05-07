# BUG-5: Clean Up Commented Code & Debug Prints

| Field | Value |
|-------|-------|
| **ID** | BUG-5 |
| **Phase** | 1 — Stabilization & Security |
| **Priority** | 🟢 Minor |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

---

## Mô Tả

Nhiều file chứa commented-out code và `print("DEBUG: ...")` cần cleanup.

---

## Files Cần Sửa

| Action | File | Chi tiết |
|--------|------|---------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/agent.py` | Xóa commented scoped_arun (line 272-289) |
| ✏️ MODIFY | `BE/main.py` | Clean up commented movie routes |
| ✏️ MODIFY | `RAG_package/.../rag_plugin.py` | Xóa `print("DEBUG: ...")` |
| ✏️ MODIFY | `BE/rag_config.py` | `print()` → `logger.info()` |
| ✏️ MODIFY | `BE/services/chatbot_app/webhook/router.py` | `datetime.utcnow()` → `datetime.now(timezone.utc)` |

---

## Acceptance Criteria

- [ ] Không còn `print("DEBUG: ...")` trong production code
- [ ] Không còn commented-out code blocks > 5 lines
- [ ] `datetime.utcnow()` replaced
- [ ] Tất cả logging dùng `logger`
