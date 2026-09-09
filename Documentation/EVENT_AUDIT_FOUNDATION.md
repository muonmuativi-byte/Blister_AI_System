# Event / Audit foundation — 2026-09-09

Checkpoint trước phase: `4a27370df2f2b11c397f552ad3366f35f8d6bbdd` (`feat: add alarm lifecycle foundation`). Working tree clean trước khi làm. Event phase **chưa commit**, migration mới **chưa chạy**.

## Mô hình và ranh giới

`blister.events` là nhật ký nghiệp vụ append-only. Mỗi dòng có event_id UUID, timestamp (thời điểm sự kiện/quan sát), recorded_at (thời điểm DB ghi), event_type, category, source, message; nullable collection_run_id, machine_run_id, actor_id, actor_name; metadata JSONB mặc định object rỗng.

`timestamp` và `recorded_at` dùng TIMESTAMPTZ. Input mới bắt buộc có timezone, normalize UTC; API trả ISO 8601 có offset. Timestamp của START/END/kết nối là thời điểm sample được quan sát. INTERRUPTED dùng thời điểm hệ thống phát hiện/đánh dấu gián đoạn; metadata lưu last_confirmed_run_at, không biến thời điểm phát hiện thành STOP vật lý.

- Event là một sự thật/thao tác đã ghi, không có state ACK/CLEAR chung.
- `alarm_instances` và `alarm_events` vẫn là nguồn sự thật của alarm. Không copy RAISED/CLEARED hoặc instance sang events.
- `product_events` vẫn là trigger cấp ID vỉ; không copy mỗi vỉ/polling sang events.
- Vocabulary source: SIMULATION, REAL, SYSTEM. Producer FakePLC hiện tại kế thừa SIMULATION từ collection; chưa có producer PLC thật. Actor hệ thống để null, không dùng tên admin giả.
- Category: SYSTEM, MACHINE, VISION, ALARM, AUTH, REPORT. Registry ánh xạ event_type/category trong `core/events.py`; khai báo type tương lai không có nghĩa producer đã triển khai.

## Producer đã nối trong runtime code

| Event | Điểm phát sinh / ý nghĩa |
|---|---|
| GATEWAY_STARTED | create_run tạo collection mới; không chứng minh tất cả adapter đã kết nối |
| GATEWAY_STOPPED | finish_run đóng collection tường minh; không khẳng định máy vật lý STOP |
| MACHINE_RUN_STARTED | Logic hiện có xác nhận STOP→RUN và tạo machine_run |
| MACHINE_RUN_ENDED | Logic hiện có xác nhận RUN→STOP |
| MACHINE_RUN_INTERRUPTED | DATA_GAP, RESTART hoặc COLLECTION_ENDED khi còn phiên máy ACTIVE |
| DATA_SOURCE_CONNECTED / DISCONNECTED | Quan sát kết nối hợp lệ đầu tiên hoặc khác trạng thái quan sát trước đó |

Connection đầu tiên ghi metadata `initial_observation=true`, `previous_connected=null`; đó là khởi đầu quan sát, không giả định có lần mất/phục hồi trước đó. Các lần sau ghi previous_connected, previous_observed_at, sample_id, flow_id. Nếu có khoảng mất dữ liệu, timestamp chỉ là lúc thấy trạng thái mới, không phải thời điểm chính xác đường truyền đổi trạng thái.

Gateway takeover kết thúc collection cũ nhưng không ghi GATEWAY_STOPPED cho process cũ vì chưa quan sát được nó thực sự dừng. Nếu còn machine_run thì ghi INTERRUPTED/RESTART. Crash không được bắt hoặc DB unavailable có thể không có STOP event; chưa có watchdog. Startup hiện được gọi ở repository vì đó là transaction tạo collection, không thêm code ghi event rời rạc trong gateway loop.

VISION_CONNECTED/DISCONNECTED, ALARM_ACKNOWLEDGED, LOGIN_SUCCESS/FAILED, LOGOUT, REPORT_EXPORTED mới có vocabulary, **chưa có producer tự động**. Test REPORT/actor chỉ là fixture offline. Không thêm ACK API, Auth, email, export hay notification worker.

## Dedupe, transaction và immutable

- START/END/INTERRUPTED gắn UUID machine run. Gateway events gắn UUID collection. Connection events gắn UUID frame. ID event được suy ra ổn định từ event_type + identity.
- Không thêm event trên RUN→RUN hay connection không đổi. Retry cùng frame/collection đã có đi theo nhánh idempotent hiện hữu.
- Bảng nhỏ `event_connection_state` lưu source/flow, connected và quan sát cuối để chống lặp qua restart. Đây là trạng thái vận hành được cập nhật, **không phải history hoặc API live**. Sample stale/tương lai/timestamp lùi không được đổi trạng thái đó.
- Mỗi transition/event nằm trong transaction nghiệp vụ và cùng flow lock cũ. Nếu ghi event lỗi, sample/machine transition/event cùng rollback. Không tạo đường ghi DB thứ hai từ gateway.
- `record_event(cur=..., event_id=..., ...)` dùng INSERT ON CONFLICT DO NOTHING; cùng ID/cùng nội dung trả bản gốc, khác nội dung báo ValueError; không update event cũ hoặc recorded_at. Internal caller độc lập có thể bỏ cur để dùng transaction riêng. Khi retry phải giữ **cả ID và payload/timestamp**; bỏ event_id sinh UUID mới nên không tự chống lặp cho caller tùy ý.
- Migration có trigger chặn UPDATE/DELETE/TRUNCATE trên events. FK giữ machine run cùng collection; không FK vào users. Immutability này không chống được quản trị viên có quyền disable trigger/đổi schema; chưa phải kho audit chống can thiệp bằng mật mã.
- Không backfill event giả từ samples, alarm hoặc sản phẩm cũ. Sự kiện bắt đầu từ lúc schema/code mới được triển khai.

