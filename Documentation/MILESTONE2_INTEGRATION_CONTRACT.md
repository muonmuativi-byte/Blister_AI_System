# Milestone 2 — Integrated Sorting System Foundation

Ngày offline validation: 2026-11-03. Phạm vi: Vision → Gateway → Motion Job shadow → Web SCADA. Không Camera/PLC hardware run, không MC WRITE, source2, production dispatch hoặc motion.

## Kiến trúc thực tế

```text
Existing VisionSession (Basler/YOLO/Tracker)
        │ confirmed Object UID
        ▼
VisionObservation → immutable Job Candidate → QualityResult
        │                              │
        ├── Pick Target read-only      └── recipe remains PROPOSED
        └── Conveyor Shadow / D400 read-only
                         │
                         ▼
              motion-job-shadow/v1
                         │
            ┌────────────┴────────────┐
            │                         │
   REAL_LIVE / REAL_REPLAY     SIMULATED_TEST fixture
   REJECTED/BLOCKED            offline lifecycle simulator
   WAITING_FOR_PLC_EXECUTOR    RECEIVED→ACCEPTED→EXECUTING→DONE
            │                         │
            └──────── Web SCADA read-only ────────┘
```

Canonical vẫn là một consumer, một Camera owner và một PLC read poller. `gateway/motion_job.py` không import MC transport, không tạo writer, không gửi packet và không tạo motion command. Existing Mailbox V2 sender/ledger không bị sửa hoặc gọi.

## Module được tái sử dụng

- `gateway/job_candidates.py`: Job ID ổn định từ Vision session/generation/Object UID.
- `gateway/job_gateway.py`: Candidate durable ledger và REAL Vision blocked intake.
- `vision/quality_decision.py`: final QualityResult; recipe chưa approved giữ UNKNOWN.
- `vision/pick_target.py`: pixel/BOARD preview và calibration/freshness gates.
- `vision/conveyor_tracking.py`: D400 diagnostic; encoder-at-capture và sync vẫn invalid.
- `vision/canonical_runtime.py`: single canonical consumer/status publisher.
- `gateway/plc/mc_udp.py` và `scripts/phase09e_observability.py`: một MC read-only path hiện hữu.
- `backend/integration_status.py` và Dashboard hiện hữu: normalized read-only telemetry.

Module mới `gateway/motion_job.py` chỉ ghép các contract trên thành một Motion Job shadow và lifecycle simulator có provenance rõ.

## Motion Job contract

Schema: `motion-job-shadow/v1`. Motion Job ID là UUIDv5 từ immutable Candidate Job ID; frame ID không được dùng làm identity xuyên nhiều frame.

| Nhóm | Fields | Quy tắc |
|---|---|---|
| Identity | `motion_job_id`, `candidate_job_id`, `object_uid`, `vision_session_id`, `tracking_generation` | Bất biến; trùng identity khác payload bị từ chối |
| Capture | `frame_id`, `capture_timestamp`, `detection_source`, `raw_yolo_class` | Giữ provenance; REAL và SIMULATED không trộn |
| Quality | status/class/valid/recipe revision | Thiếu approved final decision → invalid/null |
| Calibration | identity/version/status/valid | UNVALIDATED không được nâng validity |
| Target | coordinate frame, X/Y/Z, valid | Thiếu MACHINE/TCP → X/Y/Z null |
| Tool/place | TCP/tool revision, destination box | Thiếu contract → null + blocker |
| Time | `deadline_utc`, target freshness | Deadline cần ISO8601 có timezone; stale/unknown bị chặn |
| Encoder | count-at-capture, epoch, synchronized | Current D400 không được dùng thay latch |
| PLC | epoch, lease, sequence, readiness, executor contract version | Không tự cấp hoặc suy từ device chưa duyệt |
| Integrity | SHA256 của payload không gồm integrity field | Dùng phát hiện conflicting duplicate; không thay CRC wire chưa được duyệt |
| Validation | boolean + ordered reason codes | Fail-closed |
| Safety | write/motion/dispatch/source2 flags | Luôn false trong Milestone 2 |

