# SEC-1: Move API Keys sang .env

| Field | Value |
|-------|-------|
| **ID** | SEC-1 |
| **Phase** | 1 — Stabilization & Security |
| **Priority** | 🔴 Critical |
| **Status** | ✅ DONE |
| **Created** | 2026-05-07 |
| **Completed** | 2026-05-07 |

---

## Mô Tả

OpenAI API key đang bị hardcode trực tiếp trong `BE/rag_config.yaml` (line 23, 33). Đây là lỗ hổng bảo mật nghiêm trọng vì file YAML được commit vào Git.

**Cần di chuyển tất cả sensitive values sang environment variables (`.env`).**

---

## Files Cần Sửa

| Action | File | Chi tiết |
|--------|------|---------|
| ✏️ MODIFY | `BE/rag_config.yaml` | Xóa hardcoded API keys, thay bằng placeholder `${OPENAI_API_KEY}` |
| ✏️ MODIFY | `BE/rag_config.py` | Thêm logic inject env vars vào config sau khi load YAML |
| 🆕 NEW | `BE/.env.example` | Template chứa tất cả required env vars |
| ✏️ MODIFY | `.gitignore` | Đảm bảo `.env` đã được ignore |

---

## Chi Tiết Thay Đổi

### 1. `BE/rag_config.yaml`
```yaml
# BEFORE (line 23)
openai_api_key: ""

# AFTER
openai_api_key: "${OPENAI_API_KEY}"  # Loaded from .env
```

### 2. `BE/rag_config.py`
```python
# BEFORE
def load_rag_config() -> dict:
    with open(RAG_CONFIG_PATH, "r") as f:
        config = yaml.safe_load(f)
    return config

# AFTER
def load_rag_config() -> dict:
    with open(RAG_CONFIG_PATH, "r") as f:
        config = yaml.safe_load(f)
    
    # Inject env vars into config
    openai_key = os.getenv("OPENAI_API_KEY", "")
    if config.get("llm", {}).get("openai"):
        config["llm"]["openai"]["openai_api_key"] = openai_key
    if config.get("embeddings", {}).get("openai"):
        config["embeddings"]["openai"]["openai_api_key"] = openai_key
    
    return config
```

### 3. `BE/.env.example`
```env
# OpenAI
OPENAI_API_KEY=sk-proj-your-key-here

# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/

# RAG Config
RAG_CONFIG=./rag_config.yaml

# PGVector
PGVECTOR_HOST=localhost
PGVECTOR_PORT=5432
```

---

## Acceptance Criteria

- [x] Không có API key nào trong YAML file
- [x] `.env.example` chứa tất cả required variables
- [x] `.env` đã được thêm vào `.gitignore`
- [x] App vẫn hoạt động bình thường sau thay đổi
- [ ] `git log` không còn chứa plaintext API key (cần `git filter-branch` nếu đã push)

---

## Notes

> ⚠️ **WARNING**: API key đã bị commit vào Git history. Sau khi fix, cần:
> 1. Revoke key cũ trên OpenAI dashboard
> 2. Tạo key mới
> 3. Cân nhắc dùng `git filter-branch` hoặc `BFG Repo-Cleaner` để xóa khỏi history
