# QUAL-3: Dockerfile + Docker Compose

| Field | Value |
|-------|-------|
| **ID** | QUAL-3 |
| **Phase** | 1 |
| **Priority** | 🟢 Minor |
| **Status** | ⬜ TODO |
| **Created** | 2026-05-07 |
| **Completed** | — |

## Mô Tả
Tạo Dockerfile cho BE và FE, docker-compose cho local development (BE + FE + PostgreSQL + Redis + MinIO).

## Files
| Action | File |
|--------|------|
| 🆕 NEW | `BE/Dockerfile` |
| 🆕 NEW | `FE/Dockerfile` |
| 🆕 NEW | `docker-compose.yml` |

## Acceptance Criteria
- [ ] `docker-compose up` chạy được full stack
- [ ] Hot reload cho development
- [ ] Volume persist cho database