Với baseline hiện tại, REAL_LIVE Motion Job có state `REJECTED`, integration state `WAITING_FOR_PLC_EXECUTOR`, XYZ null và các blocker tối thiểu: Quality invalid, Pick Target invalid, calibration unvalidated, MACHINE/TCP unavailable, encoder-at-capture invalid, PLC not ready, executor/source2 contract chưa approved, tool/destination/deadline/epoch/lease/sequence chưa có.

Fixture synthetic hợp lệ phải mang `source=SIMULATED_TEST`, `mode=SHADOW_SIMULATION` và các giá trị synthetic được khai báo rõ. Fixture có thể tạo preview `VALIDATED`; nó vẫn giữ PLC WRITE/Motion/Dispatch false.

## Lifecycle

Các state được hỗ trợ:

```text
CREATED → VALIDATED → RECEIVED → ACCEPTED → EXECUTING → DONE
    └────→ REJECTED       ├────→ TIMEOUT
                          ├────→ UNCERTAIN
                          └────→ FAULT
```

- `RECEIVED`: executor nhận một immutable payload có identity.
- `ACCEPTED`: receipt ACK hợp lệ và correlated. Không phải EXECUTING/DONE.
- `EXECUTING`: nguồn executor riêng xác nhận active identity.
- `DONE`: bắt buộc có identity-bound `motion_done=true` và `pick_place_confirmed=true`.
- `TIMEOUT`: hết hạn mà chưa có terminal evidence; không tự biến thành DONE.
- `UNCERTAIN`: outcome mơ hồ; không automatic resend. Sau restart chỉ reconcile cùng identity.
- `FAULT`: terminal fault từ executor có correlation.

`MotionLifecycleLedger` là append-only JSONL hash chain, fsync mỗi event, phát hiện partial/tamper, phục hồi state khi restart và từ chối conflicting duplicate. ACK, execution và completion là ba event riêng.

## Canonical và Web SCADA

Canonical status thêm `gateway.motion_job`. Trong baseline thật nó hiển thị:

- Motion Job ID và Object UID.
- Lifecycle `REJECTED`.
- Integration `WAITING_FOR_PLC_EXECUTOR`.
- ACK `NOT_SENT`.
- Execution `NOT_STARTED`; completion `UNKNOWN`.
- Danh sách validation blockers.

Dashboard chỉ render các trường này. Không có nút Motion, resend, reset epoch/lease hoặc source2 enable. Historical SIMULATION/ENDED vẫn tách khỏi REAL camera telemetry.

Mỗi canonical session hoàn tất ghi `motion_jobs.jsonl` và `motion_lifecycle.jsonl`; integration summary ghi số Motion Jobs và `SHADOW_ONLY`. Đây là local audit artifact, không phải PLC execution evidence.

## Interface proposal cho PLC AUTO Executor

PLC specialist cần phát hành một contract versioned, hash-bound và device map được GX review cho:

1. Executor contract version và supported source/schema.
2. Atomic intake snapshot gắn `epoch + lease + sequence + payload integrity + immutable job handle`.
3. Queue capacity, BUSY/FULL/NOT_READY và ownership của slot.
4. State snapshot riêng cho RECEIVED, ACCEPTED, EXECUTING, DONE, FAULT, EXPIRED/CANCELLED.
5. Mỗi state phải echo identity đủ để PC correlate; ACK V2 hiện tại không được tái diễn giải thành execution.
6. AUTO/MANUAL axis ownership, readiness, homed/interlock/safety và rule chống đồng sở hữu trục.
7. Completion evidence cho pick/place và class-OK passage; không dùng timer làm DONE.
8. Epoch rotation, PLC restart, late completion, duplicate/conflict và reconnect reconciliation.
9. Timeout/uncertain policy: same identity chỉ reconcile; không implicit replay/motion.
10. Unit/frame contract cho MACHINE/TCP XYZ, tool revision, destination box và deadline.

Không cấp địa chỉ PLC mới trong tài liệu này. Cho đến khi contract trên được duyệt, source2 và production writer giữ `BLOCKED`.

## Test offline

Coverage mới:

