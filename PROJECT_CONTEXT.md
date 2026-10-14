# Blister AI System — Ngữ cảnh bàn giao

Cập nhật: 2026-10-14 (Asia/Saigon).

Last context reconciliation: 2026-10-14 (Asia/Saigon), S-V0.3 final review and operator acceptance.

Context reconciled from source baseline: `af36758d2399398687a3be8f6d8e09f0ba9c183d`, plus S-V0.3 changes described below. Git/source must be re-verified before treating status statements as current.

## Project state authority

- Git và source hiện tại là nguồn sự thật cho trạng thái implementation; `PROJECT_CONTEXT.md` và `Documentation/FIX_PROGRESS.md` là tài liệu handoff và có thể bị stale.
- Trước khi dùng một trạng thái trong context như trạng thái hiện tại, kiểm tra `git status`, `git log` gần nhất và source/file thực tế khi cần.
- Nếu Git/source mâu thuẫn với context, xác minh implementation rồi cập nhật tài liệu; không revert code chỉ để khớp context cũ.

## 2026-10-14 — S-V0.3 OPERATOR ACCEPTED / FINAL REVIEW PASS

- Operator confirms Basler acA1300-30gm + YOLO26n, REAL annotated Overview images, Vision observations and restored preview after freeze/STALE fix. Accepts approximately 2–5 displayed FPS; no further speed optimization. This is operator evidence, not an agent-run camera test. Earlier pending-retest/uncommitted notes below are historical checkpoint records.
- Commit checkpoint: `feat: integrate basler vision live preview into scada`. Scope is S-V0.3 only; existing separate calibration work and its shared-document sections remain uncommitted. No camera/PLC access or runtime edits during final review.
- Re-run: focused Vision 77 PASS; full discovery 297 = 273 PASS + 24 unrelated calibration SKIP (backend venv lacks OpenCV), 0 FAIL/ERROR; JS 92 PASS; worker offline doubles 5/5 PASS; AST 96 S-V0.3 Python files (+4 pending calibration files), syntax/pip/diff checks PASS.
- External `basler_yolo.py` and its `.s-v0.3-before.bak` are outside Git; verified hashes and reproducible unified diff are recorded in `Documentation/VISION_V0_LIVE_PREVIEW.md`. Neither worker nor best.pt is included as a repository artifact. Preview remains local, one backend worker, bounded 5 FPS, original TTL and latest-only frames; DETECTED is not QUALITY_OK.
- Next checkpoint CAM-CAL-01: fixed camera at conveyor entrance; operator reports original 1280×960 checkerboard image and OpenCV detection of 15×9 inner corners; cells reported 6×7 mm. Confirm which dimension maps to each axis and actual printed measurements; do not assume square cells. No absolute gantry coordinates or camera→machine transform verified. PLC Device Map FROZEN; Digital Twin remains end-of-project work. No calibration implementation in this commit.

## 2026-10-13 — S-V0.3 stable 5 FPS preview recovery (UNCOMMITTED)

- User decision: stop 8–10 FPS optimization; stable 5 FPS configuration, 2–4 displayed FPS acceptable. Shared Python default and `.env.example` now 5; browser interval is >=200 ms, never automatically increases from a faster server hint. Operator must restart A/B with explicit FPS=5; .env and running processes untouched.
- Proven frontend defect: early fractional timer wakeup cleared the timer then returned before `previewNext`, leaving no scheduled GET. Fixed rounding/minimum delay and rearm-on-early-return. The regression failed before the fix and passed afterwards. Original frame TTL/security/429 backoff remain; no architecture rewrite.
- Verified all 11 files in `.runtime/preview-performance-before/`; partial source/test/config backup, not a full project snapshot. No files restored because the narrow defect was reproduced and fixed; no current integration contracts discarded. Old preview used recurring 250 ms polling plus completion delay; historical REAL usability is operator evidence.
- Offline checks: Vision 77 PASS, full Python 273 PASS / 0 FAIL / 0 ERROR, JS 92 PASS / 0 FAIL, AST 96 files, JS syntax/diff checks PASS. New tests drive 60 simulated seconds of timer-driven image/revision updates and failure recovery; ASGI doubles verify 300 paired frames at 5 FPS and TTL expiry.
- REAL continuous preview remains pending operator 60-second retest. Exact A/B commands and acceptance: `Documentation/VISION_V0_LIVE_PREVIEW.md`. No camera/PLC execution, model modification, DB change, dependency change, commit/tag/push.

## 2026-10-13 — S-V0.3 preview 429 stability (UNCOMMITTED)

Historical step; stable defaults and timer fix are recorded above.

- Resumed actual HEAD `af36758`, preserving 15 modified + 8 untracked S-V0.3 files. The rejected frontend edit was absent (byte-identical to its pre-edit backup); the preceding backend token-bucket patch was already present. No reset/restart/hardware execution.
- Fixed false camera OFFLINE on GET 429: retain only the original still-fresh frame/source with RATE_LIMITED warning; transport errors remain TRANSPORT_ERROR. Original TTL still expires to STALE, duplicate 200 never renews age, actual camera OFFLINE/ERROR and auth denial clear immediately. One in-flight GET/decode and all existing security/observation/WebSocket contracts remain.
- GET quota now refills at configured FPS with capacity two for arrival jitter; four session leases/four sends remain. Tabs share one session budget and may still encounter legitimate 429. POST limiter unchanged. Server reason enum + Retry-After drive bounded diagnostics/backoff; unknown reason stays UNKNOWN. Reset during pending GET/decode preserves measurement ownership, not freshness.
- User-described screenshot shows 200, not 429: the actual earlier 429 response detail/cause remains NOT VERIFIED. No measured post-fix camera FPS/latency claim. Operator A/B restart and retest instructions: `Documentation/VISION_V0_LIVE_PREVIEW.md`.
- Checks: Vision 76 PASS; full Python 272 PASS / 0 FAIL / 0 ERROR; JS 90 PASS / 0 FAIL; AST 96 Python files, both JS syntax checks, pip check and diff check PASS. No dependency, camera worker/model, PLC, database or Digital Twin change in this follow-up. No commit/tag/push.

## 2026-10-13 — S-V0.3 bounded preview performance optimization (UNCOMMITTED)

Historical step: its GET minimum-gap policy below is superseded by the preview stability section above.

- Operator reports REAL/LIVE annotated Overview frames and repeated preview POST 202 after correcting A/B configuration. This supersedes the earlier NO_DATA blocker; it is operator evidence, not an agent-run camera test. Camera was not started/restarted by this work.
- Confirmed source bottlenecks: 250 ms browser interval plus another 250 ms after completion; publisher also added 200 ms after POST completion. Replaced by single-flight start-to-start scheduling and one latest pending publisher packet. Bridge preserves nominal cadence across camera-frame quantization, without catch-up after a stall. No catch-up queue; hidden/logout/navigation abort, 1.5 s GET/decode deadline, 5 s freshness, same-frame pairing and NOT_EVALUATED remain.
- Coordinated BLISTER_VISION_PREVIEW_FPS defaults to 8, allows 1..10; set identically in backend/worker. Browser gets bounded cadence from authenticated response header. Server retains 4 viewers/4 sends with 20% arrival-jitter margin (guard max 10 requests/s at 8 FPS, 12.5/s at 10 FPS); worker/browser normal cadence never exceeds selected FPS. 429 Retry-After honored with bounded backoff. No Auth bypass, DB migration/frames, PLC, model, taxonomy or Product_ID changes.
- Optional fixed numeric worker aggregates every >=10 seconds; browser cameraPreviewDiagnostics() exposes measured GET/decode/unique DOM frame commits and callback-to-display age. No per-frame logs/secrets. This is not sensor exposure-to-photon latency; exact YOLO completion time and physical display refresh remain unmeasured.
- Synthetic OpenCV-only benchmark: 30 measured frames per fixture, 1280x960 to 960x720, quality 75: flat mean/max 3.671/5.316 ms, 11,427 bytes; noise mean/max 6.630/10.527 ms, 319,229 bytes. No camera/model imports. Existing JPEG quality, dimensions and byte cap retained. Real 8/10 FPS BEFORE/AFTER remains NOT MEASURED; operator measurement required.
- Final offline verification after optimization: Vision 74 PASS + realtime 20 PASS; full Python 270 PASS / 0 FAIL / 0 ERROR; JS 84 PASS / 0 FAIL; AST 96 files, both JS syntax checks, pip check and git diff --check PASS. External worker 5/5 smoke scenarios PASS with camera/model/network doubles and real OpenCV synthetic JPEG only. best.pt and external worker SHA-256 unchanged. No physical camera execution or live performance claim.
- Pre-optimization bytes of 11 changed source/test/config files preserved in ignored `.runtime/preview-performance-before/`. No rollback from committed HEAD (would discard pending S-V0.3). Exact A/B commands, 5 FPS conservative rollback, full backup rollback and timing interpretation are in Documentation/VISION_V0_LIVE_PREVIEW.md. No commit/tag/push.

## 2026-10-13 — S-V0.3 WS / NO_DATA runtime diagnosis (UNCOMMITTED)

- Preserved all pending S-V0.3 work on HEAD `af36758d2399398687a3be8f6d8e09f0ba9c183d`. No runtime algorithm, external worker, .env, PLC, database schema or Product/quality contract changed in this follow-up.
- Actual repo venv already contains websockets 17.2 (package filesystem timestamp 14:55:33 local), uvicorn 0.52.4, Python 3.14; wsproto absent. Config.load selects WebSocketsSansIOProtocol; `/ws/snapshot` resolves on the included realtime router. FastAPI lazy `_IncludedRouter` entries must not be mistaken for missing routes.
- One listening Uvicorn app process was observed (PID 5820, venv launcher parent 21572, started 14:56:48); launcher/child are not two backend workers. Live anonymous WS upgrade reaches Auth and returns HTTP 403, not 404. Old startup warnings were not captured; missing dependency in the OLD process remains a plausible explanation, not retrospectively proven. Current browser refresh recognizes MANAGER and opens Overview without a new WebSocket console error; authenticated HTTP 101 is still pending direct evidence.
- Confirmed NO_DATA configuration cause: actual backend and Basler worker startup environments have no ingest/publish enable flags or service credential. Worker has no repo PYTHONPATH. Backend guard directly returns 503 `Vision ingest disabled`; no accepted frame exists in its RAM store. OpenCV detection alone does not enable publishing. No shared nonempty credential was found (boolean comparison only; no secret printed).
- Added `websockets==17.2` to project requirements (already installed; no reinstall needed), plus one offline Uvicorn protocol regression. Operator A/B commands in `Documentation/VISION_V0_LIVE_PREVIEW.md` now explicitly select `--ws websockets-sansio`, one worker, local origin, shared DPAPI credential, and both opt-in flags. Only operator starts/restarts the camera.
- Checks: realtime 20 PASS, Vision 66 PASS, full Python 262 PASS / 0 FAIL / 0 ERROR; JS 77 PASS; AST 96 files, dashboard/preview syntax, pip check and diff check PASS. Tests use doubles; live inspection used loopback and existing browser authentication, no fabricated camera frame/DB record.
- Pending operator restart with corrected config, then capture actual preview POST 202, fresh REAL observation, valid image/Overview annotations and authenticated WS upgrade. No camera was started by the agent. No commit/tag/push.

## 2026-10-13 — S-V0.3 SOFTWARE READY FOR REAL CAMERA REVIEW (UNCOMMITTED)

- Baseline `af36758d2399398687a3be8f6d8e09f0ba9c183d`, initial tree CLEAN. Added opt-in bridge into existing external worker and authenticated latest-JPEG Overview preview; reused ObservationPublisher, V0 contract/RAM/auth and same FastAPI app. No second acquisition/inference loop. Detection/quality/Product_ID remain separate; no DB records/migrations/PLC/Gateway changes.
- Atomic observation + annotated image packet; max 512 KiB JPEG / 960×720, 64 KiB metadata, publisher 1–5 FPS (default 5), browser <=4 polls/s, one pending packet, 4 session viewers / 4 simultaneous media sends, bounded deadlines, five-second TTL. Local single-worker only; no tunnel/public media. Camera/Inference/producer loss never becomes 0/OK/NG.
- OVERVIEW stage diagram replaced by camera viewport; machine strip/latest recorded product kept. VISION V0 and Inspection statistics unchanged. HOME `#digital-twin-viewport` reserved for S-DT-01; no fake 3D or real axis synchronization. PLC Device Map/Mitsubishi remain FROZEN.
- External `basler_yolo.py` edited after byte-for-byte backup `basler_yolo.py.s-v0.3-before.bak`; exact diff reviewed. This external edit is NOT tracked by repo Git; backup/checksums/rollback described in `Documentation/VISION_V0_LIVE_PREVIEW.md`. best.pt checksum unchanged, no training/load/camera execution. External smoke strips worker imports and uses camera/model doubles plus real OpenCV on synthetic pixels.
- Final tests: focused Vision 66 PASS, full Python 261 PASS, JS 77 PASS, AST 96 repo files + external worker PASS, syntax/pip/diff PASS; 5/5 external offline worker scenarios PASS. No physical camera/PLC/network/service/DB access. Real browser/network E2E and camera smoke NOT TESTED; offline tests are not hardware evidence. Dependencies/.env unchanged.
- Next: operator reviews documented two-terminal local smoke commands and starts camera-only test when ready. No commit/tag/push; no S-DT-01/PLC phase started.

## Mốc trước — S-V0.2 Vision V0 SOFTWARE FINAL REVIEW PASS

