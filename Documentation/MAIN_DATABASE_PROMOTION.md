# Promote MAIN database — 2026-09-10

Trạng thái: **PROMOTION COMPLETE — Migration/verify/simulation/Auth PASS**. Các mục chờ tương tác bên dưới là lịch sử.

## Inspect và backup

Docker API đã hoạt động nhưng container blister-postgres lúc inspect báo Exited (255). Đã khởi động lại đúng container có sẵn bằng docker start, không thay cấu hình hoặc khởi động container khác.

MAIN theo cấu hình và current_database(): blister_ai. Trước migration chỉ có schema public với 4 bảng legacy, chưa blister.migrations; không conflict schema blister.

Backup PostgreSQL custom format:
- Path: `D:\Blister_AI_System\Database_Backup\blister_ai_pre_scada_20260910_084135+0700.dump`
- Timestamp: 2026-09-10T08:41:35.302286+07:00
- Size: 246830 bytes.
- SHA256: `8f6b8dd0438e5680a964b4bdf5281235d278faad777799f54e9b23693a84adcc`.
- pg_dump exit 0, header PGDMP, pg_restore --list exit 0; có TABLE DATA cho cả bốn bảng legacy. Chưa thử restore backup vào database khác.
- File .dump được Git ignore, không staged. Không in password/secret.

## Bảo toàn legacy và migration

Fingerprint trước/sau backup, sau migration và sau smoke khớp. Fingerprint bao gồm row hashes/số dòng, columns/defaults, constraints, indexes và user triggers của public. Không DROP/TRUNCATE/DELETE legacy; không copy lịch sử cũ thành dữ liệu runtime giả.

| Legacy table | Trước | Sau |
| --- | ---: | ---: |
| public.alarm_history | 565 | 565 |
| public.machine_data | 8515 | 8515 |
| public.production_data | 101 | 101 |
| public.vision_result | 103 | 103 |

Chạy database.manage.migrate() chuẩn trong transaction trên MAIN, sau xác minh backup và target. **001_runtime.sql, 002_machine_runs.sql, 003_product_events.sql, 004_alarm_lifecycle.sql, 005_event_audit.sql, 006_auth.sql: PASS**. Ledger đủ 6 file và SHA256 khớp; không sửa SQL hoặc migration history.

## Schema mới

Schema blister đủ 13 bảng: migrations, runs, samples, machine_runs, product_events, products, active_alarms, alarm_events, alarm_instances, events, event_connection_state, users, auth_sessions.

Catalog kiểm tra: 20 FK, 38 indexes, 3 custom triggers enabled; kiểu TIMESTAMPTZ/JSONB và các unique indexes quan trọng khớp. Hai FK products_same_collection/products_trigger_identity giữ NOT VALID đúng migration 003, vẫn kiểm tra ghi mới; không tự ALTER VALIDATE trong phase này. Không lặp destructive negative tests trên MAIN; trigger/FK rejection đã được kiểm chứng trong disposable validation trước đó.

## Simulation smoke trên MAIN

Collection ID: `48b47b95-50ee-453f-a59c-b76a53a1b3bb`; flow riêng main-promotion-smoke-20260910 để không takeover gateway flow thường.

Normalized frames được tạo có kiểm soát qua repository/gateway process_frame và SimulatedVision:
STOP → RUN → OK → NG → OK → STOP, sau đó đóng collection.

- 6 samples; 1 machine run ENDED; 3 products, Total=3 / OK=2 / NG=1 / pending=0.
- 5 events gồm collection start/end, machine start/end và kết nối ban đầu.
- Collection, machine run, vision payload và events xác nhận SIMULATION. Samples kế thừa source qua collection theo contract hiện có.
- Không chủ động tạo alarm trong smoke này. Không gọi PLC/VisionPro thật hoặc AI/email.
- Giữ nguyên dữ liệu smoke để phát triển history; không dọn sau chạy. Không coi dữ liệu kết thúc collection là live.

