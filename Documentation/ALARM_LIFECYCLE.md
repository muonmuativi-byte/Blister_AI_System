# Alarm lifecycle — bàn giao phase 2026-09-09

Checkpoint trước phase: `5f2376be1b5c39215a81f9d4b78daf1af273c0f1`. Phase này **chưa commit**; chỉ kiểm chứng offline, chưa chạy migration.

## Trước và sau

Trước: `active_alarms` dùng khóa `(run_id,code)`; `alarm_events` lưu RAISED/CLEARED. Đã chống lặp trong collection và giữ lỗi thiết bị khi disconnected, nhưng chưa có instance/ACK, chưa chặn CLEAR từ mẫu stale/UNKNOWN và restart sang collection mới có thể phát sinh trùng.

Sau: tái sử dụng rule `core/alarms.py`, transaction/flow lock của repository, snapshot và bảng lịch sử `alarm_events`. Module `database/alarms.py` quản lý instance bền vững theo `(source,flow_id,code)`.

| Điều kiện / hành động | Kết quả |
|---|---|
| Quan sát true, chưa có instance active | Tạo UUID, RAISED một lần |
| True liên tục | Giữ ID; cập nhật lần quan sát, không thêm event |
| ACK khi đang active | Lưu acknowledged_at/by; vẫn active |
| Quan sát false đáng tin cậy | Ghi cleared_at trên đúng ID và một CLEARED |
| True sau CLEAR | Instance mới, chưa ACK |
| ACK sau CLEAR | Ghi nhận xác nhận cho instance đã hết điều kiện |
| UNKNOWN/stale/mẫu tương lai | Giữ instance, quality UNKNOWN; không suy diễn CLEAR |

State được suy ra từ hai timestamp độc lập, không lưu cột trùng:
- Chưa CLEAR, chưa ACK: `ACTIVE_UNACKNOWLEDGED`.
- Chưa CLEAR, đã ACK: `ACTIVE_ACKNOWLEDGED`.
- Đã CLEAR, chưa ACK: `CLEARED_UNACKNOWLEDGED`.
- Đã CLEAR và ACK: `CLOSED`.

State chỉ phản ánh lifecycle lưu trữ. Muốn hiển thị live phải đọc thêm `condition_quality`, thời gian và nguồn; ACTIVE không tự chứng minh thiết bị đang phát lỗi ngay lúc xem.

## Schema và dữ liệu cũ

Migration mới `004_alarm_lifecycle.sql`; 001/002/003 giữ nguyên. Bảng `alarm_instances` chứa ID, code, severity, description, source, flow_id, collection/machine run gốc, sample phát sinh, các timestamp raise/ACK/clear, principal ACK và bằng chứng quan sát cuối.

- Partial unique index chỉ cho phép một instance chưa CLEAR trên mỗi `(source,flow_id,code)`.
- FK ràng buộc collection/source/flow, machine run cùng collection, sample phát sinh cùng collection.
- `alarm_events` thêm nullable `alarm_instance_id` và unique `(alarm_instance_id,event)` cho dữ liệu mới. Event cũ giữ nguyên; không dựng giả liên kết lịch sử.
- Migration mang mỗi điều kiện legacy đang lưu sang instance UNKNOWN, chọn raise gần nhất khi nhiều collection cùng flow/code. Không suy đoán ACK/CLEAR/machine run. Đây là chuyển dữ liệu bảo thủ, không xác nhận lỗi legacy vẫn đang xảy ra.
- `active_alarms` cũ không xóa, nhưng không còn là bảng live cho pipeline mới. Collection trước 002 có flow_id null vẫn đọc legacy, trả state/quality UNKNOWN, instance ID null và chưa thể ACK. Không tự đoán mapping flow cho chúng.
- Không chạy migration trong phase này. Pipeline mới cần schema 001→004. Khi triển khai sau review, cần dừng writer cũ và kiểm chứng DDL/backfill trên PostgreSQL riêng trước khi dùng dữ liệu thật. UUID backfill dùng `gen_random_uuid()`; tính sẵn có trên phiên bản PostgreSQL đích chưa được kiểm chứng.

## Dedupe, restart và quality

`record_frame` đã giữ khóa flow và chặn collection cũ ghi tiếp. Alarm/sample/product transition commit trong cùng transaction. Retry frame đã lưu không chạy lại transition; partial unique index bảo vệ thêm tại DB. ACK khóa instance row; không thay code/condition và không tạo event RAISED/CLEARED.

Gateway restart cùng source/flow tìm lại instance active trong DB, giữ cả ACK và collection/machine run phát sinh ban đầu. `last_observed_run_id` ghi collection mới khi quan sát được điều kiện; backend restart không có state RAM phải khôi phục. `finish_run` không tự CLEAR alarm.

Mẫu hợp lệ phải nằm trong ngưỡng freshness hiện có (mặc định 5 giây, không phải thông số máy đã nghiệm thu). Fresh disconnected đánh giá được CONNECTION_LOST, nhưng không đánh giá các fault thiết bị. Fresh connected với running UNKNOWN chỉ xác nhận lại kết nối; các condition thiết bị được giữ UNKNOWN theo chính sách bảo thủ. Mẫu timestamp lùi trước bằng chứng của instance cũng không được CLEAR.

