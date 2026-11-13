# REVIEW / PATCH DESIGN — MAILBOX V2 → PLC AUTO PHASE 12

**Tình trạng:** đặc tả kỹ thuật **đề xuất & kiểm chứng bằng Python offline** ngày 2026-10-29. **KHÔNG** phải diff GXW được compile, không phải GX Simulator2 PASS và không phải phê duyệt đưa servo vào RUN.

## 0. PHẠM VI FILE CÓ THỂ KIỂM TRA

Đã đọc: `phase09a_build_jobs.py`, `phase09a_detections_demo.json`, `MAILBOX_PROTOCOL.md`, `MAILBOX_V1_6.csv`, `BLISTER_PHASE08_TO_SCADA_HANDOFF_2026-10-28.md`, `BLISTER_PHASE12_TO_WEB_SCADA_HANDOFF_2026-10-29.md`, PDF `pr_28_Phase9.pdf` và ảnh GX Works2 của Phase12 từ cuộc trò chuyện.

**CHƯA CÓ / không thể đọc:** `Documentation/PHASE12_BRIDGE_PATCH_SPEC.md`, `pr_29_Phase12.gxw`, bản PDF Ladder ứng với chính `pr_29_Phase12.gxw`. Chúng không tồn tại trong dữ liệu phiên này. PDF `pr_28_Phase9.pdf` và `pr_28_FIX_PLC_ACK_1L_OFFLINE.gxw` có nhưng là **revision cũ**, không thay thế baseline Phase12. Vì vậy các network được đề xuất dưới đây là **logic template/patch points**, không thể xác nhận địa chỉ mới, step number, rung chính xác, compile hoặc simulator result.

## 1. KẾT LUẬN KỸ THUẬT QUAN TRỌNG

1. Phase 09A là `detection -> PC jobs` (một result/detection, 1 job/frame-index), **không có** class code, world_mm, encoder, Object UID hoặc protocol packet; cả bốn trường đầu ra tương ứng đang `null`.
2. Mailbox V2 legacy là **DATA TEST**, không phải AUTO command: `D1002 TEST mode=1`, `D1003 source=1 SIMULATED_TEST`; **source2 AI chưa được chấp nhận**. `D1011 quality validity=1 TEST_DATA_ONLY`, `D1013 encoder valid=0`, `D1049 validity flags=0`, `D1058 calibration provisional`, `D1059 unsynchronized`. Không được tự biến ACK status1 thành lệnh Motion.
3. Receipt cache `D1600..D1855` gồm 4 slot dùng cho dedup/ACK, **không phải Motion Job Queue**. `D1470` là cache-used/receipt count, không thể dùng làm chiều sâu queue gắp. ACK `READY` của mailbox khác `D200=10` AUTO_READY.
4. Phase 12 demo hiện có luồng `D210..D213 + M510/M540 -> D220..D223 -> D231 -> D240/D241 -> M640 -> D260..D265 -> D270/M650`. Các đoạn này **đã pass một Job/giả lập**. PC Vision không được ghi D210/M510 để bỏ qua Mailbox.
5. Muốn LIVE source2/AI, cần duyệt **schema/protocol/validation mới có version và test vectors**, cùng hiệu chuẩn, encoder, safety và enable dựa trên feedback thực. Không được thay magic, source hay validity flags một phía để mở khóa máy thật.

## 2. MAPPING THỰC — MAILBOX V2 (theo MAILBOX_V1_6.csv)