- Reconciled from baseline HEAD `2b03a870de2c576118c7d709191771254df45eaa`; final review xác nhận đúng 18 tệp S-V0.2. Git/source vẫn là authority; không coi hash này là HEAD vĩnh viễn.
- **PLC Device Map / Mitsubishi integration FROZEN theo yêu cầu mới** trong khi operator viết lại Ladder. Không tiếp tục các next-step PLC ở lịch sử bên dưới. Bước tiếp theo S-V0.3: review điểm nối publisher vào worker ngoài repo; chưa được tự nối/chạy camera thật.
- Thêm contract detection-only `VisionObservationV0`, service-auth POST `/internal/vision/observations` mặc định disabled, latest RAM store, authenticated GET `/vision/observation`, publisher standard-library và vùng Detection Only trong trang Vision. Không đổi Inspection/Product_ID/OK-NG, simulator, Gateway, MC Reader hoặc database.
- WebSocket `/ws/snapshot` giữ auth/session/Host/Origin; typed Vision chỉ cho client opt-in subprotocol `vision-observation-v0.1`. Hai pending slots riêng, không starvation; legacy clients chỉ nhận snapshot gốc. Freshness/REST fallback và source camera độc lập collection; không renew dữ liệu cũ. Local mode, single worker, no Cloudflare ingest/multiworker claim.
- Đã đọc external `basler_yolo.py`, pyvenv.cfg và metadata/checksum `best.pt`; không sửa/copy/run. Checkpoint 5,438,725 bytes, SHA-256 `8dd19738476dcdb0101aa6e9f7b235f625fc3bda58f2c148569fc6bbc0d84cf5`. Static pickle-opcode metadata có yolo26n.yaml và names 0:Blister; không load model/GPU. Camera settings/FPS vẫn user-reported; chưa real smoke.
- Final offline checks: Vision **48 PASS**, full Python **243 PASS**, JS **72 PASS**, AST **90 files PASS**, JS syntax/pip/diff PASS. Tests dùng doubles; không camera/PLC/main DB/service thật. Dependencies/.env không đổi; không migration/DB writes. Final review chạy lại toàn bộ kết quả trên PASS, không sửa runtime/test. Commit chốt: `feat: add vision v0 observation pipeline for scada`; hash/trạng thái commit tra Git log. Không tag/push.
- Hướng dẫn cấu hình, reproduce offline demo, source evidence, integration seam vào worker ngoài repo và limitations: `Documentation/VISION_V0_INTEGRATION.md`. Worker attachment và REAL camera smoke là bước sau, cần review/authorization riêng. MISALIGNED không được thêm vào canonical taxonomy.

## Mốc trước — SW-MC-02 reusable read-only adapter (FINAL REVIEW PASS)

- Baseline HEAD `44f9e9dd6f6ee9c7f264a3bbd2ed44151fe4db8e`; context/FIX_PROGRESS đã dirty khi bắt đầu, giữ nguyên lịch sử và mọi thay đổi trước. Final review xác nhận đúng 9 tệp SW-MC-02, không thay đổi ngoài phạm vi. Commit chốt dùng message `feat: add reusable read-only mitsubishi mc udp reader`; hash/trạng thái thực tế xem Git log và báo cáo bàn giao. Không tag/push.
- Người dùng bàn giao lần read thật thành công: Q04UDEHCPU `192.168.0.10:5040` UDP/Binary/3E/0401-0000, D100 uint16=833, end code 0000, frame valid và GX=833. Đây là **user-reported evidence**; không tự đọc lại hoặc sửa log WinError 10054 của lần trước thành PASS. Phase SW-MC-02 không hardware/network PLC access.
- Tách config/framing/parser/UDP từ probe vào `gateway/plc/mc_udp.py`: `MCReadConfig`, `MCReadError`, `MitsubishiMCUDPReader(config).preview()/read_once()`. CLI import/reuse, giữ schema/offline default/evidence gate/exit codes; thêm request/sender/transport và error kind. Mỗi explicit read tối đa một send/receive, timeout hữu hạn, không retry/poll/write/generic command; constructor/import/preview không I/O. Config cố định một D scope, không default machine address; đọc 32-bit cần approval cả hai word. Evidence strings không tự xác minh hoặc tự tiêu thụ approval.
- User observations `(D101=1,D100=833)/10=6636.9` và signed `(D105=-1,D104=-20)/10=-2.0` khớp giả thuyết 32-bit/0.1. Chưa có Ladder/HMI source, axis binding, đơn vị, update consistency; không xác nhận X/Y, không suy luận Z. Chi tiết: `Documentation/MC_UDP_ADAPTER.md`, `Documentation/PLC_DEVICE_MAP.md`.
- PLCInterface/factory/Gateway/settings/FakePLC giữ nguyên: SIMULATION default, REAL fail-fast. Reader chỉ trả raw/transport, chưa phải normalized MitsubishiPLC. Không gán position/speed/counter/alarm, không nối telemetry thật vào simulation sorting acknowledgement. DB/frontend/WebSocket/Product Sensor/Ladder/parameters và `.runtime` không đổi.
- Final review chạy lại offline MC **32/32 PASS** (21 cũ + 11 mới), full Python **212/212 PASS**, AST **83 files PASS**, diff check PASS. AST đối chiếu baseline xác nhận builder/parser/config validator không đổi thuật toán. Không đổi logic code/tests sau review; staged check phát hiện blank EOF ở module mới, đã bỏ và chạy lại focused/full/AST/staged check trước commit. Test doubles, không DB/PLC thật.
- Authorization assessment: Reader không tự load hay gắn với consumed one-shot record; caller truyền config và mọi read đều kiểm tra evidence trước socket. Evidence là declaration, chưa tự enforce expiry/revocation/one-use. Monitoring tương lai cần approval mới theo phiên, endpoint/device range/datatype/tần suất/thời hạn/điều kiện dừng, tầng session kiểm tra quyền trước mỗi read. Tách transport/read spec khỏi diagnostic/GX comparison khi làm integration; không bypass gate, không triển khai polling ở đây. Chi tiết trong `Documentation/MC_UDP_ADAPTER.md`.
- Bước tiếp: bổ sung current Ladder cross-reference/QD75 parameter/HMI binding trước Device Map; review authorization/normalized MitsubishiPLC ở phase riêng, giữ REAL disabled. Không live request mới được thực hiện hoặc tự cấp quyền.

## Mốc trước — SW-MC-LIVE-01 EXECUTE FIRST REAL READ (TRANSPORT FAIL; không retry)

- HEAD vẫn `44f9e9d`; giữ mọi thay đổi trước, không runtime source/DB/Gateway/frontend change hoặc commit. Người dùng đã explicit confirm máy đứng yên, safe test condition, không motion/JOG/HOME/ABS/GO, không người trong vùng nguy hiểm; operator báo active MC setting/network/Device Monitor PASS. Đây là operator declarations, không độc lập kiểm tra safety/parameter readback.
- Theo yêu cầu mới, expected_raw=5904 được phép làm **tham chiếu lịch sử** từ ảnh GX user báo ngày 2026-10-10 ~17:04; không yêu cầu khớp số cũ để kết luận transport. Identity 1/0/raw_word, semantic UNKNOWN. Existing validator không đổi; require_live_evidence và offline preview PASS, D100/uint16/1 word/0401-0000/timeout3s/max1.
- **Đã chạy đúng 1 live invocation**, tool-call window 2026-10-10 17:32:13–17:32:17 Asia/Saigon (không phải timestamp packet capture), 1 sendto attempt theo source, 0 retry. Request `50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 64 00 00 a8 01 00` tới 192.168.0.10:5040.
- Kết quả CLI exit 1, READ_FAILED: `UDP socket error: [WinError 10054] An existing connection was forcibly closed by the remote host`. Response hex/sender/end code/decoded D100 đều N/A; không có frame để validate. Transport FAIL cho lần thử; value comparison INCONCLUSIVE. Không timeout 3s. CLI không chỉ ra socket operation nào lỗi; không packet capture nên không kết luận nguyên nhân mạng hoặc packet đã tới PLC.
- Full output/tool timing lưu `.runtime/mc_live_20261010_173213.json` ignored; config ghi approval đã dùng. **Không dùng lại approval này để tự retry.** PLC writes NO, device khác NO, lệnh máy NO. Bước tiếp chỉ là review lỗi/evidence; mọi lần live bổ sung cần phạm vi/yêu cầu mới. Không rerun regression vì source/tests không đổi.

## Mốc — SW-MC-LIVE-01 FIRST REAL READ REQUEST (trước xác nhận safe condition)

- HEAD vẫn `44f9e9d`, giữ mọi doc changes chưa commit. Yêu cầu mới tái xác nhận approval "Duyệt đọc D100 READ-ONLY", đúng 1 word uint16 tại 192.168.0.10:5040 UDP/Binary/3E 0401/0000, timeout 3s, không retry/đọc device khác. Approval chưa dùng, không xin lại.
- Operator báo Open Setting/network/GX verification PASS. Config local ghi rõ nguồn operator report; không có chi tiết thời điểm/phương pháp parameter readback, không tự xác nhận đã đọc PLC. PC route evidence trước đó là Ethernet 192.168.0.20/24 on-link, không kiểm tra mạng/PLC thêm lượt này.
- Người dùng báo ảnh GX mới ngày 2026-10-10 khoảng 17:04 local: D100=5904 decimal word. Chỉ ghi nhận từ nội dung bàn giao, không trực tiếp xem ảnh; giá trị có thể thay đổi. expected_raw vẫn null để chờ fresh value ngay trước read, không dùng lại 20. Semantic UNKNOWN, identity decoding giữ nguyên.
- **Blockers:** chưa explicit confirmation về safe machine test condition; chưa có D100/time được xác nhận là immediate pre-read reference. Live JSON gate chưa đạt do expected_raw null. Không chạy --live, không PLC access/write, response/end code/transport/value cross-check đều NOT TESTED.
- Offline preview config evidence mới exit 0: OFFLINE_PREVIEW, word_count=1/max_attempts=1; packet vẫn D100 `50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 64 00 00 a8 01 00`, không gửi. Chỉ config ignored/context/FIX_PROGRESS cập nhật; source/runtime/DB giữ nguyên, không commit. Bước tiếp: operator xác nhận safe condition và cung cấp fresh GX D100/time; kiểm tra lại điều kiện rồi mới dùng approval một lần.

## Mốc — SW-MC-LIVE-01 FINAL EVIDENCE (trước báo cáo GX 17:04)

- HEAD giữ `44f9e9d`; đầu lượt đã có context/FIX_PROGRESS chưa commit và config ignored, giữ nguyên các thay đổi đó. Người dùng explicit approve ngày 2026-10-10 trong ChatGPT MC workflow: đúng 1 request UDP/Binary/3E `0401/0000` tới Q04UDEHCPU `192.168.0.10:5040`, chỉ D100/uint16/1 word. Approval chưa sử dụng; preparation step vẫn cấm execute live.
- Cập nhật `.runtime/mc_read_approved.json`: ghi approval thật và raw read scope (semantic UNKNOWN, identity 1/0/raw_word); thay expected_raw=20 cũ bằng null vì chưa có fresh GX reference. GX/active-setting evidence giữ rỗng; không tạo bằng chứng giả. Network/safe-state không có field trong schema hiện tại; theo dõi checklist bên ngoài.
- Read-only local Windows `ipconfig`/`route print -4` xác nhận Ethernet 2=`192.168.0.20`, mask=`255.255.255.0`, route `192.168.0.0/24` on-link qua `192.168.0.20`. **C PC local route PASS**, không xác nhận PLC reachability/MC service; không ping/scan/PLC request.
- A approval PASS; B active Open Setting PENDING; C local route PASS; D fresh GX D100 decimal word/timestamp PENDING; E approved safe test condition PENDING; F live config PENDING (expected_raw null, GX/active evidence rỗng). Chưa có giá trị GX mới nhất hoặc end code thật.
- Offline preview trên config mới exit 0, OFFLINE_PREVIEW, word_count=1/max_attempts=1; request vẫn `50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 64 00 00 a8 01 00`, không gửi. Bước tiếp: bổ sung B/D/E thật, cập nhật config và preview lại; không xin lại approval cho cùng phạm vi, không live trong preparation này. Source/tests/Gateway/DB/frontend không đổi; không commit.

## Mốc chuẩn bị ban đầu — SW-MC-LIVE-01 (trước khi nhận approval)

- Baseline HEAD `44f9e9d`, working tree ban đầu CLEAN. SW-MC-01 đã commit; lượt này chỉ chuẩn bị cấu hình/checklist, không commit hoặc truy cập PLC.
- Tạo `.runtime/mc_read_approved.json` (Git ignored): `192.168.0.10:5040`, D100, `uint16`=1 word, timeout 3s, expected_raw=20 từ ảnh GX cũ. Scale=1/offset=0/unit=raw_word chỉ identity decoding theo yêu cầu; semantic UNKNOWN, không X_POSITION/mm hay scaling máy đã xác minh. Tên file không chứng minh đã approved.
- `readback_evidence`, `gx_monitor_evidence`, `active_open_setting_evidence`, `user_approval` đều rỗng. Schema cho preview với evidence trống; live gate chưa đạt. Transport/count không phải JSON fields: UDP/Binary/3E/0401-0000 cố định, word count suy ra datatype.
- Chạy đúng CLI offline `python -B -m scripts.mc_udp_probe --config .runtime/mc_read_approved.json`: exit 0, OFFLINE_PREVIEW, word_count=1/max_attempts=1; request hex `50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 64 00 00 a8 01 00`. Không socket/live request, không có response/end code thật.
- Checklist: A operator approval PENDING; B active PLC parameter PENDING; C PC IP/subnet/route PENDING; D fresh GX reference PENDING; E safe test condition PENDING; F config schema/preview PASS (live readiness vẫn PENDING). Bước tiếp: operator cung cấp evidence thật và duyệt chính xác một raw D100 read; không tự điền approval hoặc chạy live.
- Source/tests/Gateway/database/frontend không đổi; không chạy lại regression vì không đổi code. Cập nhật context/FIX_PROGRESS để lưu kết quả chuẩn bị; chưa commit.

