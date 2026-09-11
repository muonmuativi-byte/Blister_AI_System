# Phase 6 — Email Notification

Ngày: 2026-09-11. Baseline Phase 5: `6ba0f46`; working tree clean trước khi bắt đầu. Phase 6 chưa commit.

## Phạm vi và kiến trúc

Email là thông báo phụ trợ. Worker `notifications.worker` chạy ở process/terminal riêng, không được import hoặc khởi động bởi polling Gateway/FastAPI. Không sửa backend API, Auth, frontend, lifecycle repository hoặc database schema; không thêm dependency.

Worker dùng connection hiện có, mặc định MAIN `blister_ai`, bật `readonly=True, autocommit=True`. Chỉ SELECT từ `blister.alarm_events` JOIN `blister.alarm_instances`. Không ghi notification status vào MAIN. Session advisory lock riêng chỉ cho notification ngăn hai worker cùng đọc/gửi trên cùng database; không dùng lock điều khiển máy hoặc flow.

Trigger là transition `RAISED` của một alarm instance có severity được cấu hình. Mặc định chỉ `CRITICAL`; có thể bật thêm `WARNING`. Unique constraint hiện có `(alarm_instance_id,event)` là nguồn chống tạo trùng transition. ACK/CLEAR không gửi email. Chưa có use-case event khác cần email nên không email generic events/products/telemetry.

Email chỉ lấy system name, code, severity, description, source, raised time UTC, alarm instance ID và machine run nếu có. Không đưa raw payload, metadata, credential/session/token vào message. Source giữ SIMULATION/REAL, thiếu thành UNKNOWN; SIMULATION có nhãn ở subject/body. Đây là thông báo transition đã lưu, không khẳng định condition hiện tại còn active.

## Dedup và giới hạn giao nhận

- Khi khởi động worker lấy MAX(alarm_events.id), bỏ qua lịch sử đang có; không gửi lại active alarm cũ.
- Mỗi poll đọc tối đa 50 RAISED mới, thứ tự ID. Cursor được nâng trước lần gọi SMTP; cùng instance không gửi lặp mỗi poll. Severity bị bỏ qua cũng được consume.
- Mỗi alarm có đúng một lần thử SMTP theo policy. Lỗi, timeout, partial recipient refusal đều không retry. Message-ID ổn định theo instance giúp truy vết, không được coi là bảo đảm dedup phía mail server.
- Restart bỏ qua toàn bộ backlog, kể cả alarm chưa gửi/lỗi trước đó hoặc xuất hiện khi worker dừng. Không có persistent delivery ledger/outbox hoặc bảo đảm delivery. SMTP_ACCEPTED chỉ là SMTP server chấp nhận, không xác nhận inbox nhận được.
- Cursor theo sequence ID phù hợp producer tuần tự hiện tại. Nhiều producer/transaction đồng thời có thể commit lệch thứ tự ID và làm bỏ sót transition thấp hơn cursor; chưa bảo đảm completeness trong topology đó. Cần thiết kế delivery ledger/commit-safe feed riêng trước khi yêu cầu multi-producer delivery tin cậy. Không mở rộng schema trong phase này.
- Không retry có nghĩa không gửi bù khi internet phục hồi. Đây là policy ưu tiên tránh spam, không phải kênh safety hoặc thay thế alarm trên SCADA.

## Cấu hình môi trường

`.env.example` chỉ chứa placeholders; `.env` local không đổi và không nằm trong Git.

| Biến | Mặc định / ý nghĩa |
| --- | --- |
| BLISTER_EMAIL_ENABLED | false; phải bật rõ ràng để chạy SMTP |
| SMTP_HOST | trống; SMTP server |
| SMTP_PORT | 587; 1–65535 |
| SMTP_USERNAME / SMTP_PASSWORD | trống; cùng có hoặc cùng không có |
| SMTP_FROM | địa chỉ gửi, example.invalid chỉ là placeholder |
| SMTP_TO | địa chỉ nhận phân cách bằng dấu phẩy; 1–10 địa chỉ |
| SMTP_USE_TLS | true; STARTTLS với xác minh certificate |
| SMTP_USE_SSL | false; implicit TLS; không bật đồng thời STARTTLS |
| SMTP_TIMEOUT_SECONDS | 10; 1–30 giây cho thao tác socket |
| BLISTER_EMAIL_POLL_SECONDS | 2; 1–60 giây, chờ sau mỗi batch |
| BLISTER_EMAIL_SEVERITIES | CRITICAL; hoặc CRITICAL,WARNING |

