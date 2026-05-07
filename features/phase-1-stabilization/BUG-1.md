# BUG-1: Fix Duplicate DB Query trong Image Blurring

| Field | Value |
|-------|-------|
| **ID** | BUG-1 |
| **Phase** | 1 — Stabilization & Security |
| **Priority** | 🔴 Critical |
| **Status** | ✅ DONE |
| **Created** | 2026-05-07 |
| **Completed** | 2026-05-07 |

---

## Mô Tả

Trong `BE/services/image_app/img_blurring/router.py`, function `send_image_for_processing()` gọi `find_one()` **2 lần** (line 48 và 54) và tạo `request_id` **2 lần** (line 53 và 58). Đây là bug do copy-paste.

---

## Files Cần Sửa

| Action | File | Chi tiết |
|--------|------|---------|
| ✏️ MODIFY | `BE/services/image_app/img_blurring/router.py` | Xóa duplicate code (line 48-53) |

---

## Chi Tiết Thay Đổi

### `BE/services/image_app/img_blurring/router.py`

```python
# BEFORE (line 47-58) — CÓ DUPLICATE
image_metadata = await db[IMG_API_DB_UPLOAD_COLLECTION_NAME].find_one(
    {"image_id": img_blur_inp.image_id}
)
logger.info("Blurring Image ID: %s", img_blur_inp.image_id)
# Generate a unique request ID from image ID and time
request_id = f"{str(uuid4())}-{time.time()}"
image_metadata = await db[IMG_API_DB_UPLOAD_COLLECTION_NAME].find_one(   # <-- DUPLICATE
    {"image_id": img_blur_inp.image_id}
)
# Generate a unique request ID from image ID and time
request_id = f"{str(uuid4())}-{time.time()}"                             # <-- DUPLICATE

# AFTER — XÓA DUPLICATE
image_metadata = await db[IMG_API_DB_UPLOAD_COLLECTION_NAME].find_one(
    {"image_id": img_blur_inp.image_id}
)
logger.info("Blurring Image ID: %s", img_blur_inp.image_id)
request_id = f"{str(uuid4())}-{time.time()}"
```

---

## Acceptance Criteria

- [ ] `find_one()` chỉ gọi 1 lần
- [ ] `request_id` chỉ tạo 1 lần
- [ ] Image blurring endpoint vẫn hoạt động bình thường