## Mốc — SW-MC-01 UDP MC READ-ONLY PROBE (OFFLINE COMPLETE; đã commit `44f9e9d`)

- HEAD đầu lượt `2c8144a`, working tree CLEAN. Đã audit code: SIMULATION mặc định, REAL fail-fast trước persistence; WebSocket phase trước đã commit tại HEAD, ghi chú chưa commit bên dưới là lịch sử lúc review.
- Thêm `scripts/mc_udp_probe.py` độc lập stdlib, default offline preview; live yêu cầu evidence + approval, 1 request `0401/0000` qua UDP Binary 3E, D integer16/32 (1/2 words), timeout mặc định 3s mỗi socket operation, không retry/poll/write/generic command API. Kiểm tra sender/header/route/length/end code/payload; xuất raw + decoded + GX expected comparison, không tự đánh dấu hardware PASS.
- Manual chính thức SH-080811ENG-Y §5.1 và SH-080008-AB §5/Appendix 7 đã đối chiếu. Built-in CPU bỏ qua monitoring timer, Python timeout là giới hạn chờ. Không dùng client TCP cho setting UDP.
- Người dùng bàn giao ảnh GX: Q04UDEHCPU, `192.168.0.10:5040` DEC, Connection 2 UDP/MC/Binary; Start XY QY42P=0000H/QX42=0040H/QD75MH4=0080H. Chỉ xác nhận cấu hình trên ảnh theo người dùng; active PLC status chưa biết. Device map đã phân biệt hai mức evidence.
- **Approved read device NO**: D100 chưa xác minh, thiếu Ladder/HMI mapping, datatype/word count/signedness/scaling và GX Device Monitor value/timestamp. Không có live request/end code thật; không xin approval gửi khi cấu hình còn thiếu. Bước tiếp theo: review rồi cung cấp evidence, trình cấu hình cụ thể và chờ explicit approval trước live.
- Focused **21/21 PASS**, full Python **201/201 PASS**, AST **81 files PASS**, CLI help/diff check PASS; offline fixtures/mocks, không DB/hardware. 4 test CLI ban đầu vướng Temp permission, đã dùng JSON memory mock và chạy lại PASS. JS không required. Không Gateway/PLCInterface/factory/settings/.env/frontend/WebSocket/database/dependency change. Chi tiết: `Documentation/MC_UDP_PROBE.md`, `Documentation/FIX_PROGRESS.md`.
- Final verify: người dùng đã review và yêu cầu commit đúng 6 tệp với message `feat: add read-only udp mc protocol probe`. Source/tests không đổi trong lượt chốt; tái sử dụng kết quả kiểm thử trên theo yêu cầu, chỉ cập nhật trạng thái tài liệu và kiểm tra diff/staged scope. Commit hash tra Git log theo message này; không tag/push/live access. Offline complete không phải hardware PASS. Bước tiếp theo: xác minh GX Works2 read device rồi xin approval riêng cho lần live read đầu tiên.

## Mốc — SW-REALTIME-01 AUTHENTICATED WEBSOCKET SNAPSHOT (đã commit `2c8144a`; lifecycle/freshness fix)

- Bắt đầu từ HEAD sạch `b95140a`; phase vẫn gồm đúng 7 file source/test/context. `/ws/snapshot` read-only dùng session cookie hiện có, exact Origin/Host, OBSERVER/MANAGER và recheck session 5 giây; không query-token authentication hoặc machine-write path.
- Final review tìm thấy ba blocker trong implementation chưa commit: cancel coroutine bỏ lại synchronous snapshot thread và reconnect tạo reader chồng; hub global chưa thuộc app lifespan; timestamp freshness ghi sau khi message chờ REST. Regression mới chạy trên bản lỗi xác nhận overlap và hiển thị FRESH sai, trước khi sửa.
- FastAPI lifespan nay sở hữu hub trong `app.state.snapshot_hub`. Một publisher ổn định, idle khi không có subscriber; unsubscribe không cancel reader. Reconnect dùng lại publisher, chờ read cũ xong trước read tiếp theo; startup không đọc DB. Test blocked-read/reconnect và 20 vòng churn đo peak concurrent reader = 1.
- Shutdown ngừng nhận client/lập lịch read, báo socket đóng 1001, giải phóng subscriptions và chờ reader đang chạy; không phát snapshot sau khi shutdown bắt đầu. Sau grace 5 giây chưa xong thì log cảnh báo và tiếp tục giữ/chờ task, kể cả cancellation của shutdown. **Không có hard deadline cho toàn bộ shutdown**: Python không thể kill thread đồng bộ; DB connect/statement timeout hiện hữu không bảo đảm deadline toàn snapshot hoặc lỗi mạng bị treo. Không bỏ reader rồi khởi tạo replacement.
- Queue replace-latest vẫn 1/client, cap 32, send/close timeout 2 giây. Snapshot dùng nguyên `database.service.snapshot()`, không aggregate/schema mới. Shared publisher per app/worker; nhiều uvicorn worker sẽ có nhiều publisher, launcher hiện một worker.
- Frontend giữ `performance.now()` và wall clock ngay lúc message đến, mang receipt time theo queue; cộng độ cũ từ server `as_of` và giữ age/status server. REST base/scoped cũng dùng mốc bảo thủ, không làm mới freshness sau render. `as_of` cũ không rollback data; STALE/DISCONNECTED/UNKNOWN/null/SIMULATION giữ đúng semantics. Cần đồng hồ client/server đồng bộ để đo phần độ trễ trước receipt chính xác; thời gian chờ sau receipt dùng monotonic clock.
- Reuse renderer, ws local/wss HTTPS, REST fallback, reconnect 1/2/5/10 giây, logout/unload cleanup; không duplicate base REST polling khi socket mở. Production detail vẫn dùng scoped REST. Silent socket làm dữ liệu đã render tự STALE, chưa có application heartbeat watchdog buộc socket im lặng reconnect. Cloudflare WebSocket live smoke **NOT TESTED**.
- Sau sửa: focused realtime **19/19 PASS**, full Python **180/180 PASS**, JS **61/61 PASS**, AST **79 files PASS**, JS syntax và diff check PASS. Tests dùng doubles, không PostgreSQL/network/hardware thật; không migration/DB write, PLC/Vision runtime hay machine-command change. Dừng trước commit để review.

## Mốc — SW-HW-SYNC-01 RECONCILE HARDWARE CHECKPOINT HW-R02 (đã commit `b95140a`)

- Đối chiếu Git/source từ HEAD `b90d9c4`; kết quả đã commit tại `b95140a`. Đây là audit hợp đồng/tài liệu, không truy cập phần cứng, không sửa runtime hoặc database.
- Authority phần cứng hiện tại là HW-R02 ngày 2026-10-05: rack Q33B theo thứ tự Q61P → Q04UDEHCPU → QY42P → QX42 → QD75MH4. `QD75MH4` là motion module final của revision này; `QD77MS4` là **LEGACY / SUPERSEDED / DO NOT USE FOR CURRENT COMMISSIONING**.
- Motion assignment current: X=`HF-KP23`, Y=`HG-KRO53B` (giữ nguyên exact checkpoint string), Z=`HG-KR13B`, conveyor=`HG-KR13`; XYZ amplifier=`MR-J4W3-444B`, conveyor amplifier=`MR-J4-10B`.
- Mọi Mitsubishi X/Y/M/D address, PLC IP, datatype, units và scaling vẫn `TBD / UNVERIFIED`. Không coi range mặc định QY42P/QX42, `Y00` hoặc `X40` là mapping final; không có write allowlist hay Web SCADA command path được phê duyệt.
- Vacuum concept: QY42P → relay K1 → 4V210-08 → vacuum generator → suction cup; semantic software là `VACUUM_CMD`, feedback là `VACUUM_OK`, future `BLOW_OFF_CMD`. Address/polarity/interlock/feedback wiring vẫn TBD.
- Canonical Vision taxonomy giữ `OK/MISSING/BROKEN/WRONG_MODEL`; `WRONG_MODEL` là model vỉ/sản phẩm khác lẫn vào line một model. `MISALIGNED` trong HW-R02 là **STALE CROSS-TEAM SEMANTIC / REQUIRES HARDWARE CHECKPOINT CORRECTION**, không được đưa trở lại runtime.
- Software foundation đã sẵn sàng ở mức contract/simulation: PLCInterface, FakePLC/future adapter boundary, nullable unavailable values, AdapterHealth, independent PLC/Vision source selection với REAL fail-fast, VisionInterface, inspection semantics, Product ID ownership, ProductTracking, RoutingIntent và simulation tracking MVP. Chưa có real PLC/Vision/hardware integration.
- Runtime normalized model còn thiếu per-axis ready/position/speed/running/alarm, vacuum command/feedback, safety states, transient Vision handshake, defect location, real conveyor encoder, Cycle/Trigger correlation và real sort acknowledgement; không triển khai các field đó trong phase này.

## Mốc — SW-SIM-MVP SIMULATION TRACKING MVP & SOFTWARE FREEZE (đã commit `b90d9c4`)

- Bắt đầu từ HEAD sạch `0337b02` (SW-P1C complete). `ProductTracking` nay có `routing_intent` tách khỏi process state và `sorted_to`: OK → `PASS_THROUGH`; MISSING/BROKEN/WRONG_MODEL → `BIN_1`/`BIN_2`/`BIN_3`; ERROR/TIMEOUT → `UNRESOLVED`.
- Runtime order được khóa bằng test: raw Inspection → process-state completion → routing intent → `simulate_sorting()` → persistence. PASS_THROUGH/bin chỉ là desired action, không phải xác nhận product đã rời conveyor/đến bin; UNRESOLVED không tự áp policy máy.
- Routing intent runtime-only, nằm trong final `ProductTracking` và cache retry cùng frame; không overload `sorted_to`, không durable qua restart và không migration. Cache kiểm tra Product ID để chặn reuse result của product khác.
- Automated simulation E2E dùng `FakePLC` + Gateway + repository memory-double + `SimulatedVision` + routing + synthetic acknowledgement + persistence cho 6 product liên tiếp; ID/state/defect/route độc lập. Đây không phải PostgreSQL/hardware/encoder simultaneous-conveyor E2E.
- Focused product/tracking/regression/PLC/Vision **74/74 PASS**; full Python **161/161 PASS**; AST **PASS — 77 files**. JavaScript không required vì frontend unchanged.
- **SIMULATION TRACKING MVP complete.** Software được freeze cho phần tracking độc lập phần cứng: không triển khai MitsubishiPLC/Device Map/protocol-IP, Cycle ID, encoder/scaling/conveyor correlation, pick window, VisionPro/Basler, handshake, REAL sort acknowledgement hoặc flying pick bằng dữ liệu đoán. Freeze không ngăn bug fix hoặc integration sau khi hardware được xác minh.

## Mốc — SW-P1C TRACKING STATE SIMULATION PIPELINE INTEGRATION (đã commit `0337b02`)

- Bắt đầu từ HEAD sạch `351a1f0` (SW-P1B complete). Gateway simulation nay tạo `ProductTracking` cho từng durable pending Product ID, chuyển `CREATED` → `INSPECTION_PENDING` trước khi gọi Vision, rồi apply raw Inspection có `sorted_to=UNKNOWN` để ra `NO_ACTION_REQUIRED`, `ACTION_PENDING` hoặc `EXCEPTION`.
- Chỉ sau khi process state hoàn tất, Gateway mới gọi `simulate_sorting()` và persist synthetic SIMULATION acknowledgement theo behavior cũ. Tracking không phụ thuộc `sorted_to`, không xác nhận exit/reject thật và không chứa target/bin.
- Tracking state chỉ runtime/domain-only: cặp final tracking + acknowledged Inspection được giữ trong cache retry của cùng frame, không có global registry và bị xóa sau persistence thành công. Không durable qua process restart; schema hiện không có process-state field riêng nên không migration trong P1C.
- Retry DB dùng lại cùng Product ID, tracking result và synthetic acknowledgement; không gọi Vision hoặc advance state lần hai. Product ID/source mismatch vẫn bị reject và durable event giữ pending.
- Không Cycle ID, encoder/position/scaling, routing/bin, pick window, PLC/Vision handshake, REAL acknowledgement, frontend, hardware hoặc database schema change.
- Focused product/tracking/regression/PLC/Vision **71/71 PASS**; full Python **158/158 PASS**; AST **PASS — 77 files**. JavaScript không required vì frontend unchanged.

## Mốc — SW-P1B PRODUCT TRACKING STATE MACHINE (đã commit `351a1f0`)

- Bắt đầu từ HEAD sạch `8086c41` (SW-P1A complete). Audit xác nhận durable lifecycle hiện chỉ ngầm có pending trigger (`product_events`) và terminal Inspection (`products`); chưa có explicit process/tracking state machine để mở rộng.
- Thêm pure-domain `ProductTracking` với top-level frozen, chưa nối Gateway/database: `CREATED` → `INSPECTION_PENDING` → `NO_ACTION_REQUIRED` cho OK, `ACTION_PENDING` cho NG, hoặc `EXCEPTION` cho ERROR/TIMEOUT. `NO_ACTION_REQUIRED` không xác nhận product đã rời conveyor.
- State chỉ mô tả software process stage. Product ID giữ nguyên; result/defect vẫn nằm trong `Inspection`. `ACTION_PENDING` không chứa target bin và không xác nhận sort. ERROR/TIMEOUT không biến thành NG.
- Chỉ nhận raw Inspection có `sorted_to=UNKNOWN`. `simulate_sorting()` vẫn tạo synthetic SIMULATION acknowledgement bằng cách đổi `sorted_to`; acknowledgement này nằm ngoài P1B contract và không phải routing intent hoặc REAL machine feedback.
- Transition cùng loại được idempotent: begin lại khi pending và complete lại bằng cùng Inspection trả cùng state; conflicting result, sai Product ID, skip pending, đi lùi hoặc đưa sort acknowledgement vào completion đều bị reject.
- Không migration/persistence/runtime/frontend change trong P1B; simulation pipeline integration được thực hiện sau ở SW-P1C. Không Cycle ID, encoder/position/scaling, target/pick window, handshake, REAL acknowledgement hoặc motion.
- Focused tracking/product/regression/PLC/Vision **70/70 PASS**; full Python **157/157 PASS**; AST **PASS — 77 files** và `git diff --check` **PASS**. JS không required.

