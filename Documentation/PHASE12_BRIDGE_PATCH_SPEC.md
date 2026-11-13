# Phase12 — interface và patch specification gửi nhóm PLC

2026-10-29. **DESIGN ONLY / NOT DOWNLOAD READY.** Không sửa GXW, Ladder, parameters, offsets Mailbox V2 hoặc cấp quyền PC ghi Direct Demo. Nguồn: `PLC_PHASE12_HANDOFF/PHASE12_INTEGRATION_INPUT_2026-10-29/` (Markdown, PDF167 trang, GXW). Bộ này không chứa Phase09A builder/schema hay MAILBOX_PROTOCOL.md/MAILBOX_V1_6.csv.

## Điều đã thấy trong bản in

| Đường | Evidence | Giới hạn |
| --- | --- | --- |
| Mailbox accept | PDF p140–141: M306 copy D1328..1391 vào một trong bốn slot D1600..1855; tăng D1470 và accepted D1474/1475, cập nhật lease | Không thấy dequeue/copy từ receipt vào D210 hoặc pulse M510/M540 |
| Direct intake | p165: M510 OR M540 → PLS M511; READY D200=10, D210>0 và class D211=1..4 → M512; BMOV D210 D220 K4; D220→D231; D200=20 | Không kiểm tra quality/calibration/sync/coordinate unit, không được tự gán 100/50 thành mm |
| Route/request | p166: M600 từ D200=20/D231>0 và NOT M502; D221→D240, D231→D241; class1..4/ID khớp → PLS M640; D220..223→D260..263, class→D264, ID→D265 | Không bằng chứng class1=OK hoặc class2..4 tương ứng bin nào trong bản giao hiện tại |
| Simulated request | p166: M699 + M640 + điều kiện snapshot + D270=0 → D270=10; M699 + D270=10 → M650 | Chỉ simulation request, chưa QD75 command/axis READY/HOME/DONE |
| Simulated completion | p167: M670→PLS M671; M699/M671/D270=10→D270=20 | Không thấy rung D270=20 tự tạo M520 hoặc đổi D200=40 |
| Job DONE/clear | p165: M520→PLS M521, D200=20→40; M522→PLS M523, D200=40 thì clear D220..223/D231 và về10; p167 clear D270 khi M523/D200=10/D231=0/D270=20 | Bản in yêu cầu trigger Job DONE/clear riêng; báo cáo vòng một Job PASS không chứng minh cầu nối completion tự động |
| Full flag | p166: D1470>=4→M601 | Không thấy contact M601 trong intake M512; không chứng minh backpressure Direct Demo hay FIFO production |

Đã tìm cả text167trang và xem trực quan p165–167. D210/M510/M540 chỉ thấy trong intake p165, không có rung bridge trong phần đã xuất; chưa compile/verify GXW hay quan sát runtime. Cross-reference có thể cần bản export gốc để hoàn tất audit. Bàn giao ghi project lúc test tên Phase10 và step thay đổi; dùng network/dataflow thay vì khẳng định step là ID ổn định. Không coi GXW bàn giao đã khớp CPU vật lý.

## So sánh hợp đồng hiện có

| Nội dung | Mailbox V2 Python hiện tại | Direct Demo trong PDF |
| --- | --- | --- |
| Payload | D1000..1063,64word; ACK D1100..1115,16word | D210..213,4word và pulse M510/M540; snapshot D220..223 |
| Identity | sequence uint32 + session/generation/object UUID; CRC32, token COMMIT | Job ID một word D210→D220→D231/D241/D265; chưa xác minh signed/range/reuse |
| Class | codec TEST: UNKNOWN0, OK1, MISSING2, BROKEN3, WRONG_MODEL4 | Numeric1..4 được gate; semantic class/bin chưa chốt |
| Coordinates | offsets50..57 BOARD/MACHINE32-bit theo thiết kế; encode_record hiện khóa coordinates/validity trong TEST | value_2/value_3 một word; unit, scale, signedness chưa chốt; không tự cắt32bit/UUID thành16bit |
| Acceptance | ACK matching seq/CRC/count nói nhận dữ liệu; không Motion DONE | M512 nói snapshot; M520/D20040 là Job DONE giả lập; M670/D27020 là completion giả lập riêng |
| Ownership | PC TX/COMMIT; PLC ACK/receiver/cache | PC chỉ từng được phép Direct Demo riêng theo báo cáo; PLC snapshot/state/request. Không cấp quyền production từ test cũ |
| Retry/reconnect | Python Sender journaling/epoch/lease/idempotent, SIMULATED-only | Chưa thấy persistent dedup, stable identity/epoch/reconnect recovery trong Direct intake |
| Capacity | Python Sender mặc định8; simulator receipt capacity4 (test policy, không PC queue contract) | D1470>=4 M601; chưa bằng chứng FIFO dequeue/retire và backpressure intake |