## Actor cho Auth sau này

Foundation nội bộ nhận `actor=EventActor(id=..., name=...)`; nullable cho hệ thống. Tầng Auth tương lai phải xác thực và phân quyền trước khi dựng actor. Kiểm tra schema/chuỗi không thay thế xác thực; không có HTTP POST events hoặc nhận username frontend làm principal.

Message giới hạn 1.000 ký tự, actor 200, metadata JSON tối đa 8 KiB qua model và từ chối số không hữu hạn. Producer phải chỉ chọn metadata cần thiết; không lưu credential, token, raw request hoặc nội dung nhạy cảm tùy ý. Khi nối producer Auth/audit nhạy cảm sau này cần bảo vệ cả GET /events; phase này chưa cung cấp phân quyền đọc.

## GET /events

Endpoint thực tế là `/events`, bám các API chưa version hóa hiện tại. `/api/v1/events` trong bản thiết kế là hướng tương lai.

Query params:
- `limit`: mặc định 50, từ 1 đến 200.
- `cursor`: token trang tiếp theo; bỏ ở trang đầu.
- `start`, `end`: timestamp có offset, lọc timestamp sự kiện với **hai biên bao gồm**. start > end bị từ chối.
- `category`, `event_type`, `source`: lọc chính xác.
- `collection_run_id`, `machine_run_id`: UUID; không có bản ghi phù hợp trả items rỗng.

Response: `{items: [...], next_cursor: string | null, limit: number}`. Item có đủ trường model/storage nêu trên. Không trả total_count hoặc tải toàn database.

Sắp xếp `timestamp DESC, event_id DESC`. Keyset cursor giữ timestamp + UUID cuối và dấu kiểm tra bộ lọc; nhiều event cùng timestamp không bị bỏ/lặp trong tập dữ liệu không đổi. Query chỉ đọc tối đa limit+1 dòng để xác định còn trang hay không. Giữ nguyên các bộ lọc khi dùng cursor; đổi limit được phép. Input/cursor sai trả HTTP 422 trước khi mở DB; DB unavailable vẫn qua handler 503 hiện hữu.

Cursor là vị trí đọc, không phải quyền truy cập hoặc chữ ký bảo mật. Các trang không cùng snapshot transaction: event đến muộn hoặc insert đồng thời có thể xuất hiện ở trang khác hoặc cần refresh từ đầu nếu vị trí mới nằm trước cursor đã đọc. Chưa có snapshot export/pagination bất biến cho báo cáo chốt. Không làm UI EVENTS ở phase này.

## Files và migration

Tạo: `core/events.py`, `database/events.py`, `database/migrations/005_event_audit.sql`, `tests/test_events.py`, tài liệu này.

Sửa: `database/repository.py`, `database/machine_runs.py`, `backend/main.py`, fixture `tests/test_machine_runs.py`; cập nhật PROJECT_CONTEXT, FIX_PROGRESS và ghi chú triển khai trong SCADA_DASHBOARD_DESIGN. Không sửa Alarm/Product implementation, frontend JS, AI hoặc dependency.

Migration 005 tạo events, indexes, immutable triggers và event_connection_state. Không sửa 001–004; chưa chạy migration, chưa ghi database thật. Code mới cần schema 001→005 khi triển khai sau review.

## Kiểm chứng / giới hạn

- **74 Python PASS / 0 FAIL / 0 ERROR**: 14 Event tests mới và 60 tests trước đó.
- **9 JavaScript PASS / 0 FAIL**; JS syntax **PASS**.
- Kiểm chứng offline: repository/API functions thật với cursor/transaction giả; chặn PostgreSQL/HTTP; Node DOM/fetch giả. Tests giữ assertion cũ, mở rộng fixture cho RETURNING và Event storage.
- Bao phủ transitions, retry, actor nullable, nguồn, machine relation, không copy alarm/ACK, time/category/type/source/run filters, equal-timestamp pagination, invalid input, UTC, rollback khi audit lỗi và kiểm tra DDL guard tĩnh.
- Chưa kiểm chứng PostgreSQL DDL/index/query plan/trigger/concurrency thật, HTTP server end-to-end, browser hoặc thiết bị. Không gọi DB/network/service thật, không migration/gateway/model thật.
- So với thiết kế dài hạn: chưa ghi một event phục hồi riêng khi sau khoảng UNKNOWN quan sát lại cùng trạng thái kết nối; state dedupe giữ bằng chứng cuối để tránh spam. Chưa watchdog, phân quyền audit, correction event chuyên biệt, retention, notification/outbox hoặc export.

Dừng chưa commit để review. Các bước tiếp theo được đề xuất: review checkpoint Event; sau đó kiểm thử PostgreSQL cô lập cho migration 001–005/constraints/concurrency, rồi thống nhất phase Auth. Chưa tự thực hiện các bước đó.