TLS thông thường dùng port587, SMTP_USE_TLS=true, SMTP_USE_SSL=false. Implicit TLS thường dùng port465, SMTP_USE_TLS=false, SMTP_USE_SSL=true. Dùng đúng cấu hình nhà cung cấp. Plaintext chỉ cho loopback. Address hiện chỉ hỗ trợ ASCII, không CR/LF. Không nhập password trong chat; người vận hành cấu hình local.

Thiếu config: DISABLED khi chưa bật, UNAVAILABLE khi đã bật nhưng thiếu/sai config. Không in giá trị input nhạy cảm. `--check` chỉ kiểm tra config, không kết nối DB/SMTP, không chứng minh worker/provider đang hoạt động. Chưa có heartbeat worker nên không thêm trạng thái email dễ gây hiểu nhầm trên dashboard.

## Khởi động / smoke local

Trong terminal PowerShell riêng:

```powershell
cd D:\Blister_AI_System
.\venv\Scripts\python.exe -B -m notifications.worker --check
```

Sau khi cấu hình local và muốn gửi đúng một email kiểm tra có nhãn SIMULATION/TEST, chạy một lần:

```powershell
.\venv\Scripts\python.exe -B -m notifications.worker --test
```

Lệnh test không tạo alarm, account hoặc session database. SMTP_ACCEPTED không xác nhận inbox delivery. Sau đó khởi động worker giám sát alarm mới bằng:

```powershell
.\venv\Scripts\python.exe -B -m notifications.worker
```

Ctrl+C dừng worker. PostgreSQL cần đang hoạt động; lỗi kết nối/đọc DB làm worker dừng an toàn, exit2, không tự reconnect vô hạn. Khởi động lại thủ công sau khi xử lý nguyên nhân. Backend/Gateway không phụ thuộc process này. Không cần chạy FakePLC chỉ để thử SMTP test.

## Failure isolation

SMTP timeout/authentication/network/refusal được bắt trong worker, chỉ log mã kết quả an toàn, không log exception/server reply/body/config. Không rollback alarm, không đổi ACK/CLEAR, không crash Gateway/backend. Query dùng timeout connection/repository sẵn có. SMTP socket timeout không phải deadline tổng cứng cho cả phiên hoặc DNS; một batch có thể chậm, nhưng chỉ process email bị chậm. Không gọi SMTP trong realtime loop.

## Kiểm chứng

- Python: **113 PASS / 0 FAIL / 0 ERROR**, gồm 13 email tests mới.
- JavaScript: **53 PASS / 0 FAIL**; dashboard syntax, pip check và git diff --check PASS.
- Email tests hoàn toàn mock SMTP/DB, chặn real socket/psycopg2 connect. Kiểm tra new instance, repeat polls, second instance, skip history/restart, advisory exclusion, severity opt-in, batch cap, TLS/SSL, timeout/auth/network failures, partial refusal, redacted logs/config/message, CLI check/test.
- Lifecycle repository test với memory transaction: SMTP đang chờ vẫn đọc/ACK được alarm; timeout không rollback ACK hoặc CLEAR alarm. Các regression backend/Auth/alarm cũ vẫn PASS.
- Local `--check`: DISABLED / NOT_ENABLED. **Chưa gửi SMTP thật**; không yêu cầu password.
- Thử smoke query + advisory lock trên MAIN read-only: **BLOCKED tại connect, OperationalError, SQLSTATE null**. Chưa thực thi được SQL; không khẳng định query/lock đã PASS trên PostgreSQL thật. Không ghi MAIN, không migrate, không tạo test data/session, không chạy thiết bị.
- Không thay dependency/frontend nên không chạy lại browser layout. MAIN vẫn giữ cấu hình blister_ai; lần này chưa kết nối được để xác nhận current_database().

Bàn giao chưa commit. Cần cấu hình SMTP local nếu muốn thử email thật và xác minh worker query/lock khi PostgreSQL reachable. Không bắt đầu Final AI/E2E.