- Version/serialization, deterministic identity và immutable payload digest.
- Dedup/conflicting duplicate và restart recovery.
- Calibration/encoder/target/PLC/executor fields thiếu đều fail-closed.
- Epoch correlation mismatch bị từ chối.
- ACK khác EXECUTING và DONE; DONE cần completion evidence.
- TIMEOUT/UNCERTAIN không auto resend hoặc tự thành DONE.
- Partial JSONL bị phát hiện.
- Synthetic lifecycle chỉ nhận SIMULATED_TEST.
- Canonical status và Dashboard hiển thị shadow lifecycle nhưng write/motion/dispatch false.

Regression phải tiếp tục bao phủ Q2 queue/atomic status, Q3 Pick Target, Q4 conveyor shadow, Candidate/Quality/Gateway và camera/PLC single-owner. Không dùng test synthetic để tuyên bố PLC hardware executor PASS.

Kết quả closeout: **142 Python PASS, 1 expected OpenCV skip; 97 Dashboard DOM PASS**. Python compile và `git diff --check` PASS. Một invocation ban đầu theo package name gặp hai lỗi import helper cũ (`test_job_observation`, `test_job_candidates`); chạy lại với `tests` trên import path đạt đầy đủ 142 tests. Không có Camera/PLC/network/hardware test.

Kết quả closeout: **142 Python PASS, 1 expected OpenCV skip; 97 Dashboard DOM PASS**. Python compile và `git diff --check` PASS. Một invocation ban đầu theo package name gặp hai lỗi import helper cũ (`test_job_observation`, `test_job_candidates`); chạy lại với `tests` trên import path đạt đầy đủ 142 tests. Không có Camera/PLC/network/hardware test.

## Blocker trước Motion Job thật

1. Product recipe APPROVED và QualityResult nghiệm thu thật.
2. Physical calibration VALIDATED cùng BOARD→MACHINE/TCP/Z registration.
3. Verified tool/TCP revision và destination frames.
4. Encoder-at-capture latch, epoch và Camera↔PLC clock mapping/uncertainty.
5. Belt scale/sign/datum và target expiry policy nghiệm thu.
6. PLC AUTO Executor contract/device map/GX compile+simulation+hardware acceptance.
7. Receiver readiness và durable RevD Sequence 1 discrepancy được reconcile read-only; không resend.
8. Manual/AUTO ownership và safety interlocks được PLC/hardware chứng minh.

## Next step duy nhất

Gửi phần **Interface proposal cho PLC AUTO Executor** cho nhóm PLC. Nhóm PLC trả lại một versioned executor status/device contract có identity correlation và trace GX Simulator2. PC chỉ map contract đó vào adapter hiện hữu sau review; không mở source2/write trước bước này.

## 2026-11-04 — Executor v3 mock extension

Executor v3/build 20261104 được tích hợp ở mức normalized MOCK/NO_WRITE. Mapping
PLC tách khỏi numeric QualityResult: OK1→PASS_THROUGH, MISSING2→BOX1,
WRONG_MODEL4→Executor3/BOX2, BROKEN3→Executor4/BOX3. Chi tiết, boot HOLD 310 và
artifact validation nằm tại `Documentation/WEB_SCADA_PLC_AUTO_EXECUTOR_V3.md`.
Production dispatch vẫn BLOCKED; chưa có approved v3 wire CRC/device/status
identity contract hoặc AUTO Job DONE hardware acceptance.

## 2026-11-04 — Executor v3 mock extension

Executor v3/build 20261104 được tích hợp ở mức normalized MOCK/NO_WRITE. Mapping
PLC tách khỏi numeric QualityResult: OK1→PASS_THROUGH, MISSING2→BOX1,
WRONG_MODEL4→Executor3/BOX2, BROKEN3→Executor4/BOX3. Chi tiết, boot HOLD 310 và
artifact validation nằm tại `Documentation/WEB_SCADA_PLC_AUTO_EXECUTOR_V3.md`.
Production dispatch vẫn BLOCKED; chưa có approved v3 wire CRC/device/status
identity contract hoặc AUTO Job DONE hardware acceptance.
