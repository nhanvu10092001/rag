# QUAL-1: Tạo .env.example

| Field | Value |
|-------|-------|
| **ID** | QUAL-1 |
| **Phase** | 1 |
| **Priority** | 🟡 Important |
| **Status** | ✅ DONE |
| **Created** | 2026-05-07 |
| **Completed** | 2026-05-07 |

## Mô Tả
Tạo file `.env.example` chứa tất cả environment variables cần thiết để chạy project, giúp developer mới setup nhanh.

## Files
| Action | File |
|--------|------|
| 🆕 NEW | `BE/.env.example` |
| ✏️ MODIFY | `.gitignore` — đảm bảo `.env` được ignore |

## Acceptance Criteria
- [ ] `.env.example` liệt kê đầy đủ env vars từ `const.py`
- [ ] Có comment mô tả từng section
- [ ] `.env` trong `.gitignore`