## Mốc — SW-P1A PRODUCT / CYCLE IDENTITY CONTRACT (đã commit `8086c41`)

- Bắt đầu từ HEAD sạch `6a0b2dd` (Vision software foundation đã complete). Audit trigger → Product ID → Vision → persistence → simulated sorting xác nhận Product ID hiện được tạo đúng một lần khi trigger sample hợp lệ được lưu trong active machine run.
- Product ID là durable software/domain identity của một physical blister, hiện có dạng `BL` + UUID và được khóa bởi `blister.product_events.id`/`blister.products.id`. Cùng ID đi vào Vision, phải được Inspection trả lại nguyên vẹn và được dùng cho retry/idempotency; Vision/PLC adapter không được tự thay ID.
- Trigger/Cycle ID là correlation identity phía máy/trigger, tách biệt với Product ID. Runtime hiện chưa có verified PLC cycle identity; `ProductEvent` vẫn là marker consume-once và `Frame.product_event` là boolean. Không thêm synthetic cycle ID, register/address hoặc schema chỉ để lấp khoảng trống.
- Không phát hiện correlation theo “latest product”. Pending inspection được chọn theo originating `sample_id`, sau đó persist bằng cặp `product_id + sample_id`; retry cùng frame/result không tạo logical product thứ hai, payload khác bị reject.
- Bổ sung focused regression test cho năm trigger với ERROR, TIMEOUT và ba canonical NG defects: mỗi trigger có một ID khác nhau, cùng ID đi qua Vision và persistence. Legacy `generate_vision_result()` cũng được thu hẹp để bắt buộc caller truyền Product ID thay vì tự tạo ID trong Vision; normalized runtime ProductEvent/ProductManager/database/frontend không đổi.
- Focused product/regression/PLC/Vision **62/62 PASS**; full Python **149/149 PASS**; AST và `git diff --check` **PASS**. JavaScript không required vì frontend unchanged.
- Chưa làm tracking state machine, trigger encoder position, conveyor correlation, pick window, PLC/Vision handshake, REAL sort acknowledgement hoặc flying-pick motion.

## Mốc — SW-V1C REAL VISION RESULT & FAILURE SEMANTICS (đã commit `6a0b2dd`)

- Bắt đầu từ HEAD sạch `986b807` (SW-V1B đã commit). Audit toàn đường Vision interface/simulator/Gateway/domain/persistence/API/SCADA/export xác nhận bốn result đã được xử lý riêng: `OK`, `NG`, `ERROR`, `TIMEOUT`; không có nhánh production biến mọi non-OK thành NG.
- Contract cuối: OK có `defect_type=null`; NG bắt buộc đúng một mã `MISSING`/`BROKEN`/`WRONG_MODEL`; ERROR/TIMEOUT có `defect_type=null`, không phải defect class và không được xem là sản phẩm đã phân loại thành NG.
- `inspection_time` chuyển thành optional nonnegative. Không biết thời gian/confidence/camera/model/image thì dùng `None`; giá trị đo thật `0.0` vẫn được giữ. Chuỗi metadata rỗng/whitespace bị reject để không giả dạng dữ liệu đã biết.
- `SimulatedVision` và fallback exception của Gateway không còn gán `inspection_time=0` giả; metadata nhận dạng simulator vẫn explicit và source luôn SIMULATION. Raw inspection luôn `sorted_to=UNKNOWN`; `simulate_sorting()` vẫn là bước simulation-only riêng, không phải physical acknowledgement.
- JSONB hiện tại lưu được null nên không cần schema migration. API/SCADA/history/export đã phân biệt đủ bốn result và xử lý an toàn khi inspection time bị thiếu; frontend không đổi. Contract chưa có structured error code/detail cho ERROR/TIMEOUT; đây là gap của REAL adapter tương lai và không được nhét vào `defect_type`.
- Focused Vision/product **28/28 PASS**; full Python **148/148 PASS**; AST và `git diff --check` **PASS**. Frontend không đổi nên JavaScript **NOT REQUIRED / NOT RUN**.
- Không VisionProAdapter/Basler/REAL acquisition, hardware, camera/PLC address, handshake/Cycle ID/encoder, physical sort acknowledgement, database access/migration hoặc frontend change.

## Mốc — SW-V1B VISION RUNTIME SOURCE SELECTION (đã commit `986b807`)

- Bắt đầu từ HEAD sạch `6ac8f07` (SW-V1A đã commit). Thêm cấu hình độc lập `BLISTER_VISION_SOURCE`, chỉ chấp nhận chính xác `SIMULATION` hoặc `REAL`; key không tồn tại mặc định SIMULATION, còn rỗng/sai/case khác trả `VisionConfigurationError` và không fallback.
- `vision/factory.py` tập trung `VisionSource`, config parsing và adapter creation. SIMULATION tạo normalized `SimulatedVision`; REAL fail fast vì adapter thật chưa implement/configure và không khởi tạo simulator thay thế.
- Gateway resolve cả PLC/Vision config, tạo hai adapter độc lập rồi mới `create_run()`. Vision REAL/invalid dừng trước run/session, frame, inspection và persistence. Gateway phụ thuộc `VisionInterface`, không construct `SimulatedVision` trực tiếp.
- `BLISTER_PLC_SOURCE` và `BLISTER_VISION_SOURCE` dùng enum/factory riêng. Các tổ hợp future không bị một global mode ép cùng source; guard của adapter chưa implement vẫn có thể chặn actual runtime tương ứng.
- V1A contract giữ nguyên: source của simulator luôn SIMULATION; taxonomy OK/MISSING/BROKEN/WRONG_MODEL; metadata generic null; inspection ban đầu `sorted_to=UNKNOWN`. Legacy `vision/vision_simulator.py` không được dùng làm runtime adapter.
- Focused Vision/config/V1A/PLC/product **33/33 PASS**; full Python **146/146 PASS**; AST **PASS**. Frontend không đổi nên JavaScript **NOT REQUIRED / NOT RUN**.
- Không VisionProAdapter/Basler/REAL acquisition, camera config/IP/serial/job, hardware trigger, PLC/Vision handshake, Cycle ID, encoder correlation, physical sort acknowledgement, schema/database/frontend hoặc hardware access.

## Mốc — SW-V1A VISION CONTRACT & DEFECT SEMANTICS (đã commit `6ac8f07`)

- Bắt đầu từ HEAD sạch `f291265` (SW-H1C đã commit). Audit xác nhận `VisionInterface.inspect(product_id) -> Inspection` vẫn là boundary phù hợp: caller cấp Product ID, adapter phải giữ nguyên ID, trả đúng một normalized result và không ghi database.
- Taxonomy ghi mới được chuẩn hóa thành `OK`, `MISSING`, `BROKEN`, `WRONG_MODEL`: OK → result OK/defect null; ba defect → result NG/mã tương ứng. `WRONG_MODEL` là một model vỉ/sản phẩm khác lẫn vào line một model; không phải sai pose/alignment/rotation/tracking. `MISALIGNED` bị supersede và không còn là class production hiện hành.
- `Inspection.defect_type` giới hạn ba mã NG; NG thiếu defect và mọi kết quả không-NG có defect đều bị reject. `camera_id`/`model_version` mặc định null để REAL adapter tương lai không thừa hưởng `CAM01`/`simulation-v2`; SimulatedVision khai báo metadata mô phỏng riêng và luôn source SIMULATION.
- SimulatedVision phát deterministic canonical NG codes, vẫn hỗ trợ OK/NG/ERROR/TIMEOUT. Kết quả inspect giữ `sorted_to=UNKNOWN`; `simulate_sorting()` vẫn là acknowledgement mô phỏng được gọi riêng, không phải bằng chứng sort thật.
- `defect_type` được lưu trong JSONB không có enum/check SQL, nên không cần migration. Dữ liệu lịch sử có thể chứa `MISALIGNED` hoặc prose cũ; phase này không truy cập/viết lại DB. API/export vẫn có thể đọc lịch sử đó như dữ liệu legacy.
- Bin concept hiện hành: MISSING→BIN 1, BROKEN→BIN 2, WRONG_MODEL→BIN 3, OK tiếp tục conveyor. Không triển khai control/sort acknowledgement thật.
- Focused Vision/product/regression **35/35 PASS**; full Python **139/139 PASS**; AST **PASS**. Frontend source/test không đổi nên JavaScript **NOT REQUIRED / NOT RUN**.
- Không camera/VisionPro/PLC/hardware access, không selector/REAL guard/VisionProAdapter/Basler/handshake/Cycle ID/encoder correlation, không frontend hoặc schema change.

## Mốc — SW-H1C PLC RUNTIME SOURCE SELECTION & REAL-MODE GUARD (đã commit `f291265`)

- Bắt đầu từ HEAD sạch `7856710` (SW-H1B đã commit). Cơ chế cấu hình hiện hữu vẫn là `core/settings.py`: đọc `.env` UTF-8 khi import, environment process ưu tiên và key project dùng prefix `BLISTER_`.
- Thêm đúng một key `BLISTER_PLC_SOURCE`, chấp nhận chính xác `SIMULATION` hoặc `REAL`. Key không tồn tại mặc định SIMULATION; key có mặt nhưng rỗng/sai/case khác trả `PLCConfigurationError`, không fallback.
- `gateway/plc/factory.py` tập trung `PLCSource`, parse config và tạo adapter. SIMULATION tạo `FakePLC`; REAL fail fast với thông báo adapter thật chưa implement/configure. Gateway resolve/create PLC trước `create_run()`, nên REAL/invalid không mở collection, không tạo frame, không ghi fake telemetry hoặc gắn source REAL.
- Run source lấy từ enum đã validate (`plc_source.value`); đường chạy khả dụng duy nhất vẫn ghi `SIMULATION`. `gateway/main.py` không import/construct FakePLC trực tiếp ngoài factory.
- Vision vẫn tạo riêng bằng `SimulatedVision()` và không có shared PLC/Vision source flag. Vì `process_frame()` hiện là simulation runner và chủ động từ chối REAL trigger, future REAL-PLC + SIM-Vision không bị cờ config mới khóa nhưng vẫn cần một phase orchestration/contract riêng trước khi vận hành.
- `.env.example` ghi accepted values/default/REAL guard, không credential. Không MitsubishiPLC/MC Protocol/library, Device Map, reconnect, heartbeat, command/write, frontend, schema/migration, database/network hoặc hardware access.
- Focused PLC runtime/contract/product/run **40/40 PASS**; full Python **131/131 PASS**. Frontend không đổi nên JS không required/not run; AST/diff check thực hiện cuối phase.
- Còn lại: MitsubishiPLC adapter và giao tiếp REAL, reconnect policy, ladder heartbeat, Device Map integration, independent Vision runtime selection, VisionPro adapter, Product/Cycle ID và conveyor encoder correlation.

## Mốc — H0-HW ELECTRICAL & WIRING DESIGN FREEZE (đã commit `3add357`)

- Bắt đầu từ HEAD sạch `15aca4d`. Chỉ tạo tài liệu thiết kế/pre-commissioning; không access PLC/camera, không thay đổi wiring, không cấp điện lưới, không force output, servo ON, motion, runtime, migration hoặc database.
- Tạo `Documentation/ELECTRICAL_ARCHITECTURE.md`: kiến trúc logic 1 pha 220 VAC, các nhánh PLC/Q61P, 24 VDC, MR-J4W3, MR-J4-10B, PE/bonding, phân tách AC/control/I/O/motor/encoder/SSCNET/Ethernet/camera/safety. Không có terminal-level wiring hoặc rating bảo vệ tự đoán.
- Tạo `Documentation/HARDWARE_BOM_STATUS.md`, `Documentation/WIRING_CHECKLIST.md`, `Documentation/COMMISSIONING_CHECKLIST.md`: mọi phần vật lý chưa chứng minh giữ TBD/UNVERIFIED/NOT VERIFIED; commissioning chia C0–C15 và không cho phép full speed.
- Historical H0-HW note: QD77MS4 từng được ghi là 4-axis SSCNET III/H nhưng HW-R02 nay phân loại module này **LEGACY / SUPERSEDED / DO NOT USE FOR CURRENT COMMISSIONING**. Các manual facts còn lại về Q61P, amplifier supply và EKI-2728 không phải final wiring evidence.
- Historical H0-HW assignment từng ghi Y=HG-KR13; HW-R02 supersede bằng exact model string Y=HG-KRO53B. X=HF-KP23, Z=HG-KR13B và conveyor=HG-KR13; ballscrew/stroke/pulley/gearbox/ratio/scaling vẫn TBD. Không invent servo parameters.
- H1 read-only PLC connection được hoãn cho tới khi minimum safe PLC-only wiring có evidence PASS cho C0–C4, device/network read scope được review và người dùng cho phép riêng.
- Power/sensor update: 24 VDC PSU available, rated 5 A, exact model TBD; 5 VDC PSU available nhưng final requirement TBD/possibly not required. OPTEX FA FASTUS Z3D-100N available/model confirmed: diffuse-reflective, NPN, 10–30 VDC, ≤500 µs; intended inspection trigger, chưa có QX42 address/terminal/wiring.
- Motion concept: X song song conveyor cho future flying pick, Y ngang conveyor tới fixed bins, Z vertical vacuum; MISSING→BIN 1, BROKEN→BIN 2, WRONG_MODEL→BIN 3, OK đi tiếp. H0-HW trước đây gọi class thứ tư là `MISALIGNED`; SW-V1A đã supersede nhãn đó. Đây là design concept, chưa mechanical/commissioning verified.
- Safety blockers: E-stop architecture, safety relay/controller, main contactor, STO wiring/components, main isolator và PE terminal arrangement đều TBD/not verified; complete machine energization chưa được phép.