Đọc snapshot/API tự hạ quality về UNKNOWN nếu quan sát quá cũ, timestamp tương lai, collection đã kết thúc hoặc chưa có quan sát từ collection mới sau restart. Không ghi DB trong thao tác đọc. Chưa có watchdog: gateway im hoàn toàn làm dữ liệu stale, không tự sinh CONNECTION_LOST chỉ từ việc không nhận sample.

Severity alarm chỉ WARNING/CRITICAL; giá trị lạ đọc thành UNKNOWN, không thành NORMAL. `assessment_level=NORMAL` chỉ là đánh giá theo bộ rule khi đủ dữ liệu và không có alarm, không phải alarm severity hay xác nhận safety. Rule tốc độ 300/1400 vẫn là ngưỡng mô phỏng; chưa có cấu hình/ngưỡng máy thật. FakePLC dùng source SIMULATION; contract chấp nhận REAL riêng biệt cho adapter tương lai, không có địa chỉ PLC trong frontend.

## ACK và machine run

`database.alarms.acknowledge_alarm(instance_id, actor_id)` là foundation nội bộ. Actor phải là principal hợp lệ do tầng xác thực/phân quyền tương lai cấp. Hàm kiểm tra không rỗng/độ dài, không tự chứng minh người gọi được phép; hiện không nối vào HTTP, AI hoặc UI. ACK đầu tiên giữ nguyên thời gian/người xác nhận khi retry; không hard-code admin hoặc tạo tài khoản.

Alarm phát sinh trong machine run lưu ID phiên đó. Alarm ngoài run (STOP, mất kết nối, RUN chưa xác lập) được phép null. Alarm kéo dài qua nhiều machine run giữ quan hệ **phiên phát sinh**, không giả rằng phiên sau là phiên phát sinh, và chưa có bảng liên kết mọi machine run bị ảnh hưởng.

## API

| API | Contract |
|---|---|
| GET `/alarms/active?run_id=` | `items`, `as_of`, `alarm_scope`, history_limit=null; tất cả instance chưa CLEAR của flow |
| GET `/alarms/history?run_id=` | Cùng envelope, tối đa 100 instance gần nhất, history_limit=100; bao gồm active và cleared |
| GET `/snapshot` | Giữ các key cũ; active_alarms thêm lifecycle/source/quality; thêm alarm_scope và run.flow_id |
| GET `/alarm-history` | Giữ tối đa 20 event RAISED/CLEARED theo collection, thứ tự mới nhất; thêm source |
| GET `/latest-alarm` | Giữ event mới nhất hoặc NO_ALARM; không dùng làm danh sách active |

Hai API mới trả code và alias alarm_code, alarm_instance_id, description, severity, state, raised_at, acknowledged_at/by, cleared_at, source, flow_id, collection_run_id, machine_run_id, condition_quality và bằng chứng cuối. `run_id` chọn **flow**, không giới hạn instance vào collection phát sinh; bỏ run_id chọn collection mới nhất. Lịch sử flow có thể chứa instance ngoài khoảng thời gian collection đang chọn. API cũ vẫn lịch sử collection. History mới chưa phân trang ngoài 100 dòng; lịch sử event legacy không biến thành instance giả.

`machine_run_id` trong snapshot vẫn chỉ lọc sản phẩm, không lọc alarm flow. Snapshot fresh nhưng chưa đánh giá được alarm trả `alarm_assessment.status=UNKNOWN`, alarms=null, giữ bằng chứng trong active_alarms. AI rule xử lý contract này mà không coi lỗi đã hết. Dashboard không redesign: chỉ bỏ NORMAL/INFO khỏi whitelist alarm severity; validator hiện tại giữ cách fail closed khi assessment không ASSESSED. Giao diện lifecycle/source/ACK đầy đủ để phase UI/Auth sau.

## Kiểm chứng và phạm vi còn lại

- Python: **60 PASS / 0 FAIL / 0 ERROR**; gồm 13 test lifecycle mới và 47 test trước đó.
- JavaScript: **9 PASS / 0 FAIL**; bổ sung assertion mức NORMAL/INFO phải UNKNOWN trong test hiện có.
- `node --check dashboard/dashboard.js`: **PASS**.
- Test kiểm tra repository/snapshot/API trực tiếp qua transaction/cursor giả; chặn kết nối PostgreSQL/HTTP. Có kiểm tra rollback khi insert event lỗi. Node dùng DOM/fetch giả.
- Chưa kiểm chứng PostgreSQL DDL, FK, backfill, lock/transaction cạnh tranh và crash thật; fixture SQL không thay thế integration test.
- Không chạy migration, không ghi DB thật, không khởi động gateway/backend/Ollama/PLC/Vision thật, không đổi dependency.
- Không thêm Auth, global Events, email, Excel, điều khiển máy hoặc feature AI. ACK endpoint có phân quyền và UI để sau Auth.

Bước tiếp theo: người dùng review diff trước commit; sau đó thống nhất kiểm thử PostgreSQL cô lập và phase Auth/UI. Không tự chạy các bước này.