## Auth và cấu hình

MAIN có 0 users; chưa chạy login/Auth smoke và không tự tạo password. Người dùng chạy PowerShell tại D:\Blister_AI_System:

```powershell
.\venv\Scripts\python.exe -B -m database.users create --username hieukay --role MANAGER
```

CLI nhập mật khẩu ẩn hai lần, 12–128 ký tự. Không đưa password vào command hoặc chat. Sau bootstrap cần tiếp tục kiểm chứng login/logout trên MAIN.

.env hash trước/sau khớp; backend/gateway tiếp tục dùng blister_ai, không override sang validation. Database blister_ai_validation_20260909_d95efdf5 vẫn tồn tại, không xóa.

## Kiểm thử, phạm vi và bàn giao

Không chạy lại offline tests theo yêu cầu. Kết quả đã PASS từ lượt trước: 88 Python / 0 FAIL / 0 ERROR, 13 JS / 0 FAIL; syntax JS và pip check PASS. git diff --check kiểm tra lại cho thay đổi tài liệu: PASS.

Không sửa source/config/SQL/dependency và không commit. Cập nhật PROJECT_CONTEXT.md, Documentation/FIX_PROGRESS.md, báo cáo này; giữ tài liệu validation từ lượt trước. Helper/fingerprint receipt trong .runtime được ignore, backup .dump được ignore.

MAIN đã có schema runtime để lưu development SIMULATION và REAL theo source. Legacy được giữ riêng trong public, không backfill vào blister. Còn bootstrap và Auth smoke trước khi chốt toàn phase; chưa frontend, chưa nghiệm thu thiết bị thật/concurrency/load/browser/TLS.

## Auth MAIN sau bootstrap — 2026-09-10: chưa hoàn tất

READ-ONLY xác nhận current_database()=blister_ai, hieukay/MANAGER và observer/OBSERVER đều active. Bootstrap đã hoàn tất. Hai user chưa có last_login_at; không session active/AUTH audit. Port backend 8000 chưa listening.

GET /auth/me, /snapshot, /events, /alarms/active qua ASGI thật không cookie trả 401 PASS. Không mock auth/DB hoặc tạo session bỏ qua password. Active alarm count=0; Manager ACK/actor/no-CLEAR chưa có điều kiện thử.

Login hai role, /me authenticated, monitoring, Observer 403 và logout/revoke còn chờ đăng nhập thật. Không coi user tồn tại là login PASS.

Không đọc/in password/hash/token, không đổi account/password, không migration/reset/xóa history, không sửa runtime code. Không chạy lại bộ offline đã PASS.

Helper ignored .runtime/main_auth_smoke.py đã kiểm tra cú pháp, chưa chạy. Helper dùng ASGI/DB MAIN thật, getpass nhập ẩn trực tiếp terminal, không lưu credential/token; report chỉ chứa kết quả tại .runtime/main_auth_smoke_result.json. Mỗi session do helper tạo sẽ logout rồi kiểm tra lại cookie cũ trả 401. Observer ACK thử 403 dù chưa có alarm; Manager ACK chỉ chọn active SIMULATION chưa ACK, không tạo alarm.

Người dùng chạy PowerShell tại D:Blister_AI_System:

    .envScriptspython.exe -B .runtimemain_auth_smoke.py

Mật khẩu nhập tại terminal local, không cung cấp qua chat. Sau khi chạy, đọc report đã lọc secret để chốt; chưa frontend.

## Chốt phase database

Đã đọc report local sau khi người dùng chạy smoke: database blister_ai, auth_smoke PASS; cả hai user login/me/monitoring/logout_revoke PASS; Observer ack_forbidden PASS và unauthenticated_401 PASS. Không có eligible active alarm nên Manager ACK actor/no-CLEAR NOT_RUN; người dùng xác nhận không blocker. Không thay runtime/credential. Đủ điều kiện bắt đầu Frontend 1; chưa nghiệm thu máy thật/browser/TLS.