| Vùng | Owner | Kiểu | Ý nghĩa / quy định |
|---|---|---|---|
| `D1000..D1063` | PC_WRITE / PLC_READ | 64 × uint16 | TX complete frame; COMMIT ở `D1063` ghi CUỐI |
| `D1000`/`D1001` | PC | uint16 | Magic `0xB116` / protocol `2` |
| `D1002`/`D1003` | PC | uint16 | Mode=1 TEST, source=1 SIMULATED_TEST; source2 AI reserved/rejected |
| `D1004..D1005` | PC | uint32 little word order | Tx sequence (nonzero) |
| `D1006..D1007` | PC | uint32 | PLC epoch gửi tới PC; không tự suy đoán |
| `D1008..D1009` | PC | uint32 | Lease yêu cầu; không cố định hoặc tự echo |
| `D1010` | PC | uint16 | `0 UNKNOWN`, `1 OK`, `2 MISSING`, `3 BROKEN`, `4 WRONG_MODEL` |
| `D1011`,`D1012`,`D1013` | PC | uint16 | Quality validity TEST=1, reason, encoder validity 0 invalid |
| `D1014..D1015` | PC | int32 | Encoder representation `0.0001 mm/raw`, INVALID trong 4 vectors (không phải Object UID hay raw encoder count) |
| `D1016..D1023` | PC | 8 words UUID | Session UUID, canonical bytes paired little-endian |
| `D1024..D1031` | PC | 8 words UUID | Generation UUID |
| `D1032..D1039` | PC | 8 words UUID | Object UUID, identity giữ full 128-bit |
| `D1040..D1043` | PC | uint64 | Host handoff ns; **không phải capture timestamp** |
| `D1044..D1045` | PC | uint32 | Sequence copy; phải bằng seq `D1004..D1005` |
| `D1046..D1048` | PC | uint16 | Pocket counts; `65535=UNKNOWN` |
| `D1049` | PC | uint16 | Validity flags; `0` trong TEST |
| `D1050..D1053` | PC | 2 × int32 | BOARD X/Y, unit `0.001 mm/raw` |
| `D1054..D1057` | PC | 2 × int32 | MACHINE X/Y, unit `0.001 mm/raw`; vectors legacy zero/INVALID |
| `D1058`,`D1059`,`D1060` | PC | uint16 | Calibration status, time sync, reserved must 0 |
| `D1061..D1062` | PC | uint32 | CRC32 IEEE reflected (little-endian bytes) của `D1000..D1060` (61 words =122 bytes) |
| `D1063` | PC | uint16 | COMMIT = `(uint32(sequence) % 65535) + 1`, nonzero; PC hạ 0 trước khi staging |
| `D1100..D1115` | PLC_WRITE / PC_READ | 16 × uint16 | ACK, CRC của `D1100..D1113` đặt `D1114/D1115` |
| `D1102`,`D1103` | PLC | uint16 | Receiver READY 0/1 và ACK status/error; **không phải servo-ready/Job DONE** |
| `D1104..D1109` | PLC | epoch/lease/seq | Epoch PLC, next lease, acknowledged seq; không giả định lease ACK bằng lease input |
| `D1110..D1111` | PLC | uint32 | Echo TX CRC32 nhằm gắn ACK vào payload; cần read stable + verify CRC |
| `D1112..D1113` | PLC | uint32 | Count accepted TEST; không phải số Job đã pick |

**ACK statuses theo source:** 0 IDLE; 1 ACCEPTED_TEST; 2 DUPLICATE; 3 UNKNOWN; 4 LEASE/STALE; 5 NOT_READY; 6 INCOMPLETE/CRC/TOKEN; 7 FULL; 8 EPOCH; 9 SEQUENCE_CONFLICT; 10 SCHEMA; 11 IDENTITY_DUPLICATE. Receiver receipt retry phải idempotent.

**Receiver snapshots của PDF Phase09 (revision cũ, cần reverify Phase12):** `D1200..D1263` snapshot A, `D1264..D1327` snapshot B, `D1328..D1391` validated snapshot, `D1400` current state, `D1401` next, `D1402` status, `D1403` ready, `D1470` receipt cache used, `D1472..D1473` highwater, `D1474..D1475` accepted count, `D1480..D1481` epoch, `D1482..D1483` lease, `D1600..D1855` 4×64-word receipt cache.

Trong PDF Phase9 cũ: `M306` ở khoảng **Step 1747** là điều kiện nhận test; sau đó `BMOV D1328 D1600/D1664/D1728/D1792 K64` tại **Step 1783/1791/1799/1807**, `INC D1470` Step1824, `MOV K1 D1402` Step1862, và ACK được copy `BMOV D1440 D1100 K16` khoảng Step2173. **Đây chỉ là anchor để kiểm tra lại bản Phase12, không phải số step áp vào GXW mới.**

## 3. MAPPING THỰC — AUTO PHASE12 (theo ảnh & handoff, cần reverify GXW cuối)