## Mốc — H0-SW HARDWARE CONTRACT & DEVICE MAP SANITATION (đã commit `15aca4d`)

- H0-SW đã tạo/sanitize `Documentation/PLC_DEVICE_MAP.md`, `Documentation/HARDWARE_INTEGRATION_HANDOFF.md` và `Documentation/VISION_HARDWARE_CONTRACT.md`; contract simulation-first, normalized domain, source/quality và H1–H12 roadmap được giữ nguyên.
- Commit chỉ có 5 file tài liệu/context; không kết nối/ghi PLC, force output, servo ON, motion, cài driver, sửa runtime, migration hoặc truy cập database/hardware.
- Hardware checkpoint tại thời điểm H0-SW còn ghi Y=TBD; historical H0-HW reconciliation từng ghi Y=HG-KR13, nay superseded bởi exact HW-R02 string Y=HG-KRO53B. Hệ thống vẫn chưa wired/commissioned và not safe to run.

## Mốc — PHASE C3 DEFERRED / OPTIONAL (đã ghi nhận tại commit `da3d127`)

- C3 Named Tunnel + fixed hostname + Cloudflare Access được hoãn: người dùng chưa có custom domain và hiện chưa muốn mua domain. Đây không phải blocker; C2 Quick Tunnel đã PASS public HTTPS và mạng 4G/5G cho development/demo.
- Tạo `Documentation/CLOUDFLARE_C3_DEFERRED.md`: kiến trúc hiện tại/mục tiêu, prerequisites, security boundaries, future acceptance tests và daily Quick Tunnel runbook lấy đúng command từ launcher/Compose hiện hành.
- Không mua domain, tạo tunnel/token/credential, đổi Compose, start tunnel, sửa runtime hoặc database. Quyết định được commit tại `da3d127 docs: defer cloudflare c3 deployment`. Next primary phase: **PostgreSQL network hardening**; C3 không chặn phase này.

## Mốc — PHASE C2.1 SCADA IDENTITY POLISH (đã commit `0f07195`)

- Thêm favicon vector `dashboard/assets/favicon.svg`: nền xanh, texture lưới chấm trắng nhẹ và blister sáu viên tương phản cao; không text nhỏ, không dependency/build tool hoặc PNG fallback.
- Browser tab title đổi từ tên hệ thống dài thành `Blister SCADA`; tên đầy đủ trong login/header giữ nguyên. Không redesign header và không sửa CSS/JavaScript/backend/database/Gateway/Auth/Cloudflare.
- Asset SVG hợp lệ, static path/title/link HTML và browser favicon/title PASS; JavaScript 53/53, JS syntax và `git diff --check` PASS. Commit `0f07195 style: add Blister SCADA identity`.

## Mốc — PHASE C2 REAL QUICK TUNNEL VERIFICATION (đã commit `8007f9b`)

- C1 đã commit tại `058e9985fc287dd4acb7bf1e385f0fd71c4e6cab`. C2 tạo Quick Tunnel thật bằng container `blister-cloudflared`; chỉ forward Web/FastAPI tới `http://host.docker.internal:8000`. FastAPI vẫn bind `127.0.0.1:8000`; PostgreSQL, Ollama, Gateway và PLC protocol không đi qua tunnel. Hostname ngẫu nhiên `*.trycloudflare.com` là **ephemeral** và không được lưu làm cấu hình lâu dài.
- Public HTTPS và đường Internet → Cloudflare → cloudflared Docker → FastAPI → SCADA **PASS**. Điện thoại Wi-Fi OFF, 4G/5G ON mở `/dashboard/` đầy đủ: **REMOTE DIFFERENT-NETWORK PASS**. Backend log cũng ghi request từ client IPv6 ngoài mạng, trả protected API 200.
- Real Observer login, `/auth/me=OBSERVER`, protected reads, navigation và refresh **PASS**. HOME/OVERVIEW/PRODUCTION/VISION/EVENTS/ALARMS/HISTORY đều mở, tải API và render dữ liệu SIMULATION; không có JavaScript error nghiêm trọng. Observer không có ACK action. Real Manager login, `/auth/me=MANAGER`, UI role và session sau refresh **PASS**.
- Cookie HTTPS theo nhánh cấu hình thực tế là `__Host-scada_session; Secure; HttpOnly; SameSite=Strict; Path=/`, không Domain. TrustedHost public hostname và exact public Origin/CSRF login POST **PASS** mà không wildcard hoặc bypass. Browser tool không hiện metadata cookie trực tiếp; kết luận dựa trên actual HTTPS login/session persistence cùng nhánh server đã kiểm tra.
- AI Assistant qua public HTTPS → FastAPI → AI Agent → Ollama **PASS transport**: một response, không duplicate và không machine command. Nội dung có diễn giải số liệu mô phỏng chưa chính xác là **KNOWN LIMITATION** cũ, không phải Cloudflare failure.
- Authenticated History và Events Excel qua public session trả HTTP 200, UI xác nhận download và filename hợp lệ: **EXCEL THROUGH CLOUDFLARE PASS**. In-app Browser không xuất blob download ra filesystem Windows để mở lại chính artifact C2; workbook generator/bytes/openpyxl đã PASS ở Phase 5, nên đây là giới hạn quan sát artifact chứ không phải transport failure.
- PostgreSQL host hiện publish `0.0.0.0:5432` và `[::]:5432`: **SECURITY FOLLOW-UP**, không phải C2 failure; Cloudflare không forward 5432. MAIN `blister_ai` không migration/reset/manual SQL test data, nhưng có ghi runtime dự kiến từ Gateway SIMULATION, auth/audit và report export trong C2.
- Clean shutdown hoàn tất: logout Manager, dừng Gateway và backend Tunnel, `docker compose ... down` xóa tunnel container/network; launcher Local được kiểm tra lại `/dashboard/` HTTP 200 rồi dừng. Không sửa runtime Python/JavaScript/SQL, không chạy lại full regression, không bắt đầu C3.

## Mốc — PHASE C1 CLOUDFLARE TUNNEL PREPARATION (đã commit `058e998`)

- Baseline simulation đã đóng băng vẫn là commit `08f938223710f19123248ee92b5a33855412b2bc`, tag `simulation-baseline-v1`; working tree sạch trước C1. C1 là chuẩn bị truy cập Web SCADA từ xa sau mốc này, **chưa mở public tunnel hoặc làm C2**.
- Thêm `deploy/cloudflare/compose.quick-tunnel.yml` dùng image chính thức `cloudflare/cloudflared:latest`, `restart: "no"`, chỉ forward tới `http://host.docker.internal:8000`; không publish port, token, Docker socket, PostgreSQL/Ollama/Gateway/PLC. FastAPI vẫn bind Windows `127.0.0.1:8000`. Tạo launcher `scripts/start_scada_backend.ps1` cho Local/Tunnel, origin process-scoped và proxy trust đúng peer loopback. Hướng dẫn chi tiết: `Documentation/CLOUDFLARE_TUNNEL.md`.
- Docker Desktop container → FastAPI Windows **PASS**: `GET /` 307, peer thực 127.0.0.1; forwarded HTTPS redirect nội bộ và Host sai 400. Đây không phải Cloudflare public E2E. Compose config **PASS**; PowerShell parser **PASS**, origin validation **15/15 PASS**, môi trường/current directory không đổi trong validation-only.
- Auth/settings/frontend không sửa: `BLISTER_WEB_ORIGIN` quyết định TrustedHost một hostname, Origin/CSRF chính xác và cookie Secure cho HTTPS; GET có thể hoạt động dù POST/login sai origin. Launcher chỉ tin forwarded headers từ `127.0.0.1`, không wildcard. `/ai-chat` là HTTP JSON request/response: **NO QUICK-TUNNEL SSE BLOCKER DETECTED**.
- MAIN `blister_ai` không migration/ghi dữ liệu; probe chỉ dùng route `/` không truy vấn DB, backend tạm đã dừng. PUBLIC QUICK TUNNEL, remote HTTPS login/network và cookie thật qua Cloudflare **NOT TESTED — C2**. Không chạy lại E2E/regression lịch sử vì runtime Python/JS/SQL không đổi. Next: **C2 — REAL QUICK TUNNEL VERIFICATION** sau khi user review C1. Mitsubishi PLC và VisionPro/camera thật vẫn **NOT INTEGRATED**.

## Trạng thái mới nhất — SIMULATION SOFTWARE BASELINE FROZEN

- Đóng gói tài liệu từ source clean `1db8a6c` (Phase 6 đã commit), không sửa source/dependency/.env, không migration/DB write, không chạy lại E2E hoặc regression trong lượt freeze. Git log/tag là căn cứ xác nhận commit đóng băng.
- MAIN `blister_ai`; FakePLC + SimulatedVision source SIMULATION. Pipeline tới SCADA, Auth, các trang chính, Events/Alarms/History và stop/recovery đã PASS theo evidence. Regression gần nhất từ E2E 13/9: 113 Python / 53 JS PASS; syntax/pip/diff PASS.
- Manager ACK runtime đã xác nhận đúng principal hieukay, không CLEAR; simulator tự clear rồi vào History. `acknowledged_by`/UI hiện UUID, audit actor_name là hieukay. Observer403/logout giữ bằng chứng Auth/API MAIN trước đó, không tuyên bố đã lặp lại ở final browser checkpoint.
- Excel feature Phase 5 PASS; file mới final checkpoint **NOT RE-VERIFIED**, không phải feature failure. Email **DISABLED SAFE**, chưa real SMTP smoke. AI transport PASS nhưng nội dung mâu thuẫn/cắt câu là **KNOWN LIMITATION**; chỉ advisory, không machine control.
- Mitsubishi PLC real và VisionPro/camera real **NOT INTEGRATED**. Không lấy simulation speed/inspection time làm benchmark hoặc địa chỉ/IP lịch sử làm mapping đã xác nhận.
- Đọc `Documentation/FINAL_SOFTWARE_E2E.md` và `Documentation/HARDWARE_INTEGRATION_HANDOFF.md` trước phiên tiếp. Runner còn hard-code simulator/source và các field bắt buộc cần review trước REAL data; SW-H1A đã chuyển product event vào abstract PLC interface.
- Next major phase: **REAL HARDWARE INTEGRATION** — 1. Mitsubishi PLC; 2. VisionPro / camera; 3. Final hardware E2E. Chốt device map/handshake và safety ownership trước khi code; chưa bắt đầu phần cứng trong lượt này.

Các mục dưới đây là lịch sử theo từng phase. Nhận xét “chưa commit”, test totals hoặc trạng thái dịch vụ cũ chỉ đúng tại thời điểm ghi; trạng thái hiện tại phải lấy từ các mục đầu tài liệu và đối chiếu Git/source theo rule trên.

## Mốc Phase 6 Email Notification (2026-09-11), đã commit 1db8a6c

- Bắt đầu clean tại 6ba0f46 (Excel export). Thêm notifications/ worker riêng, đọc RAISED từ alarm_events/instances; mặc định CRITICAL, WARNING opt-in. Không hook SMTP vào Gateway/FastAPI, không đổi schema/API/frontend/dependency.
- Chống gửi lặp bằng transition unique + cursor; một lần thử SMTP/instance, không retry. Startup/restart bỏ backlog/old active alarms. Advisory lock riêng giới hạn một worker/DB. Không ACK/CLEAR/generic event email.
- Config environment, opt-in, TLS và timeout; .env.example placeholders, .env không đổi. Message ghi SIMULATION/REAL/UNKNOWN; không raw payload/credential. --check chỉ trạng thái config, chưa có frontend worker heartbeat.
- Python113/JS53 PASS; syntax/pip/diff PASS. Email mock tests xác nhận dedup/error/timeout và alarm ACK vẫn hoạt động khi SMTP chờ/lỗi. Không gửi email thật; local --check DISABLED.
- MAIN read-only query/lock smoke BLOCKED ở connect (OperationalError, SQLSTATE null); chưa xác minh SQL/advisory lock trên PostgreSQL thật. Không DB write/migration/data/session/FakePLC.
- Giới hạn: không delivery ledger, không gửi bù downtime/failure, SMTP_ACCEPTED không bảo đảm inbox; cursor chưa bảo đảm không bỏ sót khi nhiều producer commit lệch thứ tự. Chi tiết cấu hình/lệnh worker và smoke: Documentation/EMAIL_NOTIFICATION.md. Dừng chưa commit, không Final AI/E2E.

## Mốc Phase 5 Excel export (2026-09-11), đã commit 6ba0f46

- Frontend4 đã commit a16c388, bắt đầu Phase5 clean. Ba GET /exports/history.xlsx, /exports/events.xlsx, /exports/alarms.xlsx authenticated; bytes backend tạo trong memory bằng openpyxl==3.1.5 (dependency mới), không workbook từ DOM.
- History selected run: Summary/Products/Telemetry, aggregate reuse snapshot, full products/normalized samples cùng transaction readonly. Events: bộ lọc đã Apply, cursor backend và role policy; Alarms: pinned collection/flow, Active và cleared History limit100 như UI.
- Cap10000 products/samples/events; vượt cap trả413, không truncate. Datetime UTC, percentages numeric, unknown —; text cells chống formula injection, không metadata/raw payload/credential. Không schema/migration/Email/chart mới.
- MAIN export PASS: History SIMULATION ENDED có1 product/2 samples khớp SQL, Events75/AlarmHistory72. MAIN chỉ đọc; auth fixture trong test process, không session/account DB write.
- Python100/JS53 PASS, syntax/pip/diff PASS. Render/view6 sheets PASS. Browser download3 trang 1366x768 PASS, filename/bytes khớp workbook MAIN; session/API fixture cô lập, không login end-to-end thật.
- .runtime chứa XLSX/helper/ảnh/log ignored. Backend local được mở lại phục vụ UI. Chi tiết Documentation/EXCEL_REPORT_EXPORT.md. Dừng chưa commit, không Email phase.

