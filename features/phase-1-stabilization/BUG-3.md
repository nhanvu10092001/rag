# BUG-3: Fix Chat Agent Model Hardcode

| Field | Value |
|-------|-------|
| **ID** | BUG-3 |
| **Phase** | 1 — Stabilization & Security |
| **Priority** | 🟡 Important |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

---

## Mô Tả

Chat agent hardcode `gpt-4o-mini` ở line 262-266 trong `agent.py`, bỏ qua configuration trong `rag_config.yaml`. User không thể thay đổi model mà không sửa code.

---

## Files Cần Sửa

| Action | File | Chi tiết |
|--------|------|---------|
| ✏️ MODIFY | `BE/services/chatbot_app/chat/agent.py` | Đọc model từ config thay vì hardcode |

---

## Chi Tiết Thay Đổi

### `BE/services/chatbot_app/chat/agent.py` (line 261-266)

```python
# BEFORE
model = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.7,
    api_key=api_key,
)

# AFTER
llm_config = llm_utils_rag_config.get("llm", {})
provider = llm_config.get("provider", "openai")
openai_config = llm_config.get("openai", {})

model = ChatOpenAI(
    model=openai_config.get("model", "gpt-4o-mini"),
    temperature=openai_config.get("temperature", 0.7),
    api_key=api_key,
)
```

---

## Acceptance Criteria

- [ ] Model name đọc từ `rag_config.yaml` → `llm.openai.model`
- [ ] Temperature đọc từ config
- [ ] Có fallback values nếu config thiếu
- [ ] Thay đổi config → model thay đổi (không cần sửa code)
