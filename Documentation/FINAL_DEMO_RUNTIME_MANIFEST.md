# FINAL DEMO RUNTIME MANIFEST

Baseline: 2026-10-30. Startup mode mặc định: `LOCAL_REAL_READ_ONLY`.

Manifest này phân loại workspace để demo; không xóa, di chuyển hoặc đổi tên file hiện có. Trạng thái hardware sau launcher vẫn là **OPERATOR_ACCEPTANCE_PENDING** cho đến khi operator chạy phiên 60 giây.

## REQUIRED_RUNTIME

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| Unified launcher | `START_BLISTER_SYSTEM.ps1` | Preflight, ownership, start/stop, health và session logs |
| Process ownership | `scripts/launcher_process_ownership.ps1`, `core/launcher_identity.py` | Identity v2 xác minh approved venv + Windows base redirector, wrapper/actual interpreter ancestry và cleanup exact launcher-owned process tree |
| Official GUI | `RUN_BLISTER_SYSTEM.py` | START/STOP/status/Web/logs; client của một PowerShell lifecycle owner |
| Backend launcher | `scripts/start_scada_backend.ps1` | Entry point FastAPI Local đã duyệt |
| Backend | `backend/main.py` | Authenticated Web SCADA/API |
| Web UI | `dashboard/` | Overview, Vision, canonical integration |
| Vision entrypoint | `run_vision.py` | Manual không cờ giữ GUI Idle; LOCAL launcher dùng GUI auto-live; REMOTE dùng headless |
| Vision owner | `vision/standalone.py`, `vision/standalone_session.py` | Một Camera/YOLO/tracker owner |
| Canonical runtime | `vision/canonical_runtime.py` | Observation→Quality→Candidate→blocked Gateway + PLC READ |
| Status publisher | `core/atomic_status.py` | Single writer, atomic JSON, Windows retry/recovery |
| PLC READ adapter | `gateway/plc/mc_udp.py` | MC 0401 reader hiện hữu; không có launcher write path |
| READ poller | `scripts/phase09e_observability.py` | Reused allowlist worker; Phase09E CLI không được launcher start |
| Gateway contracts | `gateway/job_candidates.py`, `gateway/job_gateway.py` | Candidate/ledger/dedup, dispatch khóa |
| Motion Job shadow | `gateway/motion_job.py` | Versioned dry-run contract/lifecycle; simulator-only fixture; không PLC transport |
| One-shot Mailbox TEST | `scripts/phase09f_mailbox_v2_test.py` | DRY_RUN mặc định; source1 TEST; live cần package+approval và chỉ một attempt |
| Mailbox TEST Web status | `backend/mailbox_test_status.py` | Read-only authenticated view; ACK không phải Job DONE |
| Backend environment | `venv/` | FastAPI/PostgreSQL runtime |
| Vision environment | `D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env` | Python đã operator duyệt |

## REQUIRED_CONFIG

| Cấu hình | Trạng thái |
|---|---|
| `.env` | Local secret PostgreSQL/Web config; không đưa vào Git hoặc log |
| `.env.example` | Template, không phải credential runtime |
| `vision/config/detection_roi_v1.json` | ROI cố định đã duyệt; launcher không sửa |
| `vision/config/product_recipes/blister_live_2x5_draft_20261029.json` | PROPOSED; production Quality vẫn khóa |
| `D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt` | Model cố định; launcher chỉ kiểm tra tồn tại/import |
| Phase09D READ allowlist | D200, D270, D1100–D1115, D1480–D1483, D3080–D3082 |

PostgreSQL không có Compose file trong project. Launcher thực hiện `SELECT 1` rồi rollback; không tự start container, migrate hoặc restore backup.

## OPTIONAL_SERVICES

| Thành phần | Đường dẫn/điều kiện | Quy tắc |
|---|---|---|
| Cloudflare Quick Tunnel | `deploy/cloudflare/compose.quick-tunnel.yml` | Không bật mặc định; URL thay đổi và cần Origin review riêng |
| Ollama | Cấu hình `BLISTER_OLLAMA_*` | AI assistant optional; không cần cho YOLO/Quality |
| Email worker | `notifications/` | Process riêng; launcher không start |
| Vision V0 HTTP publisher | `vision/basler_bridge.py`, `vision/observation_publisher.py` | Compatibility/legacy opt-in; canonical preview hiện là nguồn demo |

## TEST_ONLY