**Kết luận:** Mailbox accepted ≠ Job staged ≠ Job DONE ≠ Motion DONE. Chưa có mapping Job Phase09A; không được gọi đường REAL Vision→Mailbox→Phase12 là đã runnable.

## Interface đề nghị, chưa chốt schema/địa chỉ

Giữ nguyên V2 byte offsets. Nhóm PLC và PC cần chốt logical identity `(PLC epoch, vision session, tracking generation, object UID, sequence)` và payload CRC; đây là khóa đối soát, không phải tự định nghĩa lại Job JSON. Nếu dùng local16-bit handle thì cần registry collision/reuse/overflow rõ ràng, không lấy low16 hoặc frame:index.

Tách receipt dedup cache khỏi pending execution queue. `MAILBOX_ACCEPTED` chỉ sau stable validated snapshot; `JOB_STAGED` chỉ sau queue reservation + immutable payload thành công; `JOB_ACTIVE`, `JOB_DONE`, `JOB_ERROR`, `MOTION_REQUESTED`, `MOTION_DONE_VERIFIED` là trạng thái khác nhau. Các trạng thái mới cần channel/status contract được duyệt; không chiếm reserved offsets hoặc diễn giải lại ACK hiện hành.

Owner PC chỉ dùng một Sender được chọn khi tích hợp sau này; PC không ghi D210/M510/M540 để đi vòng. Owner PLC bridge chuyển validated record sang staging nội bộ và enqueue đúng một lần. D200/D270 BUSY hoặc queue full không được ghi đè active job. READY transport và READY execution phải được tách; khi hết chỗ, không ACK acceptance rồi âm thầm bỏ job. Capacity cấu hình dựa yêu cầu tải, không mặc định4 theo receipt cache.

Mọi REAL record thiếu final quality, MACHINE/TCP, encoder-at-capture, freshness hoặc safety acceptance phải bị chặn motion. Observation có thể lưu để chẩn đoán; TEST fixture phải mang source/test riêng và không đi sang output QD75. Không chuyển nhãn blister_full sang OK. DIRECT values100/50 chỉ là test words chưa đơn vị.

## Network changes cần nhóm PLC thiết kế và kiểm chứng trên COPY

1. Chốt Phase09A/protocol/source revision và đầy đủ mapping + device ownership/refresh/HMI trước cấp staging mới.
2. Sau mailbox validation, reserve execution queue rồi snapshot immutable/identity/CRC; không copy live TX hoặc reuse receipt slot đang cần dedup làm active payload.
3. Thêm PLC-owned dequeue khi execution ready, active empty, no unresolved pending; trigger một lần cho identity đã reserve. Nếu dùng lại logic Direct intake phải tách một interface nội bộ, disable đường external Direct Demo trong mode tích hợp.
4. Lưu trạng thái accepted/staged/active/done/error và identity đủ để PC reconcile sau timeout/reconnect; không automatically resubmit UNKNOWN. Reset epoch đổi phải khiến giao dịch cũ dừng để đối soát, không phát lại motion.
5. Simulation completion có provenance rõ. Chốt rung nối simulated completion→Job DONE trong mode simulation và separate clear semantics; không tái sử dụng M699/M670 làm feedback thực hoặc “sửa” bằng ép bit.
6. Physical execution adapter sau này phải dựa QD75/axis verified status và safety/interlock đã nghiệm thu. Không thuộc task này.

## Acceptance cần bàn giao lại

Trace từng identity/seq/CRC qua accepted→staged→active→done; ít nhất2–10job, same UID retry/same CRC, conflicting duplicate, READY false, BUSY, full, timeout trước/sau accept, reset/reconnect, stale/epoch/lease, invalid class/coordinates/sync. Chứng minh không overwrite/drop/double dispatch và không output physical trong TEST. Ghi riêng PYTHON_SIMULATOR, GX_SIMULATOR, PLC_HARDWARE; một class2/job108 PASS do operator báo không thay trace multi-job.

Cần xuất network bridge và completion, cross-reference, updated device ownership, protocol compatibility review, build/compile và GX trace trước khi cho rằng bridge đã triển khai. Không download hoặc chạy PLC thật từ đặc tả này.
