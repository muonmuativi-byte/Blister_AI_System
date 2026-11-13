# Web SCADA Final Demo Acceptance

Ngày closeout offline: 2026-11-03. Baseline này dành cho demo giám sát read-only. Không có thao tác Camera/PLC/Launcher, PLC WRITE, Mailbox transaction, production dispatch hoặc motion trong lần closeout này.

## Kết luận acceptance

| Hạng mục | Kết quả | Bằng chứng và giới hạn |
|---|---|---|
| Launcher PID ownership | **PARTIAL** | Wrapper và actual Vision interpreter đã tách identity; actual interpreter tự công bố PID, creation time, executable, launcher session và token. Graceful/early-exit/stale/unowned/hung/restart tests PASS. Forced fallback trên Vision hardware treo chưa được operator nghiệm thu. |
| Web SCADA UI/DOM | **PASS OFFLINE / HARDWARE VISUAL PARTIAL** | 97 DOM tests PASS cho HOME, OVERVIEW, PRODUCTION, VISION, EVENTS, ALARMS, HISTORY và các nhãn fail-closed. Phiên Q4 chứng minh canonical data thật; chưa có screenshot/DOM capture hardware mới trong closeout này. |
| PLC RevD readiness reconciliation | **PENDING READ-ONLY EVIDENCE** | Q4 MC READ communication PASS. Runtime đọc epoch/lease và ACK toàn zero nên hiển thị `NOT_READY_ZERO_EPOCH_LEASE` / `ALL_ZERO_UNVERIFIED`. Durable one-shot ledger cục bộ kết thúc `UNCERTAIN_PLC_EPOCH_CHANGED`, khác với xác nhận Physical PASS do operator bàn giao. Không resend Sequence 1. |
| Phase09F regression | **PASS** | Ba test drift đã cập nhật theo contract RevD hiện tại: paths/hash inputs, approval fields và OS exclusive writer lock. 7/7 Phase09F tests PASS. Sender/protocol không đổi. |

## Tính năng đã triển khai

- Một launcher lifecycle owner: `RUN_BLISTER_SYSTEM.py` điều khiển `START_BLISTER_SYSTEM.ps1`.
- Một VisionSession sở hữu Basler/YOLO/tracker/canonical runtime; launcher không start `gateway.main` hoặc FakePLC.
- Canonical bounded queue capacity 8, NEWEST_REJECTED fail-closed, sticky/root error và terminal evidence giữ nguyên.
- Atomic status publisher, per-session/global status, preview và Web SCADA dùng cùng canonical source.
- PLC MC read-only polling cho machine/readiness/mailbox ACK/epoch/lease và D400–D401.
- Pick Target read-only có UID, frame, pixel point, calibration identity và reason codes.
- Q4 conveyor shadow hiển thị D400 current/delta và BOARD diagnostic riêng, luôn khóa motion khi chưa đồng bộ.
- Gateway candidate/ledger/dedup vẫn ở trạng thái holding; PLC write, auto dispatch và motion đều disabled.

## Hardware PASS và Offline PASS

Hardware evidence hiện có:

- Q2 Basic Stability: 497.557 s, 3887/3887 snapshots accepted, queue max 1, overflow 0.
- Q4: 1270 Basler frames trong 170.778 s; 1056/1056 PLC responses có MC end code 0; 171 D400 samples decode signed32; queue max 7/8, overflow 0.
- Q4 chứng minh D400 thay đổi khi operator cho băng tải chạy. D400 vẫn chỉ là QD75 Axis4 diagnostic; chưa chứng minh encoder belt synchronized hoặc mm/count vật lý.
- PLC write, motion command và production dispatch đều false trong evidence canonical được audit.

Offline evidence của closeout:

- 63 focused Python tests PASS, 1 expected skip do OpenCV chỉ có trong Vision environment.
- 24 Vision Standalone tests PASS trong approved Vision Python.
- 97 Dashboard DOM tests PASS.
- LOCAL launcher ValidateOnly PASS và xác nhận không start database/network/camera/PLC/backend/browser/Vision.
- Python compile và PowerShell parser PASS.
- Monolithic project-env discovery đi qua 106 tests rồi dừng tại import `cv2` của calibration suite; đây là environment partition đã biết, không phải Phase09F/source failure. Vision tests được chạy bằng Vision environment riêng.

## Web SCADA demo contract

Web hiển thị các trang HOME, OVERVIEW, PRODUCTION, VISION, EVENTS, ALARMS và HISTORY trong cùng authenticated shell. Với canonical REAL LIVE, operator phải thấy:

