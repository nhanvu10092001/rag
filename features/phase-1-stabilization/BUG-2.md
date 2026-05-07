# BUG-2: Fix rag_config.py Crash Khi Thiếu Env Var

| Field | Value |
|-------|-------|
| **ID** | BUG-2 |
| **Phase** | 1 — Stabilization & Security |
| **Priority** | 🔴 Critical |
| **Status** | ✅ DONE |
| **Created** | 2026-05-07 |
| **Completed** | 2026-05-07 |

---

## Mô Tả

`BE/rag_config.py` đọc `RAG_CONFIG_PATH = os.getenv("RAG_CONFIG")` nhưng không kiểm tra `None`. Khi env var `RAG_CONFIG` chưa được set → `open(None)` → crash `TypeError`.

Ngoài ra, không có `FileNotFoundError` handling nếu file path không tồn tại.

---

## Files Cần Sửa

| Action | File | Chi tiết |
|--------|------|---------|
| ✏️ MODIFY | `BE/rag_config.py` | Thêm null check, fallback, error handling |

---

## Chi Tiết Thay Đổi

### `BE/rag_config.py`

```python
# BEFORE
RAG_CONFIG_PATH = os.getenv("RAG_CONFIG")

def load_rag_config() -> dict:
    with open(RAG_CONFIG_PATH, "r") as f:
        config = yaml.safe_load(f)
    print(f"✓ Loaded RAG config from {RAG_CONFIG_PATH}")
    return config

llm_utils_rag_config = load_rag_config()

# AFTER
RAG_CONFIG_PATH = os.getenv("RAG_CONFIG")

def load_rag_config() -> dict:
    """Load RAG configuration from YAML file (RAG_CONFIG env var) or fall back to defaults."""
    config_path = RAG_CONFIG_PATH
    
    if not config_path:
        # Fallback to default path relative to this file
        config_path = os.path.join(os.path.dirname(__file__), "rag_config.yaml")
        logger.warning(f"RAG_CONFIG env var not set, using default: {config_path}")
    
    if not os.path.exists(config_path):
        logger.error(f"RAG config file not found: {config_path}")
        raise FileNotFoundError(f"RAG config file not found: {config_path}")
    
    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
        logger.info(f"✓ Loaded RAG config from {config_path}")
        return config
    except yaml.YAMLError as e:
        logger.error(f"Invalid YAML in RAG config: {e}")
        raise ValueError(f"Invalid YAML in RAG config: {e}")

try:
    llm_utils_rag_config = load_rag_config()
except Exception as e:
    logger.error(f"Failed to load RAG config: {e}")
    llm_utils_rag_config = {}
```

---

## Acceptance Criteria

- [ ] App không crash khi `RAG_CONFIG` env var chưa set
- [ ] Có fallback path mặc định
- [ ] Có error message rõ ràng khi file không tồn tại
- [ ] Có handling cho YAML syntax error
- [ ] Dùng logger thay vì `print()`