| Vùng | Ý nghĩa | Quyền trong thiết kế cầu nối |
|---|---|---|
| `D200=0/10/20/40` | IDLE / READY / BUSY / COMPLETE | PLC owned |
| `D210..D213` | 4 word demo `[job_id16, class16, value2_16, value3_16]` | PLC-owned **only after new bridge approval**; PC Vision direct WRITE **cấm** |
| `M510`,`M540`→`PLS M511` | Trigger demo AUTO receiver | Không cho Gateway trực tiếp force `M510`; bridge nội bộ có thể dùng **một trigger PLC-owned đã được kiểm tra**, tuyệt đối chỉ một publisher |
| `M512` | Snapshot accept trong logic demo | PLC owned |
| `D220..D223`,`D231` | Active job snapshot + ID16 | PLC owned |
| `M600`,`M602`,`M603` | Class validity/routing đã test | PLC owned; class1 OK **không nên pick** theo yêu cầu kiến trúc |
| `D240`,`D241` | Class + Job ID đang xử lý | PLC owned |
| `M640` | Pulse tạo Motion Request | Không sửa logic đã PASS ngoài gating/chính sách chọn class sau audit |
| `D260..D263`,`D264`,`D265` | Staged request 4 words + class + ID | PLC owned; `value2/value3` demo **chưa có đơn vị motion** |
| `D270=0/10/20`,`M650` | Mô phỏng motion state / request | Không coi là QD75 feedback |
| `M699`,`M670/M671` | Enable/done mô phỏng | **Cấm** diễn giải thành DONE motor thực |
| `M520`,`M522`,`M502` | Simulation finish/clear/reset | Các lệnh operator/test; phải audit quyền khi bridge tự động |

Không có register Phase12 nào ở đây lưu **đủ** uint32 sequence + UUID 128-bit + epoch + signed32 machine XY + encoder cùng lúc. `D210..D213` chỉ chứa 4 word demo; cần một bảng `Object UID ↔ protocol seq32 ↔ internal job handle16` độc lập, xác thực collision/wrap, không tự cắt UUID hoặc dùng `sequence LOW` làm Job ID production.

## 4. BA LOẠI CONFIRMATION TÁCH BIỆT

```
VISION OBSERVATION / OBJECT_UID
        ↓ Quality Decision (once per tracked object, PC owner)
PC JOB (UNSENT / WAIT_VALIDATION)
        ↓ build Mailbox V2 TEST only (legacy); COMMIT+CRC
MAILBOX TX D1000..1063 → PLC receiver validation/receipt cache
        ↓
ACK D1100..1115: RECEIVED/ACCEPTED_TEST  ≠  JOB_DONE  ≠  MOTION_DONE
        ↓
  [APPROVED BRIDGE HANDOFF, proposed, simulator-only]
        ↓
PLC internal job queue / staging [UNALLOCATED BR_*]
        ↓ one active job, matching UUID+seq+job_handle
AUTO D200=10 →20, snapshot D220..223, class/ID D240/241
        ↓
   class1 OK: conveyor pass-through, no XYZ pick
   class2..4: motion request, **ONLY isolated simulation**
        ↓
SIM_MOTION_DONE (sim event) OR PHYSICAL_MOTION_DONE (real QD75/servo feedback, NOT WIRED)
        ↓
JOB_DONE (only after class-specific completion criteria)
        ↓
RELEASE/READY for next object; persist ledger for retry/reconnect
```

`ACK=1 ACCEPTED_TEST` chỉ nói receiver nhận **TEST data** sau validation; không chứng minh đã enqueue vào motion queue, không chứng minh đã pick. `D200=40` trong Phase12 là kết quả giả lập một Job đã qua hoàn thành. `D270=20` bằng cách force M670 chỉ là SIM_MOTION_DONE; không được chuyển thành `PHYSICAL_MOTION_DONE`.

## 5. MINIMAL PATCH POINTS (LABEL-BASED TEMPLATES, CHƯA PHẢI GXW NETWORK COMPILE)

**Không đặt địa chỉ D/M mới tùy tiện.** Trước hết Codex/PLC specialist phải đọc đúng `Documentation/PHASE12_BRIDGE_PATCH_SPEC.md`, GXW Phase12, PDF Phase12 và Cross Reference/Device Memory/Auto Refresh. Chỉ sau khi không có writer xung đột mới chốt symbol-to-device cho `BR_*`. Các `BR_*` dưới đây là tên logic, **không phải operand GX Works2 có thể gõ ngay**.

### BR-01: Sau VALIDATE/receipt nhưng trước handoff

- Điểm ghép: mạch receiver `M306` và **snapshot đã validate `D1328..D1391`** (theo Phase9), không đọc live `D1000..D1063` lúc PC đang staging.
- Edge/event idempotent dựa trên **epoch32 + seq32 + TX-CRC32 + Object UUID 128 bit** (kết hợp ledger persistent). Đừng dùng mỗi `M306` nếu nó duy trì nhiều scan. Đừng coi `ACK status1` riêng lẻ là event mới sau reset.
- Chỉ ghi `BR_RECEIPT_EVENT`, `BR_OBJECT_UUID`, `BR_SEQUENCE`, `BR_CLASS`, `BR_VALIDITY`, `BR_MODE`, `BR_SOURCE`. Không phát `M510`, `M540`, `M640` trong đoạn này. Chưa cấp Job nếu TEST data invalid cho motion.

