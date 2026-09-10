# Database runtime validation — 2026-09-09

Checkpoint: `6d0449cb39c9d37a4d4b327fcdf471417f22bbfc` (Auth/RBAC), Event/Audit `3783428`.

## Kết quả: PASS trên PostgreSQL thật, database disposable

Lượt đầu bị chặn do môi trường Docker/PostgreSQL chưa khả dụng. Lượt tiếp tục xác nhận container blister-postgres running, port 5432 kết nối được, PostgreSQL 18.6. Log relation missing ngày 2026-09-07 là lịch sử, không dùng làm bằng chứng lỗi hiện tại.

## Bảo vệ database chính

- Database chính: `blister_ai`. Mọi truy vấn kiểm tra dùng transaction read-only, xác nhận transaction_read_only=on.
- Bốn bảng legacy trong public: alarm_history 565 dòng; machine_data 8515; production_data 101; vision_result 103. Chưa có blister.migrations.
- Đối chiếu trước/sau bằng fingerprint toàn bộ row JSON (hash từng dòng, sắp xếp hash), số dòng, columns/defaults, constraints, indexes và migration ledger: **trùng khớp**.
- Không chạy migration hoặc INSERT/UPDATE/DELETE/TRUNCATE/DROP vào database chính. Không đổi .env, không in password/secret.
- CREATE DATABASE chạy qua maintenance database postgres. Tất cả migration và smoke DML/DDL sau đó được giới hạn vào database riêng; wrapper kiểm tra tên database trên mỗi connection.
- Ghi đè BLISTER_DB_NAME chỉ trong từng tiến trình Python validation; không sửa cấu hình local.

## Database validation và migrations

Database được tạo mới từ template0, UTF-8: `blister_ai_validation_20260909_d95efdf5`. Giữ lại để review, chưa xóa.

| Migration | Kết quả |
| --- | --- |
| 001_runtime.sql | PASS |
| 002_machine_runs.sql | PASS |
| 003_product_events.sql | PASS |
| 004_alarm_lifecycle.sql | PASS |
| 005_event_audit.sql | PASS |
| 006_auth.sql | PASS |

Chạy bằng database.manage.migrate; checksum ledger khớp SHA256 của file. Chạy migrate lần hai PASS, không áp dụng lại migration.

Schema blister có 13 bảng, 20 FK, 38 indexes và 3 custom triggers đang enabled. Kiểm tra kiểu TIMESTAMPTZ, JSONB, các index/unique quan trọng: PASS.

Thử dữ liệu vi phạm trong transaction riêng rồi rollback: FK sample, sample sequence unique, active alarm unique, username unique, role CHECK, metadata JSONB CHECK, product trigger guard, event UPDATE/DELETE/TRUNCATE bị chặn: PASS. Các lỗi PostgreSQL dự kiến 23503/23505/23514/P0001 xác nhận ràng buộc hoạt động; không phải lỗi runtime ngoài dự kiến.

## Runtime smoke với database thật

- Collection SIMULATION → STOP → RUN → hai product/vision result OK và NG → STOP kết thúc machine run → đóng collection.
- Retry frame không tạo product trùng hoặc chạy vision lần hai. Snapshot Total=2, OK=1, NG=1, pending=0; product liên kết đúng machine run.
- Alarm true liên tục chỉ raise một instance; Manager ACK giữ actor/thời điểm ban đầu khi retry và không CLEAR. Bằng chứng alarm=false mới clear; instance đã ACK chuyển CLOSED.
- Kiểm tra lịch sử raise/clear, machine lifecycle và event/audit: PASS.

## Auth/API smoke với database thật

Gọi ứng dụng ASGI trực tiếp trong tiến trình, không mở HTTP server/browser. Repository/auth thực sự dùng PostgreSQL validation, không mock DB. Tạo hai user validation với password ngẫu nhiên chỉ tồn tại trong bộ nhớ; không đưa password/token vào báo cáo. Session đã logout/revoke.

- Chưa login: snapshot 401.
- Observer/Manager login, /me và monitoring: 200.
- Observer ACK: 403. Manager ACK: 200; actor giả trong request bị bỏ qua, audit lấy principal thật. Retry không tạo audit ACK thứ hai.
- Observer không thấy AUTH events; Manager thấy login/logout audit.
- Logout rồi /me và snapshot: 401; không còn session active.
- GET snapshot, machine-status, analytics/all, production-summary, vision-summary, vision-result, machine-data, runs, machine-runs, events, alarms/active, alarms/history, alarm-history, latest-alarm, health: PASS với hai role.

## Kiểm thử cuối

- Python unittest discover: **88 PASS / 0 FAIL / 0 ERROR**.
- JavaScript node --test: **13 PASS / 0 FAIL**.
- node --check dashboard/dashboard.js: **PASS**.
- python -m pip check: **PASS**, không broken requirements.
- git diff --check: **PASS**.
- Không phát hiện lỗi SQL/runtime PostgreSQL ngoài các rejection chủ động kiểm tra. Không cần sửa SQL, implementation hay regression tests.
- Chỉ cập nhật báo cáo này, PROJECT_CONTEXT.md và Documentation/FIX_PROGRESS.md; không commit, không đổi dependency, không làm frontend.

## Giới hạn và bước tiếp theo

Đủ bằng chứng qua gate database để bắt đầu SCADA frontend simulation-first. Đây chưa phải nghiệm thu máy thật hoặc triển khai production.

Chưa kiểm chứng migration/backfill dữ liệu legacy trên bản sao database chính, concurrency/load, HTTP qua server/browser/TLS/LAN, hoặc PLC/VisionPro thật. Smoke dùng Vision Simulator và dữ liệu SIMULATION; không gọi PLC, VisionPro, Ollama hoặc email. Kết nối mạng phục vụ validation chỉ là PostgreSQL local; external HTTP bị chặn trong smoke.

Database chính vẫn là schema legacy, chưa được migration. Không chạy backend mới với kỳ vọng schema mới đã tồn tại trên database chính; việc chuyển đổi dữ liệu chính cần một bước riêng được duyệt. Database validation còn giữ dữ liệu mô phỏng/user thử để review.