## Mốc SCADA Frontend 4 (2026-09-11), đã commit a16c388

- Repo D:/Blister_AI_System; Frontend 3 đã commit d101b26, working tree clean trước phase này. Các ghi chú chưa commit ở mốc cũ là lịch sử.
- HISTORY: danh sách tối đa 100 machine runs newest first, From/To lọc started_at ở backend, chọn run để đọc snapshot scoped. Summary toàn run, products tối đa 10 gần nhất; không pagination giả.
- ACTIVE RUN ghi chưa final, INTERRUPTED không có duration suy diễn/STOP giả. Historical summary độc lập freshness live. Source SIMULATION/REAL/UNKNOWN theo backend, DOM an toàn, cả hai role xem được.
- Charts SVG native, không thư viện mới: OK/NG toàn run từ aggregate; inspection time theo tối đa 10 products. Đơn vị inspection chưa xác minh, không benchmark; cumulative/speed NOT AVAILABLE vì chưa có API series theo machine run.
- Backend chỉ mở rộng GET /machine-runs với start/end timezone-aware, inclusive theo started_at, validate trước DB. Không endpoint/migration/aggregate/domain mới; API cũ giữ default và shape.
- Python92/JS49 PASS, syntax/pip/diff PASS. MAIN current_database()=blister_ai, read-only History smoke PASS: 38 runs, bốn filter checks, summary/products SQL đối chiếu đúng cả 38 runs.
- Browser với MAIN payload + session fixture: completed run, ACTIVE/ENDED/INTERRUPTED, SIMULATION, OK/NG chart và 1 inspection point PASS tại 1366/1920; không JS error/overflow. Không run rỗng trên MAIN, empty-products giữ offline regression PASS; không tạo fixture DB.
- Auth fixture chỉ trong process ASGI/browser kiểm thử; không session DB write, không login thật. Không MAIN write/migration/reset/FakePLC/credential đổi. Helpers/ảnh .runtime ignored.
- Chi tiết Documentation/SCADA_FRONTEND_4.md. Phase 4 đã được phê duyệt commit feat: add SCADA history and run analytics; xem Git log để xác nhận hash. Không Excel/email phase.

## Mốc SCADA Frontend 3 (2026-09-11), đã commit d101b26

- Repo thực tế D:/Blister_AI_System; baseline Frontend 2 đã commit 4331a097ec21634bd2352fc9dd5291a2b5648d97 và clean trước phase này. Các ghi chú chưa commit ở mốc cũ bên dưới là lịch sử.
- EVENTS: bộ lọc API, cursor opaque 50 dòng/request, tối đa 500 dòng trên trang; refresh/reset, actor null —, immutable và safe DOM. Observer không chọn AUTH; backend giữ quyền lọc.
- ALARMS: Active/History riêng, ACK không CLEAR, condition hết freshness thành UNKNOWN. History chỉ các instance đã CLEAR trong 100 instance gần nhất API, không giả pagination.
- Manager ACK dùng POST có CSRF, không body/actor client, busy/error/refresh; Observer không có ACK. Logout/401/đổi role xóa dữ liệu và vô hiệu response cũ.
- Python 88 PASS; JS 42 PASS; syntax cả hai JS, pip check và diff check PASS. Browser Events/Alarms 1366x768 và 1920x1080 PASS, không overflow/pageerror; browser session/ACK là fixture cô lập.
- MAIN blister_ai chỉ đọc: event gateway/machine/connection/AUTH và cursor thật. Không có ACK event trong kết quả truy vấn; không active alarm tại lần đọc. Runtime Manager ACK trên MAIN NOT TESTED: chưa có phiên Manager xác thực trong lượt này. Không lấy fixture làm bằng chứng server Auth/ACK thật.
- Không ghi MAIN/migration/account/backend/SQL/dependency; không Phase 4. Chi tiết Documentation/SCADA_FRONTEND_3.md; helper/ảnh .runtime ignored. Dừng chưa commit để review.

## Mốc SCADA Frontend 2 (2026-09-10), đã commit 4331a09

- Baseline Frontend 1 đã commit 4d65ed34d4a90e07c9a0a579688869754ec769a9; các ghi chú chưa commit ở mốc cũ là lịch sử.
- OVERVIEW/PRODUCTION/VISION đã triển khai trong shell/Auth cũ. Overview không fabricate subsystem state: block NOT AVAILABLE, machine tổng/source/freshness và latest result riêng.
- Production dùng /machine-runs rồi /snapshot lọc đúng active machine run; không dùng collection totals. Không active/fresh run thì — và bảng rỗng; tối đa 10 products. Scoped freshness riêng chống làm mới nhầm số cũ khi request chậm.
- Vision dùng snapshot collection: latest inspection/summary/defects là dữ liệu đã lưu có source/time/history label; heartbeat NOT AVAILABLE, inspection time mô phỏng không phải benchmark.
- Python88 PASS, JS31 PASS; syntax/pip/diff PASS. Browser ba trang 1366/1920 không overflow/pageerror; MAIN read-only snapshot + fixture session/active run riêng, không browser login thật. Backend401 thật PASS.
- MAIN vẫn blister_ai, source SIMULATION; không DB write/migration/backend/config/dependency mới, không control/Events/Alarms/History đầy đủ.
- Bàn giao Documentation/SCADA_FRONTEND_2.md; ảnh .runtime/phase2-*.png ignored. Dừng chưa commit, không Phase 3.

## Mốc SCADA Frontend 1 (2026-09-10), chưa commit

- Database phase đã chốt/commit docs d8d808e; MAIN blister_ai và Auth hai role PASS, Manager ACK chưa có eligible alarm được chấp nhận không blocker.
- Đã triển khai Login + shell cố định + HOME bằng HTML/CSS/JS. Navigation 7 mục theo yêu cầu phase mới; 6 trang ngoài HOME placeholder. AI panel riêng; chưa ACK/history/chart/control UI.
- HOME chính dùng /snapshot cho Machine/Production/Vision/Active Alarm; /machine-runs cùng collection bổ sung current machine run. AI gửi run_id của snapshot. Auth reuse login→me/logout.
- STALE/OFFLINE/UNKNOWN không giữ số live: speed —, RUN/servo UNKNOWN; production và vision giữ dưới nhãn lịch sử có thời điểm. Alarm đã lưu không bị tự clear. Source SIMULATION độc lập freshness.
- Python 88 PASS; JS 21 PASS; syntax/pip/diff PASS. Browser Login thật + API401 PASS; HOME fixture session + snapshot MAIN read-only, không Auth bypass trên server. Layout 1366x768 và 1920x1080 không overflow với dữ liệu kiểm tra, chat scroll riêng, 0 pageerror.
- Chưa browser login với account thật/UI mới hoặc Ollama/TLS/thiết bị thật. Không DB write/migration/config/dependency/runtime backend đổi. Backend local 127.0.0.1:8000 đang phục vụ để review; PID/log ignored trong .runtime.
- Bàn giao Documentation/SCADA_FRONTEND_1.md, ảnh .runtime/scada-home-1366.png và scada-home-1920.png (LAYOUT REVIEW fixture). Dừng chưa commit frontend, không Phase 2.

## Mốc Promote MAIN database (2026-09-10)

- MAIN blister_ai đã migration 001→006 bằng framework chuẩn; ledger checksum PASS. Trước đó backup custom format đã xác minh: Database_Backup/blister_ai_pre_scada_20260910_084135+0700.dump, 246830 bytes; ngoài Git.
- Legacy public giữ nguyên fingerprint/dữ liệu/schema: alarm_history 565, machine_data 8515, production_data 101, vision_result 103. Không xóa/reset/backfill lịch sử giả.
- Schema blister: 13 bảng, 20 FK, 38 indexes, 3 custom triggers enabled. Hai FK NOT VALID giữ đúng migration 003; vẫn enforce ghi mới.
- Smoke MAIN SIMULATION PASS: 6 samples, 1 machine run ENDED, 3 products (2 OK/1 NG), 5 events. Collection 48b47b95-50ee-453f-a59c-b76a53a1b3bb; giữ history, không coi là dữ liệu live.
- **Auth smoke MAIN PASS**: report .runtime/main_auth_smoke_result.json xác nhận hieukay/MANAGER và observer/OBSERVER login, /me, monitoring, logout/revoke PASS; Observer ACK403 và unauthenticated401 PASS. Manager ACK/no-CLEAR NOT_RUN do không có eligible active alarm; người dùng chấp nhận không blocker. Phase database hoàn tất, cho phép Frontend 1.
- .env không đổi; backend/gateway mặc định dùng MAIN. Validation DB blister_ai_validation_20260909_d95efdf5 vẫn tồn tại. Đã start lại container PostgreSQL có sẵn, không đổi cấu hình.
- Không chạy lại offline tests đã PASS theo yêu cầu: 88 Python/13 JS, syntax/pip PASS từ lượt trước. Diff check PASS. Chỉ tài liệu/helper ignored/backup ignored; không sửa runtime/config/migration/dependency, chưa commit.
- MAIN là primary development DB; giữ dữ liệu SIMULATION tích lũy history, REAL sau này phải đúng nguồn thiết bị. Auth MAIN đã PASS; chưa browser/TLS/concurrency/máy thật. Phase database đã chốt.

## Mốc Database runtime validation (2026-09-09)

- Auth/RBAC đã commit `6d0449cb39c9d37a4d4b327fcdf471417f22bbfc`; Event/Audit `3783428`. Các ghi chú chưa commit/chưa chạy ở mốc cũ bên dưới là lịch sử.
- **Runtime validation PASS** sau khi PostgreSQL 18.6 hoạt động. Database disposable `blister_ai_validation_20260909_d95efdf5`: migrations 001→006 và checksum/idempotent rerun PASS; 13 tables, 20 FK, 38 indexes, 3 custom triggers. Các ràng buộc quan trọng đã thử trực tiếp.
- Database chính `blister_ai` chỉ inspect read-only: bốn bảng legacy public, chưa blister.migrations. Fingerprint schema/dữ liệu trước/sau trùng khớp; không migration/ghi/xóa dữ liệu chính, không đổi .env.
- Runtime smoke SIMULATION: collection/machine STOP→RUN→STOP, 2 product OK/NG, retry dedupe, alarm raise/ACK/clear và audit PASS. Auth/API ASGI dùng PostgreSQL thật: login/roles/ACK actor/retry/logout/revoke PASS.
- Kiểm chứng: **88 Python PASS / 0 FAIL / 0 ERROR; 13 JS PASS / 0 FAIL; JS syntax/pip/diff check PASS**. Không phát hiện lỗi SQL cần sửa; chỉ tài liệu thay đổi, chưa commit.
- Đủ điều kiện bắt đầu frontend simulation-first; chưa triển khai frontend trong lượt này. Chưa kiểm chứng legacy backfill, concurrency/load, browser/TLS/LAN hoặc PLC/VisionPro thật. DB chính chưa có schema mới; chuyển đổi DB chính cần bước riêng.
- Chi tiết `Documentation/DATABASE_RUNTIME_VALIDATION.md`. Giữ database validation để review; session thử đã revoke, không lưu secret trong tài liệu.

## Mốc Authentication / RBAC (2026-09-09)

- Event phase đã chấp nhận/commit `3783428bab62019cf4ec5294211b39739fdd8cd8`; working tree clean trước Auth. Auth **chưa commit**. Các ghi chú Event chưa commit bên dưới là lịch sử.
- Thêm hai role OBSERVER/MANAGER, password Argon2id (`argon2-cffi==25.1.0` mới cài/thêm requirements), server-side opaque session, cookie HttpOnly/SameSite Strict và CSRF/Origin. Session tuyệt đối mặc định 8h, logout revoke DB, role/inactive được đọc lại mỗi request.
- Migration mới `006_auth.sql` **chưa chạy**: users + auth_sessions; không seed account. CLI `python -m database.users create --username ... --role ...` hỏi mật khẩu ẩn 2 lần; chưa chạy/chưa tạo user thật. Code vận hành mới cần schema 001→006.
- Public: root, health, login, static dashboard. Monitoring và AI HTTP cần login; POST thêm CSRF. Manager ACK `/alarms/{id}/ack` lấy actor từ session, không CLEAR, ACK+audit cùng transaction/idempotent. Observer không ACK; events AUTH bị lọc khỏi Observer theo thiết kế.
- Event producers thêm LOGIN_SUCCESS/FAILED/LOGOUT/ALARM_ACKNOWLEDGED; không ghi password/token vào audit. AI/service Python nội bộ giữ đường đọc snapshot, không HTTP vào chính backend.
- UI thêm login/logout/user-role/ACK tối thiểu; URL same-origin, không localStorage/innerHTML, logout/401 xóa dữ liệu và chặn response của session cũ. Không redesign hoặc thêm điều khiển PLC.
- Cấu hình mẫu mới WEB_ORIGIN loopback http mặc định; LAN phải HTTPS (Secure cookie), session 1–24h. .env local không đổi. Login limit 10/IP/phút/process; chưa distributed throttling/session cleanup/full user management.
- Kiểm chứng cuối: **88 Python PASS / 0 FAIL / 0 ERROR; 13 JS PASS / 0 FAIL; JS syntax/diff check/pip check PASS**. Auth qua ASGI thật nhưng DB/network giả; chưa PostgreSQL DDL/concurrency, browser/TLS/LAN thực. Có cài dependency từ PyPI, không migration/user/gateway/service thật.
- Bàn giao `Documentation/AUTH_RBAC_FOUNDATION.md`; dừng chưa commit để review. Integration PostgreSQL cô lập/bootstrap/browser là đề xuất bước sau, chưa tự chạy.