### BR-02: Quyền nhận / backpressure riêng

- Tạo Job queue **khác receipt cache**; số slot là thiết kế phải được tính và cấp địa chỉ có owner duy nhất.
- Bảo đảm không overwrite active job khi `D200=20` hoặc `D270 != 0`. Nếu queue full → giữ trạng thái pending hoặc reject có code riêng, không sửa ngầm `ACK status7` vốn đang mô tả **receipt cache full**.
- RETRY cùng epoch+seq+TX-CRC + UID → không enqueue lần hai. Seq trùng CRC khác → error9. UID trùng với seq mới → identity duplicate11/ledger policy. Trường hợp đứt mạng, reset, rollover cần ledger/transaction recovery được kiểm chứng.

### BR-03: Chọn policy class, tọa độ, tính hợp lệ

- `class=1 OK`: không ra XYZ Motion Request nếu OK theo thiết kế đi cuối băng tải; hoàn tất sau xác nhận chính sách pass-through thực (không gắn DONE ngay khi nhận).
- `class 2/3/4`: candidate pick; LIVE chỉ khi quality decision valid, camera–machine calibration valid, encoder sync valid, time capture và tọa độ nằm trong envelope robot. Legacy vectors hiện không đáp ứng → **BLOCK LIVE PICK**.
- `UNKNOWN=0` hoặc ngoài class mapping: reject/quarantine, không tạo Motion Request.
- Bản TEST source1 chỉ được qua simulator nếu người vận hành bật mode isolate; hoàn toàn không đi vào servo control. Mọi cờ QD75 real done phải có nguồn hardware/status tin cậy độc lập.

### BR-04: Handoff nội bộ vào AUTO receiver (CHỈ KHI ĐƯỢC CẤP QUYỀN)

- Đề xuất một **PLC-owned dispatcher** ở thời điểm `D200=10`, `D270=0`, không active job, không reset/fault, và có queue head đã commit.
- Sau khi Job ID16 đã cấp/đối chiếu ledger, và `value2/3` đã xác định rõ đơn vị/scale/range (chưa đạt), mới `COPY` 4 word vào staging demo `D210..D213` và phát **một cạnh** trigger nội bộ (`BR_DISPATCH_PULSE` → nhánh PLC-owned, sau audit có thể ánh xạ tới `M540`). **Không cho PC viết `D210..D213/M510`.**
- Chỉ một place có quyền write staging; xử lý trùng scan/trigger, không dùng `M540` nếu Xref/HMI/manual cũng đang có writer. Trong simulator, motion phải được cách ly; với nguồn data TEST, disabled-by-default.
- Xác minh snapshot `D220..D223`, job ID `D231`, class `D240`, staged `D260..D265` *trước* khi đánh dấu `BR_DISPATCHED`; nếu mismatch → FAULT, không retry tự động.

### BR-05: ACK / Motion DONE / Job DONE

- `BR_ACK_RECEIVED`: PC đọc ACK ổn định, CRC hợp lệ, seq và payload CRC trùng. Đường nhận không tự đánh dấu Job done.
- `BR_MOTION_DONE_SIM`: nhận từ test simulator M670/M671 **chỉ trong mode offline, gắn tag SIM**; kiểm tra Job ID và state. Không nối với `BR_PHYSICAL_MOTION_DONE`.
- `BR_JOB_DONE`: nghiệm thu class-specific: NG cần pick/place và release đúng đối tượng, OK cần xác nhận pass-through; class hợp lệ, ID/seq khớp, không fault/timeouts. `D200=40` từ demo chưa đủ làm chứng nhận cơ cấu vật lý.
- Sau RELEASE → quay `D200=10`, `D270=0`, rồi mới xét queue head kế tiếp. ACK cho transaction đã nhận giữ nguyên, không ghi lại status khi motion complete.

### BR-06: Fault / restart

- Lỗi timeout/mismatch/axis alarm/camera stale/network disconnect: latch fault, **không phát lại M640/M650** do reset; clear active/queue theo state recovery có kiểm chứng, giữ dedup ledger và log kết quả xác định.
- Chỉ cho tự động retry **network exchange** nếu ACK chưa chắc và protocol đảm bảo idempotent; **không tự retry motion** vì hiệu ứng cơ khí có thể đã xảy ra.
- Test chống race: `ACK` đến trong lúc BUSY, `M670` trước active, reset trong khi `D270=10`, Job 2 tới khi Job1 BUSY, PLC reset mất RAM, seq rollover, full cache/queue và source2.

## 6. TEST MATRIX / EVIDENCE STATUS