- Camera source `REAL_LIVE`, Camera STREAMING, inference/frame progress và confirmed Object UID.
- Pixel pick point lấy từ bbox evidence thật.
- Calibration ID `9b9d6c46-b2a3-426b-b618-c633b9e94244` ở trạng thái UNVALIDATED.
- `diagnostic_board_xy_estimate` có nhãn `PROVISIONAL_UNVALIDATED`.
- D400–D401 mang nhãn QD75 Axis4 diagnostic; delta raw/diagnostic chỉ có khi sample hợp lệ.
- Conveyor shadow INVALID/UNSYNCHRONIZED, `encoder_at_capture=null`, không có belt displacement đã nghiệm thu.
- Quality `NOT_EVALUATED`, recipe `PROPOSED`, Gateway `HOLDING_INVALID_CANDIDATES` và dispatch disabled.
- PLC communication và PLC readiness là hai trạng thái riêng.

Header historical `SIMULATION / ENDED` và Latest Recorded Product là dữ liệu lịch sử. Chúng không được dùng làm machine run thật hoặc kết quả quality live.

## START/STOP chính thức

Từ Windows PowerShell tại `D:\Blister_AI_System`:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -B .\RUN_BLISTER_SYSTEM.py
```

Chọn `LOCAL_REAL_READ_ONLY`, xác nhận Pylon Viewer/camera reader khác đã đóng, rồi bấm **START SYSTEM** một lần. Dùng **STOP SYSTEM** để coordinator yêu cầu VisionSession stop, release camera và cleanup chỉ các process launcher-owned. STOP SYSTEM không phải Emergency Stop.

Prerequisites: approved Vision Python/model/ROI tồn tại; camera serial đúng và không bị owner khác giữ; Ethernet PLC hoạt động nếu cần telemetry; backend/PostgreSQL đáp ứng preflight. PLC mất kết nối không được biến thành READY; Web tiếp tục ở DEGRADED/DISCONNECTED.

## Operator demo checklist

1. Chạy LOCAL_REAL_READ_ONLY ít nhất 60 giây; kiểm tra Backend UP, Camera STREAMING, Canonical RUNNING và PLC MC READ CONNECTED/fresh.
2. Trên Vision GUI ghi Object UID, frame ID, pixel pick point. Trên Web VISION đối chiếu đúng UID/frame/pixel từ cùng canonical status.
3. Kiểm tra BOARD có đúng calibration ID và nhãn `PROVISIONAL_UNVALIDATED`; World/TCP unavailable, target/motion invalid.
4. Nếu băng tải được nhóm PLC/Motion cho phép chạy độc lập, đối chiếu D400/D401 raw thay đổi ở PLC và Web tại timestamp gần nhau. Không gọi delta đó là encoder-at-capture hoặc belt mm.
5. Kiểm tra Quality NOT_EVALUATED, recipe PROPOSED, Gateway HOLDING, PLC WRITE=False, Motion=False, Dispatch=False.
6. STOP; xác nhận terminal state, camera release, actual interpreter và wrapper đều hết. START lại một lần để xác nhận không duplicate owner.

## Launcher ownership contract

`Start-Process` PID được lưu riêng là `vision_wrapper`. Actual interpreter ghi atomic `vision.process.json` gồm random token, launcher session, PID, Python executable, state và terminal error. Coordinator chỉ nhận identity khi executable, session, token, PID start time và wrapper ancestry cùng khớp.

STOP ưu tiên stop-file và `VisionSession.stop()`. Hung fallback chỉ duyệt descendants bằng Windows Toolhelp snapshot, exact PID/start time/path và launcher ownership; không kill theo tên. Early exit đọc terminal identity để giữ error cụ thể thay vì báo `CANONICAL_RUNTIME_ERROR` trống. Hardware test của forced fallback vẫn còn thiếu, nên ownership chưa được chốt FIXED ở cấp máy thật.

## RevD readiness và durable ledger

Read-only mapping hiện có phân biệt đúng:

- D400–D401: current Axis4 feedback diagnostic, signed32 LOW-word first.
- Epoch/lease all zero: `NOT_READY_ZERO_EPOCH_LEASE`.
- D1100–D1115 all zero: `ALL_ZERO_UNVERIFIED`.
- Missing/stale snapshot: không được coi là all-zero read thật.

Artifact `.runtime/mailbox_v2_test/one_real_transaction_ledger.jsonl` ghi Sequence 1, ba write datagrams và terminal `UNCERTAIN_PLC_EPOCH_CHANGED`; `active_status.json` ghi `ack_valid=false`, `ACK UNKNOWN`, `STOP — RECONCILIATION REQUIRED`. Điều này không khớp mô tả Physical PASS do operator bàn giao. Durable ledger phải giữ nguyên; không phát lại Sequence 1. PLC specialist cần cung cấp read-only receiver/ACK/epoch evidence gắn đúng transaction identity để reconcile.

## Giới hạn và deferred work

- Calibration cũ UNVALIDATED; BOARD chỉ provisional. Chưa có BOARD→MACHINE/TCP, Z/tool offset hoặc verified pick point.
- D400 là Axis4 servo/module feedback. Chưa có exposure latch, encoder epoch, Camera↔PLC clock mapping, belt scale/sign/datum hoặc slip model.
- Quality recipe chưa APPROVED; không có production quality-valid candidate.
- PLC AUTO Executor đang phát triển độc lập. Mailbox receipt ACK không phải EXECUTING, Motion DONE hoặc Job DONE.
- Forced cleanup hardware và một complete START→STOP→START acceptance sau ownership change chưa chạy.
- RevD Sequence 1 local ledger còn UNCERTAIN và receiver readiness ở Q4 là not ready.

## Điều kiện bàn giao cho PLC AUTO Executor

Trước Motion integration cần contract versioned cho Object UID/job identity, capture frame/timestamp, encoder-at-capture+epoch, clock uncertainty, calibration/frame transform, TCP/tool offset, target expiry, PLC readiness/interlocks, receipt ACK/EXECUTING/DONE tách biệt, idempotent recovery và reconciliation. Mọi điều kiện validity phải fail-closed. Không dùng provisional BOARD hoặc current D400 làm motion target.

## Recovery read-only

- Camera mất: Web phải chuyển OFFLINE/STALE và xóa live UID/target; STOP launcher, đóng owner ngoài launcher, rồi START lại. Không kill process ngoài launcher.
- PLC mất: giữ Web/Camera hoạt động DEGRADED, hiển thị PLC DISCONNECTED/readiness unavailable; khôi phục Ethernet/PLC theo quy trình operator rồi chờ fresh MC reads. Không tự ghi epoch/lease, reset receiver hoặc resend transaction.

## Working tree và baseline staging

Working tree chứa thay đổi của nhiều phase. Không dùng `git add -A`. Danh sách baseline cần review/stage tường minh:

**Runtime/source:** `RUN_BLISTER_SYSTEM.py`, `START_BLISTER_SYSTEM.ps1`, `run_vision.py`, `scripts/launcher_process_ownership.ps1`, `core/launcher_identity.py`, `core/atomic_status.py`, `vision/standalone.py`, `vision/standalone_session.py`, `vision/canonical_runtime.py`, `vision/pick_target.py`, `vision/conveyor_tracking.py`, `vision/job_observation.py`, `vision/quality_decision.py`, `vision/product_recipe.py`, `gateway/job_candidates.py`, `gateway/job_gateway.py`, `gateway/plc/mc_udp.py`, `gateway/plc/axis4_encoder.py`, `gateway/plc/result_mailbox.py`, `backend/main.py`, `backend/integration_status.py`, `backend/vision_preview.py`, `backend/mailbox_test_status.py`, `dashboard/index.html`, `dashboard/dashboard.js`, `dashboard/style.css`.

**Tests:** `tests/test_launcher_process_ownership.py`, `tests/test_system_launcher.py`, `tests/test_python_system_launcher.py`, `tests/test_phase09f_mailbox_v2_test.py`, `tests/test_atomic_status.py`, `tests/test_canonical_runtime.py`, `tests/test_pick_target.py`, `tests/test_conveyor_tracking.py`, `tests/test_phase09e_observability.py`, `tests/test_vision_standalone.py`, `tests/test_vision_preview.py`, `tests/dashboard.test.cjs`.

**Documentation:** `PROJECT_CONTEXT.md`, `Documentation/FIX_PROGRESS.md`, `Documentation/FINAL_DEMO_RUNTIME_MANIFEST.md`, `Documentation/FINAL_DEMO_START_STOP.md`, `Documentation/PHASE_Q2_CANONICAL_STABILITY_CLOSEOUT.md`, `Documentation/WEB_SCADA_Q3_PICK_COORDINATE_FOUNDATION.md`, `Documentation/WEB_SCADA_Q4_CONVEYOR_TRACKING.md`, `Documentation/WEB_SCADA_FINAL_DEMO_ACCEPTANCE.md`.

Review source history trước khi stage vì nhiều file hiện untracked nhưng chứa công việc đã PASS từ các phase trước. Checkpoint được đề xuất sau operator acceptance: `web-scada-demo-baseline-2026-11-03`. Chưa commit/tag/push.

Không đưa vào Git: `.env`, credentials, `venv/`, model weights, `.runtime/**`, lock/temp/cache, database/live backup và local screenshots có dữ liệu nhạy cảm. Durable Mailbox ledger và hardware session artifacts phải được giữ tại máy/backup nghiệm thu có hash; không stage chung với source chỉ để tạo checkpoint.

## Một acceptance test cuối

Chạy một chu kỳ duy nhất `START → >=60 s → STOP → START → >=60 s → STOP` ở LOCAL_REAL_READ_ONLY. Trong cả hai lần, đối chiếu cùng UID/frame/pixel giữa Vision GUI và Web, BOARD vẫn PROVISIONAL, D400 fresh, readiness đúng evidence, write/motion/dispatch false; sau mỗi STOP xác nhận actual interpreter, wrapper, camera owner và launcher-owned backend đều đã cleanup. Test này chốt Web SCADA Demo Baseline; không chốt Motion readiness.