## Mốc Event / Audit foundation (2026-09-09)

- Alarm đã được chấp nhận và commit: `4a27370df2f2b11c397f552ad3366f35f8d6bbdd`. Working tree clean trước Event phase; các ghi chú chưa commit Alarm ở mốc cũ bên dưới là lịch sử.
- Event foundation đã viết, **chưa commit**: `core/events.py`, `database/events.py`; immutable business history tách khỏi product_events/alarm_events. Producer hiện có: gateway collection opened/explicitly closed, machine START/END/INTERRUPTED và connection observation/change. Không copy alarm/vỉ hoặc emit mỗi poll.
- Migration `005_event_audit.sql` **chưa chạy**: events + index + trigger chặn UPDATE/DELETE/TRUNCATE; bảng event_connection_state mutable chỉ để dedupe qua restart. Không sửa 001–004/backfill lịch sử giả; code mới cần schema 001→005.
- GET `/events`: limit 50 mặc định, 1–200; keyset cursor; start/end timezone-aware (bao gồm hai biên), category/type/source/collection/machine filters. Timestamp UTC; actor null cho producer hiện tại. Actor cho Auth tương lai chỉ nhận nội bộ, chưa có write endpoint hoặc phân quyền.
- Transaction lifecycle và event cùng commit/rollback; UUID event ổn định theo type + business identity, retry payload khác bị từ chối. INTERRUPTED là lúc phát hiện gián đoạn, metadata giữ RUN cuối; không suy diễn STOP. Connection đầu tiên đánh dấu initial_observation, stale không tạo thay đổi giả.
- Kiểm chứng: **74 Python PASS / 0 FAIL / 0 ERROR; 9 JS PASS / 0 FAIL; JS syntax PASS**. DB/HTTP/DOM giả; không migration/DB/network/service thật. Chưa kiểm chứng DDL/trigger/concurrency/PostgreSQL hoặc HTTP/browser thật.
- Giới hạn: chưa watchdog, Auth/ACK audit/vision producer/report/email/UI; pagination không phải snapshot qua nhiều request. Chi tiết `Documentation/EVENT_AUDIT_FOUNDATION.md`; dừng chưa commit để review.

## Mốc Alarm lifecycle (2026-09-09)

- Checkpoint Run Session + Product/Vision đã được chấp nhận/commit: `5f2376be1b5c39215a81f9d4b78daf1af273c0f1`; working tree clean trước phase này. Các ghi chú chưa commit ở những mốc cũ bên dưới là lịch sử.
- Alarm foundation đã viết, **chưa commit**: instance theo source/flow/code, ACK độc lập CLEAR, true liên tục/restart giữ ID, false có bằng chứng mới CLEAR; raise sau CLEAR tạo ID mới. Machine run là phiên phát sinh, có thể null.
- Migration mới `004_alarm_lifecycle.sql` **chưa chạy**: giữ active_alarms/alarm_events cũ; thêm instances, liên kết event và unique active condition. Legacy chuyển bảo thủ thành UNKNOWN, không bịa machine run/ACK/CLEAR. Code mới cần schema 001→004 trước khi vận hành.
- GET `/alarms/active`, `/alarms/history` theo flow (run_id chọn flow); history tối đa 100 instance. API lịch sử cũ giữ semantics collection. Snapshot thêm alarm_scope; UNKNOWN/stale/disconnected không tự CLEAR. ACTIVE lưu trữ không đồng nghĩa live.
- ACK chỉ hàm nội bộ, cần principal đáng tin từ Auth tương lai; không có ACK API/UI. Không mở Auth/Events/email/Excel/PLC/Vision thật. Dashboard chỉ sửa whitelist severity; AI chỉ nhận assessment UNKNOWN.
- Kiểm chứng offline: **60 Python PASS / 0 FAIL / 0 ERROR; 9 JS PASS; JS syntax PASS**. Không gọi DB/network/service thật. Chưa kiểm chứng PostgreSQL DDL/backfill/concurrency, browser thật hoặc thiết bị; chưa có watchdog. Ngưỡng tốc độ vẫn là mô phỏng.
- Bàn giao chi tiết contract, migration, giới hạn và các file: `Documentation/ALARM_LIFECYCLE.md`, `Documentation/FIX_PROGRESS.md`. Dừng chưa commit, chờ review; chưa tự chạy integration hoặc phase khác.

## Mốc Product / Vision lifecycle (2026-09-08)

- Hoàn thiện trên Run Session còn chưa commit; HEAD vẫn `d2a2b09`. Không commit phase Product/Vision hoặc phần Run Session trong lượt này.
- Gateway `build_frame` chỉ lấy telemetry + cờ product_event. `record_frame` chỉ cấp ID qua ProductManager khi có machine_run hợp lệ; tạo `product_events` cùng transaction với sample. Vision chạy sau commit bằng ID đã lưu; `record_inspection` lưu kết quả cuối, không giữ khóa flow trong lúc inspect.
- Tạo migration `003_product_events.sql`, chưa áp dụng: trigger ID, FK sample/collection, guard active RUN. Không backfill giả dữ liệu cũ; FK mới NOT VALID cho lịch sử nhưng bảo vệ ghi mới. Phải có schema 001→002→003 trước khi chạy pipeline mới; chưa gọi DB thật.
- Source SIMULATION và timestamp inspection được simulator trả rõ; timestamp product/API cũ vẫn là thời điểm trigger, thêm inspection_timestamp riêng. OK→OK, NG→NG, ERROR/TIMEOUT→UNKNOWN; hỗ trợ ghi mismatch. inspection_time=0 là giá trị mô phỏng, không phải benchmark.
- Retry cùng frame/result không tăng sản lượng; khác payload/ID/source bị từ chối. Trigger pending giữ ID qua lỗi DB; kết quả cache trong một lượt retry. Sau process crash chưa có worker tự quét pending toàn hệ thống; không tự tạo kết quả giả.
- API /snapshot, /analytics/all, /vision-result, /production-summary, /vision-summary thêm machine_run_id tùy chọn cho **phạm vi sản phẩm**; machine/telemetry/alarm vẫn theo collection. Trả product_scope để phân biệt. Total=OK+NG+ERROR+TIMEOUT; pending_count riêng; OK/NG% chia OK+NG, mẫu số 0 trả null.
- Dashboard chỉ sửa validator/chart/tooltip để chấp nhận ERROR/TIMEOUT; không redesign. AI rule chỉ phân biệt pending với chưa có vỉ, không thêm AI feature. Legacy vision_* ghi public vẫn tồn tại, không thuộc pipeline mới hoặc nguồn API mới.
- Kiểm chứng offline: **47 Python PASS / 0 FAIL / 0 ERROR; 9 JavaScript PASS; JS syntax PASS**. Kịch bản STOP→RUN→OK/NG/OK→STOP cho Total=3/OK=2/NG=1 cùng machine run; tests giữ ID, retry, mismatch, source, pending, filter và API thống nhất. DB/network đều giả; chưa kiểm thử PostgreSQL DDL/constraints/concurrency, browser thật, camera hoặc thiết bị.
- Giới hạn có chủ đích: kết quả đến muộn được ghi cho trigger hợp lệ đã có, kể cả collection đã kết thúc, và vẫn thuộc machine run ban đầu. Không nhận trigger mới ở STOP/UNKNOWN; báo cáo chốt bất biến chưa triển khai nên thống kê lịch sử có thể cập nhật khi pending hoàn tất.

## Mốc Run Session foundation (2026-09-08)

- Baseline gốc: `75f913d`; sửa 27 regression tests đã commit thành `d2a2b09` (`test: align regression tests with snapshot architecture`). Working tree đã clean trước phase Run Session. Các ghi chú lỗi import cũ bên dưới là lịch sử, không còn áp dụng.
- Phase Run Session đã viết code nhưng **chưa commit/chưa chạy trên DB thật**. `blister.runs` và GET `/runs` vẫn là phiên gateway/thu thập. Bảng mới `blister.machine_runs` chứa lần máy STOP→RUN→STOP; GET `/machine-runs?collection_run_id=` trả tối đa 100 lần chạy.
- Migration `002_machine_runs.sql` thêm `runs.flow_id`, bảng machine_runs và `samples.machine_run_id`; sản phẩm liên kết qua sample, không lưu trùng totals. Không sửa migration 001, không backfill/đoán phiên lịch sử. **Chưa áp dụng migration**; ingestion mới cần schema 002 và phiên thu thập mới.
- Transition dựa running/connected và freshness (ngưỡng cấu hình, mặc định 5 giây), không dựa speed. Chỉ STOP→RUN đã quan sát mới mở; RUN đầu tiên/UNKNOWN/disconnected không mở. Retry cùng frame không tạo phiên/sản phẩm trùng.
- Một flow định danh bằng `(source, flow_id)`; gateway FakePLC dùng `SIMULATION/simulation-main`. Startup mới cùng flow dùng khóa transaction, đánh dấu phiên máy cũ INTERRUPTED/RESTART và kết thúc collection cũ để chặn writer cũ. Không resume máy từ giả định; phải quan sát STOP→RUN lại. Hai gateway cùng flow là takeover, không vận hành song song.
- `ENDED/STOP` có ended_at là timestamp STOP; `INTERRUPTED` có ended_at là lần RUN xác nhận cuối, không phải STOP thật. Duration chỉ trả cho ENDED. ACTIVE là trạng thái lưu, không chứng minh live: crash im hoàn toàn chỉ được xử lý khi restart/mẫu tiếp theo; chưa có watchdog nền.
- Kiểm chứng offline: **36 Python PASS / 0 FAIL / 0 ERROR**, **8 JS PASS**, JS syntax PASS. 9 test mới dùng repository thật với cursor/transaction giả, bao phủ transitions/retry/product links/restart/old writer/API. SQL constraints chỉ kiểm tra cấu trúc; chưa kiểm thử PostgreSQL hoặc cạnh tranh transaction thật.
- Không chạy migration, gateway/service thật, DB/network/PLC/Vision thật. Không thêm UI/auth/email/Excel/AI/alarm ACK/events. Dừng để người dùng review diff trước commit phase. Chi tiết bàn giao: `Documentation/FIX_PROGRESS.md`.

## Trạng thái ưu tiên khi khôi phục — sau refactor dở và thiết kế SCADA

- Git: đã khởi tạo repository; người dùng cho phép tạo baseline với message `chore: establish pre-SCADA development baseline` sau kiểm tra staged. `.env` local giữ nguyên, bị ignore; `.env.example` chỉ chứa cấu hình mẫu/placeholder. Mốc kiểm thử trước baseline: Python 2 lỗi import module (chưa chạy test nghiệp vụ), JavaScript 8 PASS, syntax dashboard PASS. Baseline lưu trạng thái refactor đang dở, không xác nhận hệ thống đã hoạt động; tra commit thực tế bằng Git log. Không đổi Python/JS/SQL/dependency, không migration hoặc ghi database trong bước Git.

- Ràng buộc người dùng bổ sung: simulation-first, toàn bộ tầng nghiệp vụ/UI/reporting độc lập PLC addresses; mapping chỉ trong adapter phía server. FakePLC/MitsubishiPLC dùng chung PLCInterface; Vision Simulator/VisionPro dùng chung normalized contract. Web chỉ supervisory, PLC giữ realtime/interlock/safety; chưa cho phép thêm lệnh máy thật. Nguồn SIMULATION và quality UNKNOWN/NOT_AVAILABLE phải rõ, không giả định thông số thật. Đã lưu vào AGENTS.md và mục 2.1–2.3 tài liệu thiết kế; lần cập nhật này chỉ sửa tài liệu.

**Các mô tả kiến trúc/tiến độ ở mục 3–6 bên dưới là mốc đợt 1–2, đã có phần lỗi thời; không dùng chúng để xác nhận code hiện tại hoạt động.**

- Code mới: `gateway/main.py` nối FakePLC → Vision mô phỏng → Frame → `database/repository.py`; sample, sản phẩm và alarm được ghi theo run. `database/service.py` cung cấp snapshot nhất quán cho FastAPI và AI. Có cấu hình chung `core/settings.py`, `.env.example`, `requirements.txt`, migration schema `blister`.
- Refactor chưa hoàn tất: dashboard còn hợp đồng cũ (đếm OK+NG, chưa nhận ENDED/DISCONNECTED); test Python còn import hàm đã bỏ. Kết quả 35 test đạt bên dưới chỉ là mốc cũ. Kiểm tra cú pháp trước đó không thay thế kiểm thử chức năng.
- Lần kiểm tra runtime chỉ đọc trước yêu cầu thiết kế: PostgreSQL có các bảng legacy `public`, chưa có schema `blister`; API mới trả 503, tiến trình cũ còn ghi legacy. Không coi đây là trạng thái dịch vụ được tái kiểm tra trong lần viết thiết kế. Chưa có Git repository tại thư mục dự án ở lần kiểm tra đó.
- Đã có backup trước refactor: `Database_Backup/code_before_refactor_20260907_a.zip` và `Database_Backup/blister_before_refactor_20260907_a.dump`; chưa thử phục hồi. Không restore đè database đang dùng.
- Yêu cầu mới nhất: **thiết kế trước, chưa triển khai toàn bộ Web SCADA**. Đã tạo `Documentation/SCADA_DASHBOARD_DESIGN.md`: giữ LOGIN + tám mục HOME/OVERVIEW/PRODUCTION/VISION/EVENTS/ALARMS/HISTORY/AI ASSISTANT; layout cố định, quality/stale, nguồn widget, API/schema, quyền, lifecycles, Excel/email/AI và tiêu chí nghiệm thu.
- Quyết định thiết kế: RUN/STOP khác lifecycle phiên; ACK khác CLEARED; header live khác phiên lịch sử đang xem. Không tự gộp trang hoặc thêm điều khiển PLC. Auth, occurrences/ACK, watchdog, export, email và schema mở rộng trong tài liệu đều là **đề xuất**, chưa triển khai.
- Lần viết thiết kế chỉ thay đổi Markdown; đối chiếu tên file/API và nội dung tài liệu, không chạy migration, dịch vụ, generator, test ứng dụng hoặc gửi email. Bước tiếp theo: thống nhất thiết kế rồi hoàn tất nền refactor/API/schema/tests trước triển khai giao diện theo lộ trình trong tài liệu.

