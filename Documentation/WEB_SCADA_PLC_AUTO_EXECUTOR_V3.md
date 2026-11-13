# Web SCADA integration với PLC AUTO Executor v3

Ngày validation offline: 2026-11-04. Phạm vi: MOCK / NO_WRITE. Không Camera,
PLC, Launcher, MC WRITE, source2 production dispatch hoặc Motion.

## Kết luận

Web SCADA/Gateway đã có normalized contract cho Executor `v3`, build
`20261104`, mapping class riêng, mock lifecycle có identity và recovery rule cho
Cold Restart HOLD 310. Production dispatch vẫn bị khóa.

Thông tin `D3703=0`, `D3180/D3181=900`, `D3182=310`, `D3184=0`, `M1302=0`,
`M1305..M1309=0`, `M1319=0`, `D3910..D3914=0` là hardware facts do operator
bàn giao. Lượt này không đọc PLC để xác minh lại. Runtime không hardcode các số
đó thành telemetry live; khi V3 chưa được poll, Dashboard hiển thị `UNAVAILABLE`
và production `BLOCKED`.

## Class mapping canonical

Nguồn canonical: `gateway/plc/auto_executor_v3.py`.

| Final QualityResult | Quality code hiện hữu | Executor v3 code | Route | Pick |
|---|---:|---:|---|---|
| OK | 1 | 1 | PASS_THROUGH | Không |
| MISSING | 2 | 2 | BOX1 | Có |
| WRONG_MODEL | 4 | 3 | BOX2 | Có |
| BROKEN | 3 | 4 | BOX3 | Có |

Mapping revision: `plc-auto-executor-class-map/v3-20261104`.

Quality code hiện hữu không bị đổi. Đây là điểm bắt buộc vì Quality Engine và
Mailbox V2 dùng `BROKEN=3`, `WRONG_MODEL=4`, ngược với Executor v3. Motion Job
giữ cả `quality_class_code` và `executor_class_code`; không truyền trực tiếp số
QualityResult sang Executor.

`UNKNOWN`, invalid QualityResult, recipe chưa APPROVED và raw detector label
`pocket_wrong` đều không có Executor class/route. Class 1 là `PASS_THROUGH` và
không yêu cầu target gắp; vẫn không tạo motion command trong shadow mode.

## Mock Job và identity

Artifact đã tạo tại:

`.runtime/auto_executor_v3_mock/run-20261104T132352173094Z`

- Motion Job: `fc8ce98a-64b9-5365-b785-9b41c478f9a2`.
- Candidate: `362b6707-0a63-53cd-8507-e269ca0d64bc`.
- Object UID: `8369ad75-4f2b-55f5-96e8-f42d210aa27d`.
- Source/provenance: `SIMULATED_TEST`.
- Final mock class: Executor class 2, `BOX1`.
- Executor: v3/build 20261104.
- Mock epoch/lease/sequence: 22/33/20261104. Sequence 1 không được sử dụng.
- `wire_crc32=null`, `wire_contract_status=CONTRACT_PENDING`. Không tự tạo CRC
  hoặc wire payload khi PLC v3 chưa bàn giao contract đó.
- Immutable payload có SHA256; ledger hash-chain có fsync từng event.
- `plc_write_performed=false`, `motion_performed=false`,
  `production_dispatch=false`.

Runner: `python -B -m scripts.auto_executor_v3_mock`. Mỗi lần dùng thư mục mới
và từ chối ghi đè, nên không sửa historical/production ledger.

## Lifecycle và restart recovery

Mock chính ghi riêng các bước:

`CREATED → VALIDATED → RECEIVED → ACCEPTED_TEST → EXECUTING_TEST → HOLD_TEST → EXECUTING_TEST → DONE_TEST`

`ACCEPTED_TEST` chỉ là receipt ACK. `DONE_TEST` chỉ hợp lệ sau EXECUTING và khi
fixture có cùng epoch/lease/sequence, `motion_done=true` và
`pick_place_confirmed=true`. Mọi event đều ghi provenance mock và không bật
write/motion.

Tests riêng bao phủ `FAULT_TEST`, `UNCERTAIN_TEST`, duplicate identity và
restart. Khi normalized snapshot chứng minh HOLD 310:

- Job mới đã validate chuyển `BLOCKED_NOT_READY`.
- Job đã ACCEPTED/EXECUTING/HOLD/UNCERTAIN chuyển `NEEDS_RECONCILIATION`.
- Không auto resend, không clear HOLD, không bật M1319/commissioning bits.
- Queue depth 0 và Executor IDLE không được diễn giải thành DONE hoặc READY.

## Dashboard

Dashboard hiện hữu được bổ sung các trường read-only:

- Executor version/build.
- Executor state tách biệt readiness.
- Bridge HOLD và restart reason.
- Queue depth.
- Production enable/dispatch state.
- Executor numeric class, route và provenance của Motion Job.

Không có nút write, reset, resend hoặc enable production. Telemetry thiếu/stale
hiển thị `UNAVAILABLE/UNVERIFIED/BLOCKED`.

## Field/status PLC v3 còn thiếu

1. Approved read-only device map và atomic snapshot rule cho toàn bộ V3 fields.
2. Identity echo cho RECEIVED/ACCEPTED/EXECUTING/HOLD/DONE/FAULT gồm Job ID hoặc
   handle, epoch, lease, sequence và payload digest/CRC.
3. Wire payload layout, CRC coverage, commit rule và version negotiation.
4. Queue capacity, slot ownership, BUSY/FULL và duplicate/conflict response.
5. State/event revision để PC không dùng một snapshot đơn lẻ làm lịch sử.
6. DONE evidence cho PASS_THROUGH và cho pick/place; ACK không đủ.
7. Timeout units, approved nonzero values và terminal timeout behavior.
8. Cold restart retention/epoch rotation, late completion và reconciliation.
9. AUTO readiness/interlock/manual ownership contract sau commissioning.
10. Hardware acceptance cho một AUTO Job DONE; hiện chưa có.

## Điều kiện trước production Job

- Product recipe APPROVED và QualityResult có ground truth acceptance.
- Calibration/MACHINE/TCP, tool, destination và encoder-at-capture synchronized.
- Executor v3 device/wire/identity contract được PLC specialist duyệt.
- M1302 và toàn bộ commissioning/readiness gates hợp lệ; M1319 chỉ do PLC
  commissioning procedure được phê duyệt bật.
- D3910..D3914 có giá trị/time unit được nghiệm thu.
- HOLD 310 đã reconcile; không còn execution outcome mơ hồ.
- Durable Mailbox Sequence 1 discrepancy được đối soát read-only, không replay.
- GX/physical AUTO acceptance chứng minh ACK, EXECUTING, HOLD, DONE, FAULT và
  restart behavior với motion isolation phù hợp.

## Validation

- Python relevant regression: 94 PASS, 1 expected OpenCV skip.
- Dashboard DOM: 97 PASS.
- Mock artifact: 8 hash-chained lifecycle events, terminal `DONE` chỉ trong
  `SIMULATED_TEST`.
- `node --test` wrapper bị Windows sandbox `spawn EPERM`; chạy trực tiếp cùng
  test file đạt 97/97.

Không tuyên bố PLC AUTO hardware PASS hoặc production READY.
