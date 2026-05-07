# BUG-4: Fix useEffect Dependency trong ChatbotApp

| Field | Value |
|-------|-------|
| **ID** | BUG-4 |
| **Phase** | 1 — Stabilization & Security |
| **Priority** | 🟡 Important |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

---

## Mô Tả

Trong `FE/src/pages/ChatbotApp.jsx` (line 41-51), `useEffect` có `loading` trong dependency array. Khi `loading` thay đổi (true → false sau khi gửi tin nhắn), nó trigger `loadMessages()` lại → gây re-fetch không cần thiết và potential flickering.

---

## Files Cần Sửa

| Action | File | Chi tiết |
|--------|------|---------|
| ✏️ MODIFY | `FE/src/pages/ChatbotApp.jsx` | Sửa useEffect dependency |

---

## Chi Tiết Thay Đổi

### `FE/src/pages/ChatbotApp.jsx` (line 41-51)

```jsx
// BEFORE — loading trong deps gây re-fetch liên tục
useEffect(() => {
    if (activeThreadId) {
      if (!loading) {
        loadMessages(activeThreadId);
        loadThreadFiles(activeThreadId);
      }
    } else {
      setMessages([]);
      setThreadFiles([]);
    }
  }, [activeThreadId, loading]);  // <-- loading gây issue

// AFTER — chỉ load khi switch thread
useEffect(() => {
    if (activeThreadId) {
      loadMessages(activeThreadId);
      loadThreadFiles(activeThreadId);
    } else {
      setMessages([]);
      setThreadFiles([]);
    }
  }, [activeThreadId]);  // <-- remove loading dependency
```

---

## Acceptance Criteria

- [ ] Switch thread → load messages 1 lần duy nhất
- [ ] Gửi tin nhắn → không re-fetch toàn bộ messages
- [ ] Streaming response vẫn hiển thị bình thường
- [ ] Thread files vẫn load đúng khi switch