Mốc xác minh: đọc code/tài liệu, kiểm tra cú pháp và tái hiện logic cô lập; kiểm tra dịch vụ local chỉ đọc. Chưa kiểm thử end-to-end hoặc thử thiết bị. Báo cáo chi tiết: `Documentation/PROJECT_REVIEW_2026-09-07.md`.

## 1. Mục tiêu và cách cộng tác
- Đồ án: **Design and control of a high-speed blister pack sorting system using machine vision**.
- Xây dựng máy kiểm tra/phân loại vỉ thuốc OK/NG, Web SCADA/HMI giám sát và AI hỗ trợ chạy local.
- Người dùng làm rõ giai đoạn: đang xây dựng nền phần mềm bằng mô phỏng; chỉ tích hợp PLC thật, VisionPro và thiết bị thật sau khi nền đã ổn định và phù hợp. Chưa có kết nối phần cứng là phạm vi giai đoạn hiện tại, không phải lỗi cần khắc phục ngay.
- Ưu tiên sửa: mô phỏng có sự kiện vỉ và trạng thái máy nhất quán, kiểm chứng luồng đầu-cuối, thống kê/cảnh báo/AI dùng cùng dữ liệu; chuẩn bị giao diện PLC/Vision để gắn driver thật sau. Không yêu cầu có thiết bị thật mới sửa được phần mềm.
- Mô phỏng cần tình huống chạy/dừng, OK/NG, alarm phát sinh/hết, timeout/mất kết nối và khởi động lại; ghi rõ nguồn mô phỏng. Kết quả thử mô phỏng không chứng minh độ chính xác Vision hay năng suất máy thật.
- Người dùng đang học PLC, không chuyên CNTT; cần hướng dẫn tiếng Việt cụ thể và thay đổi bám sát file thực tế.
- Mong muốn giao diện: một màn hình giám sát công nghiệp cố định, vùng thông tin rõ ràng; chatbot riêng có cuộn nội dung và Enter để gửi.
- Người dùng yêu cầu duy trì context và quy tắc cộng tác trong dự án. Xem `AGENTS.md`.

## 2. Phần cứng và bối cảnh được bàn giao
- Current HW-R02 checkpoint: Mitsubishi Q33B với rack order Q61P → Q04UDEHCPU → QY42P → QX42 → QD75MH4. `QD75MH4` là motion module final cho revision này; servo topology và verification gaps xem `Documentation/HARDWARE_INTEGRATION_HANDOFF.md` và `Documentation/PLC_DEVICE_MAP.md`.
- Axis assignment hiện tại: X=HF-KP23, Y=HG-KRO53B, Z=HG-KR13B, conveyor=HG-KR13; XYZ amplifier=MR-J4W3-444B và conveyor amplifier=MR-J4-10B. Hệ thống chưa wired/commissioned và không safe-to-run.
- Q03UDV, QD75D2N, QD77MS4, HC-MFS13, IP cũ và mapping cũ là **LEGACY / SUPERSEDED / DO NOT USE FOR CURRENT COMMISSIONING**. Active device map chỉ nằm trong `Documentation/PLC_DEVICE_MAP.md`; mọi address/protocol/IP hiện vẫn TBD/UNVERIFIED.
- Chưa có Mitsubishi driver hoặc VisionPro/Basler adapter trong source. Không chọn MC Protocol/library/IP từ ví dụ lịch sử; phải xác minh ở H1 trước khi triển khai.
- PLC giữ điều khiển thời gian thực/an toàn; AI chỉ hỗ trợ. Chưa có bằng chứng về năng suất hoặc độ chính xác trên máy thật.
## 3. Kiến trúc đang có trong code
```text
FakePLC → gateway → PostgreSQL ← vision mô phỏng (đường chạy riêng)
                          ↓
                       FastAPI ← dashboard HTML/CSS/JS
                          ↑
AI: lấy analytics + latest alarm → rule engine → Ollama → câu trả lời
```
- `gateway/main.py`: tạo `FakePLC`, ghi dữ liệu máy và alarm, vòng lặp 1 giây; chưa gọi Vision.
- `gateway/plc/interface.py`: giao diện PLC; `fake_plc.py`: dữ liệu ngẫu nhiên.
- `core/product_manager.py`: sinh mã vỉ BL + UUID (34 ký tự), tránh bắt đầu lại ID giữa các phiên; chưa nối sự kiện vỉ với telemetry.
- `gateway/database/`: connection/logger đang được gateway chính sử dụng; còn các file logger/connection cũ ở cấp gateway, cần kiểm tra nơi sử dụng trước khi dọn.
- `backend/main.py`: FastAPI; API mới `/machine-status` (đợt 2) cùng API `/`, `/machine-data`, `/vision-result`, `/alarm-history`, `/production-summary`, `/vision-summary`, `/analytics/all`, `/latest-alarm`, `/ai-chat`, `/ai-diagnosis`.
- `backend/database.py`: kết nối PostgreSQL. Các bảng được dùng: `machine_data`, `vision_result`, `production_data`, `alarm_history`.
- `dashboard/`: HTML/CSS/JS và Chart.js qua CDN; URL API gắn cố định `http://127.0.0.1:8000`; polling thống kê 5 giây, lịch sử alarm 10 giây, mẫu mới nhất 2 giây; kiểm tra tuổi mẫu tại UI mỗi 0,5 giây. Theo chat cũ frontend được mở bằng VS Code Live Server; chưa kiểm tra giao diện chạy trong phiên này.
- `ai_agent/`: lấy API có timeout/validate → xây context lịch sử → luật ngưỡng → prompt → Ollama; lỗi upstream trả JSON có mã lỗi qua FastAPI. Cấu hình `qwen2.5:1.5b`, `http://localhost:11434/api/generate`. Chưa thấy RAG, tự chọn công cụ, tích hợp n8n/Qdrant trong code.
- `vision/`: kết quả OK/NG ngẫu nhiên; `vision_trigger.inspect_product(product_id)` bổ sung mã vỉ rồi ghi DB. Chưa đọc ảnh/camera thật. Thời gian kiểm tra trong mô phỏng là giá trị cấu hình, không phải số đo hiệu năng.

## 4. Môi trường và cách chạy tham chiếu
- Thư mục dự án: `D:\Blister_AI_System`; Windows PowerShell; `venv/pyvenv.cfg` ghi Python 3.14.0.
- Theo lịch sử: PostgreSQL chạy Docker, container tên `blister-postgres`; đã dùng Ollama local. Trạng thái hiện tại chưa được kiểm tra.
- Chạy từ thư mục gốc; ví dụ backend: `.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload`.
- Gateway: `.\venv\Scripts\python.exe -m gateway.main` — vòng lặp liên tục và **ghi DB**, chỉ chạy khi cần tạo dữ liệu mô phỏng.
- AI chat đã được gọi từ backend; không cần mở CLI chat riêng để dùng chatbot web. `ai_agent/chat.py` là giao diện CLI tùy chọn.
- Chưa thấy manifest dependency hoặc cấu hình Docker Compose trong danh sách file đã kiểm tra. Chưa xác minh quy trình dựng lại môi trường từ đầu.
- `Database_Backup/blister_ai_backup.sql` là backup lịch sử, không phải bằng chứng schema DB đang chạy.

## 5. Tiến độ sửa — đợt 1 và 2
- Người dùng đã yêu cầu bắt đầu cùng sửa dự án theo các nhóm đã rà soát. Ưu tiên nền mô phỏng; chưa tích hợp phần cứng.
- Đã sửa R02: CRITICAL/HIGH được rule và UI nhận diện; màu mức lạ không xanh. Bản ghi cuối được ghi rõ là lịch sử, chưa xác nhận active/cleared.
- Đã sửa R05: simulator luôn có mã vỉ, trigger giữ ID đầu vào, logger kiểm tra trường bắt buộc trước kết nối; chạy trực tiếp simulator chỉ preview, không ghi DB.
- Đã sửa R07: HTTP có timeout, kiểm tra status/JSON/cấu trúc analytics và alarm; offline không thành NO_ALARM; backend trả lỗi AI có cấu trúc 502/503/504. Câu hỏi rỗng/quá 2000 ký tự bị từ chối.
- Đã sửa R08: nội dung chat/alarm/defect hiển thị bằng textContent/DOM, không dùng innerHTML.
- Sửa một phần R01/R03/R04/R09/R10/R13: bỏ nhãn trạng thái máy cố định; ghi rõ tốc độ/counter là lịch sử; lỗi polling xóa số cũ; NO_ALARM không undefined; UUID cho ID mới; bỏ chat/ID/div trùng và CSS chat ghi đè; thiếu Chart không làm chết dashboard; chặn gửi chat đồng thời, thêm trạng thái chờ và giới hạn dữ liệu trong prompt.
- Kiểm chứng: 16 unittest Python + 5 test Node VM đạt; cú pháp Python/JS đạt. Các test dùng mock HTTP/DB, không chạy generator thật, không ghi DB hoặc kết nối PLC. Chưa thử giao diện browser thực hoặc luồng end-to-end với database.
- Lệnh từ gốc dự án: PowerShell chạy .\venv\Scripts\python.exe -B -m unittest discover -s tests -v; chạy node --test tests/dashboard.test.cjs. Không dùng discover toàn repo vì các script test cũ có tác dụng phụ.
- Đợt 2: thêm /machine-status với tuổi mẫu/ngưỡng 5 giây; dashboard dùng mẫu tốc độ thật từ DB và timestamp, tự bỏ số quá hạn; AI đọc mẫu mới nhất riêng với lịch sử. Luật alarm chung tại core/alarms.py, LOW_SPEED chỉ khi running=True. API giữ source/RUN/servo UNKNOWN vì bảng legacy chưa lưu. Backend đặt connect/statement timeout; service mới đóng kết nối khi lỗi.
- Kiểm chứng mới nhất đợt 2: 27 test Python + 8 test JavaScript đạt (35 tổng); chỉ mock, chưa thực thi SQL mới hoặc browser thực. PostgreSQL vẫn không truy cập được qua kiểm tra read-only; chưa migration/ghi DB. SQL timestamp legacy dùng timezone session DB, cần xác minh khi có DB.
- Chi tiết phạm vi và hạn chế: Documentation/FIX_PROGRESS.md. Báo cáo PROJECT_REVIEW_2026-09-07.md là hiện trạng trước sửa, không phải danh sách lỗi vẫn còn nguyên.

## 6. Phần còn lại và bước tiếp theo
- R01/R03 còn lại: heartbeat và nguồn/RUN/servo cần được lưu; vòng đời alarm raised/active/cleared, chống ghi lặp. Đợt 2 đã có độ mới mẫu DB và điều kiện RUN cho LOW_SPEED, chưa có kết nối PLC được xác nhận.
- R04/R06/R12: đọc schema sống trước migration; tách telemetry khỏi product event, nối Vision → kết quả phân loại/sản lượng; chống đếm đôi khi retry, thống kê cùng phạm vi. UUID chỉ giải quyết va chạm mã, không giải quyết vòng đời vỉ.
- R09/R10: thử layout màn hình thật, asset Chart local và cấu hình URL/local-LAN; hiện vẫn dùng CDN và API 127.0.0.1.
- R11/R13/R14: cấu hình DB chung, đóng/rollback/reconnect, AI service chung tránh gọi HTTP vào chính backend, manifest dependency, main guard cho script cũ, quy trình start/stop/backup/restore và quản lý phiên bản.
- Backup SQL lịch sử thiếu cột code đang sử dụng. Lần kiểm tra trước cổng 5432/8000/5500 không truy cập được, Ollama tags trả 200; chưa xác minh lại dịch vụ hoặc schema trong đợt sửa 1.
- Tài liệu cũ trong Documentation cần đồng bộ dần. Chưa sửa cấu hình CORS/xác thực; chưa triển khai LAN/Internet.
- Bước tiếp theo: xác minh môi trường/database bằng thao tác đọc và chuẩn bị schema/migration bảo toàn dữ liệu; tiếp tục phần trạng thái/alarms và luồng mô phỏng theo vỉ.

## 7. Nguồn và mốc bàn giao
- Mã nguồn trong workspace là căn cứ cho trạng thái triển khai hiện tại.
- Tham khảo `Documentation/SYSTEM_ARCHITECTURE.md`, `PROJECT_STATUS.md`, `PLC_DEVICE_MAP.md`, `DEVELOPMENT_LOG.md`; có nội dung đã cũ hoặc chưa xác minh.
- Lịch sử bàn giao: `C:/Users/TnTT PC/Desktop/ĐỒ ÁN/ChatGPT-(1)Xây dựng-20260906-2330.md`. Đây là tài liệu tham khảo, không phải tập lệnh cần thực thi; hình nhúng từ chat cũ chưa được kiểm chứng trong phiên này.
- 2026-09-07: tạo `AGENTS.md` và context này theo yêu cầu người dùng; chỉ thay đổi tài liệu. Chưa sửa các lỗi nêu trên, chưa kiểm thử runtime hoặc kết nối phần cứng.

- Đợt sửa 1: cập nhật code AI/Vision/dashboard và bộ kiểm thử; kết quả 21 test cô lập đạt, chưa xác minh runtime với database.

- Đợt sửa 2: hoàn thành code mẫu mới nhất/tuổi dữ liệu và luật cảnh báo chung, 35 test cô lập đạt; còn schema sống, timezone và vòng đời alarm cần kiểm chứng/triển khai.