| Kiểm thử | Kết quả có thật | Phương tiện | Ý nghĩa |
|---|---|---|---|
| Phase09A demo 1 detection | PASS | Python original source regenerated | `DEMO_FRAME_001:0`, center `[170,165]` |
| Phase09A regressions | PASS 5/5 | Python offline | Validate input/output legacy |
| Seq101–104 TX + ACK CRC | PASS 4/4 | Python offline trên CSV gốc | Vector đúng CRC; không chạy Ladder |
| Model bridge duplicate/seq-conflict/UID collision/BUSY/timeout/reset/ACK vs DONE | PASS 17/17 | Python reference model, không socket | Thiết kế state bảo toàn invariant; không chứng minh PLC implementation |
| Phase12 một Job 108→Motion Request→SIM DONE→READY | PASS theo ảnh/log operator | GX Simulator2 (trước cuộc bàn giao này) | **Single-job simulated logic**, không phải bridge Mailbox |
| Mailbox→queue→AUTO consumer offline END-TO-END | **CHƯA KIỂM CHỨNG** | GX Simulator2 | Cần patch GXW Phase12 mới và log |
| SOURCE2 LIVE Vision→Mailbox accepted | **BLOCKED BY LEGACY CONTRACT** | Protocol | Cần protocol change review/versioning |
| QD75 DONE thực, servo XYZ, conveyor highspeed | **CHƯA KIỂM CHỨNG** | Physical commissioning | Không nằm trong giao việc hiện tại |

**Đặc biệt:** Seq104 của CSV có `ACK READY=1` trong khi `receipt count=4` theo thảo luận Phase08 — policy full/READY còn cần so sánh behavior thực trong GXW cuối; 4 CRC hợp lệ không chứng minh FULL policy đúng.

## 7. GX SIMULATOR2 — QUY TRÌNH NGHIỆM THU CHƯA CHẠY

1. Backup project thật, xác minh đúng revision, `Rebuild All`, `Check Program`, Cross Reference toàn bộ `D210..D213`, `M510`, `M540`, `M511`, `M306`, `D1328..1391`, `D1600..1855`, `D1470`, `D200`, `D270`, `M640`, `M650`, `M699` và symbol `BR_*` sau cấp địa chỉ. Khóa nhánh motion hardware; kiểm tra không thay parameter QD75.
2. Test mailbox 101/102/103/104 bằng 64 word ở CSV (có `COMMIT` cuối), thu ACK 16 word CRC và count; đọc `BR_RECEIPT_EVENT`, BR_QUEUE_HEAD, BR_LEDGER. Source TEST không được kích hoạt motion thật.
3. Với riêng bridge sandbox approved, mô phỏng dispatcher nội bộ và verify một-job xref `D200`, `D231`, `D240`, `D260..D265`, `D270`; không giả mạo QD75 DONE thành real DONE. Dùng simulated DONE có tag test, không sửa `M699` trong production.
4. Thử 2–10 job liên tiếp và ACK retry; duplicate same-payload, conflict same seq diff CRC, UID duplicate, BUSY, queue full, receiver cache full, CRC bad, invalid class, timeout, disable TEST, CPU restart, network jitter. Lưu screenshots & table D/M trước/sau.
5. PASS bridge GX Simulator2 **chỉ khi** có log và project GXW/bản in tương ứng chứng minh: không drop/overwrite/duplicate, không motion khi invalid, không DONE trước actual confirmation nguồn phù hợp, state về READY đúng và repair không làm sai Phase08–11. Hiện tại **KHÔNG ghi PASS** bước 1–5.

## 8. YÊU CẦU THIẾU ĐỂ CHỐT PATCH LADDER CHÍNH XÁC

- `Documentation/PHASE12_BRIDGE_PATCH_SPEC.md` (Codex đang có): so sánh phê duyệt/desire với policy ở mục 5.
- `pr_29_Phase12.gxw` gốc, kèm **PDF Ladder xuất từ đúng project đó**; không dùng PDF `pr_28_Phase9.pdf` để giả làm bản mới.
- Xref/ownership và memory mapping cho vùng `BR_*`, nhất là GOT/HMI, Auto Refresh, Intelligent Module, địa chỉ D/M chưa bị chiếm.
- Quyết định mode test/live, tên nguồn/cờ physical DONE, cách phân biệt pass-through OK, pick NG và tiêu chí DONE thật.

**Chỉ sau khi có những dữ liệu này mới có thể chốt danh sách network GXW cần thêm/sửa với operands cụ thể và xuất kết quả GX Simulator2 đã chạy.** Không sửa trực tiếp project đang RUN trên PLC từ tài liệu đề xuất này.