- `tests/` và các fake/manual workers trong test.
- `gateway/main.py`: pipeline simulation/FakePLC cũ; launcher **không import hoặc start**.
- `gateway/plc/result_mailbox_sim.py` và Phase09C TEST fixtures.
- `scripts/phase09b_*`, `scripts/phase09c_gateway.py`, `scripts/plc_integration_preflight.py`.
- Replay/dataset fixtures và mock RevC diagnostics.

## LEGACY

- Phase09E standalone CLI là diagnostic sidecar cũ; không dùng đồng thời với canonical `run_vision.py`.
- Vision V0 external ingest/publisher cũ không còn cần để Overview nhận canonical LIVE telemetry.
- Các script communication/calibration/recording theo phase là công cụ kỹ thuật, không phải entrypoint demo.
- `Database_Backup/` là backup lịch sử, launcher không restore.

## DOCUMENTATION

- `Documentation/REAL_INTEGRATION_STATUS_FIX_ACCEPTANCE.md`: WinError 5 và unified Web.
- `Documentation/REAL_CAMERA_PC_PLC_WEB_ACCEPTANCE.md`: canonical integration baseline.
- `Documentation/PHASE09D_REAL_MC_READ_ACCEPTANCE.md`: MC READ thật.
- `Documentation/PRODUCT_RECIPE_V1_DRAFT.md`: recipe chưa approved.
- `PROJECT_CONTEXT.md`, `Documentation/FIX_PROGRESS.md`: trạng thái mới nhất và giới hạn.

## GENERATED_ARTIFACTS

| Đường dẫn | Nội dung | Chính sách stop |
|---|---|---|
| `.runtime/system_launcher/run-*` | Mỗi launcher session và stdout/stderr | Giữ lại |
| `.runtime/system_launcher/active.json` | PID ownership và safety state | Đổi STOPPED, không xóa |
| `.runtime/system_gui/run-*` | Coordinator console log của GUI | Giữ lại |
| `.runtime/canonical_runtime/` | Status, preview và session evidence | Giữ lại |
| `.runtime/vision_standalone/sessions/` | Frames/ledger Vision | Giữ lại |
| `.runtime/mailbox_v2_test/` | Frame preview, one-shot ledger và Web status | Giữ lại; không xóa để gửi lại transaction |
| Gateway lifecycle JSONL/SQLite | Candidate journal/dedup | Không xóa/reset |
| PostgreSQL production/history | SCADA records | Launcher không ghi ngoài backend bình thường, không reset |

## Runtime ownership và fail-closed

- `launcher.lock`: ngăn hai launcher session.
- `vision_standalone/owner.lock`: ngăn camera owner thứ hai.
- `plc_readonly/owner.lock`: ngăn poller thứ hai.
- `active_status.json.writer.lock`: một authoritative status writer.
- Backend port 8000 có owner khác nhưng trả đúng endpoint thì được reuse và không bị launcher stop.
- Actual Vision interpreter tự ghi token/session/PID/executable vào per-session `vision.process.json`. Stop chỉ dùng launcher ownership cùng exact PID, start time, path và verified ancestry; PID reuse hoặc process ngoài launcher không bị kill.
- PLC disconnected không dừng Web/Camera; status hiển thị DISCONNECTED và readiness riêng. PLC WRITE, source2 dispatch và AUTO Motion luôn disabled.
- Launcher không tự chạy Mailbox TEST. Runner riêng vẫn BLOCKED nếu thiếu live-monitor handoff, specialist approval hoặc exact operator confirmation.
- `RUN_BLISTER_SYSTEM.py` là entrypoint operator; `START_BLISTER_SYSTEM.ps1` vẫn là lifecycle owner duy nhất. Không có orchestration tree thứ hai.
- LOCAL dùng `pythonw.exe` cùng approved Vision environment để mở GUI hiện hữu không kèm console; GUI và canonical sink chia sẻ đúng một `VisionSession`. REMOTE tiếp tục headless.
- `REMOTE_REAL_READ_ONLY` là explicit opt-in. Tunnel URL được khám phá theo session; security/health không đạt sẽ DEGRADED.
- Launcher không tự chạy Mailbox TEST. Runner riêng vẫn BLOCKED nếu thiếu live-monitor handoff, specialist approval hoặc exact operator confirmation.

## Acceptance còn lại

Operator đã báo baseline headless đạt REAL camera/PLC READ/Web RUNNING. GUI auto-live mới chỉ được kiểm chứng offline/mock; cần một lần LOCAL START→STOP→START trên máy thật để xác nhận cửa sổ Vision, cùng Object UID trên Web và camera được release, không dùng kết quả mock làm hardware PASS.
