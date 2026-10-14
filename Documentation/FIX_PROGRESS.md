# Tiến độ sửa — các đợt 1 và 2

## 2026-10-14 — S-V0.3 FINAL REVIEW / OPERATOR ACCEPTED

- Operator approved REAL Basler acA1300-30gm / YOLO26n integration, Overview annotated frames, Vision metadata and recovered continuous preview; accepts approximately 2–5 FPS. Historical pending operator notes below are superseded. DETECTED remains NOT_EVALUATED, never QUALITY_OK.
- Final regression: Vision 77 PASS; full Python 273 PASS / 0 FAIL / 0 ERROR, plus 24 separate calibration tests SKIP in backend venv; JS 92 PASS; external worker offline doubles 5/5 PASS; AST 96 S-V0.3 files (+4 pending calibration), JS syntax/pip/diff PASS.
- Scope-only commit message: `feat: integrate basler vision live preview into scada`. Preserve unrelated CAM-CAL-01 files and shared-doc changes outside index. No runtime edit, reset, camera/PLC access, DB migration, push or tag during this review.
- External worker backup and hashes verified; exact unified diff and replay instructions saved in `Documentation/VISION_V0_LIVE_PREVIEW.md`. No credentials/model/dataset/runtime files staged. FakePLC, SimulatedVision, production statistics and PLC Device Map unchanged.
- Next checkpoint CAM-CAL-01 only: reported 1280×960 / 15×9 inner corners / 6×7 mm cells require dimension orientation and real print-size confirmation; camera→gantry transform remains unverified. Digital Twin deferred to end of project.

## 2026-10-13 — S-V0.3 restore continuous preview at 5 FPS (UNCOMMITTED)

- Reproduced freeze path with an offline test: an early timer cleared its handle, then GET returned before its deadline without scheduling another callback. Watchdog subsequently aged the stationary frame to STALE. Fixed integer rounding/minimum timer delay and explicit rearm; no broad rollback needed.
- Inspected all 11 pre-optimization backup files and compared source. The backup is partial and would remove newer safety fixes if blindly restored. No file copied back; all pending S-V0.3 integration preserved.
- Set shared backend/bridge/publisher default and `.env.example` to 5 FPS; browser never polls faster than 200 ms even with faster server hints. A/B restart commands now explicitly use 5. Existing auth, TTL, same-frame pairing, latest-only queue, WebSocket and temporary-error handling preserved.
- Vision 77 PASS; full Python 273 PASS / 0 FAIL / 0 ERROR; JS 92 PASS / 0 FAIL; AST 96 files, JS syntax and diff checks PASS. Tests include 60 simulated seconds, changing revisions/images, 429/transport/STALE recovery without reload, 300 accepted paired frames and producer expiry. The new long ASGI fixture uses one producer session with advancing sequence, matching the real contract.
- No physical camera execution or stable REAL PASS claim; operator must confirm moving frames for 60 seconds. No PLC/model/DB/dependency change; no commit/tag/push. Instructions in `Documentation/VISION_V0_LIVE_PREVIEW.md`.

## 2026-10-13 — S-V0.3 preview 429 stability (UNCOMMITTED)

Historical step; stable defaults and timer fix are recorded above.

- Recovered without reset: HEAD `af36758`, 15 modified + 8 untracked files. The previously declined frontend command had not applied; the earlier backend bucket change had. All pending S-V0.3 work preserved.
- Fixed frontend clearing a fresh preview and falsely reporting OFFLINE on 429. RATE_LIMITED/TRANSPORT_ERROR retain only the original fresh image; watchdog expires it to STALE. Confirmed camera OFFLINE/ERROR, 401/logout and 403 still clear; hidden tab reports PAUSED. Duplicate 200 recovers display status without renewing age.
- GET uses a bounded two-token jitter allowance, refilled at configured FPS, shared across tabs of one session; four viewers/four sends remain. POST limiter/security unchanged. Server reasons RATE_LIMIT/VIEWER_LIMIT/BUSY and Retry-After are testable; unrecognized reason stays UNKNOWN. Fixed diagnostics reset during GET/decode and added frame/success age plus elapsed backoff.
- Added regression coverage for original TTL, repeated 429, no tight retries, 200 recovery, camera/transport separation, two tabs sharing quota, fifth-viewer rejection, busy sends and auth preservation. Vision 76 PASS; full Python 272 PASS / 0 FAIL / 0 ERROR; JS 90 PASS / 0 FAIL; AST 96 files, both JS syntax checks, pip and diff checks PASS.
- The operator-described screenshot shows only HTTP 200, so the real 429 detail remains NOT VERIFIED. No live camera execution, performance claim, DB change, dependency change, commit/tag/push. Exact operator restart/retest: `Documentation/VISION_V0_LIVE_PREVIEW.md`.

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

## 2026-10-12 — S-V0.2 Vision V0 SOFTWARE FINAL REVIEW PASS

- Reconciled from baseline HEAD `2b03a870de2c576118c7d709191771254df45eaa`; final review xác nhận đúng 18 tệp S-V0.2. Git/source vẫn là authority; không coi hash này là HEAD vĩnh viễn.
- **PLC Device Map / Mitsubishi integration FROZEN theo yêu cầu mới** trong khi operator viết lại Ladder. Không tiếp tục các next-step PLC ở lịch sử bên dưới. Bước tiếp theo S-V0.3: review điểm nối publisher vào worker ngoài repo; chưa được tự nối/chạy camera thật.
- Thêm contract detection-only `VisionObservationV0`, service-auth POST `/internal/vision/observations` mặc định disabled, latest RAM store, authenticated GET `/vision/observation`, publisher standard-library và vùng Detection Only trong trang Vision. Không đổi Inspection/Product_ID/OK-NG, simulator, Gateway, MC Reader hoặc database.
- WebSocket `/ws/snapshot` giữ auth/session/Host/Origin; typed Vision chỉ cho client opt-in subprotocol `vision-observation-v0.1`. Hai pending slots riêng, không starvation; legacy clients chỉ nhận snapshot gốc. Freshness/REST fallback và source camera độc lập collection; không renew dữ liệu cũ. Local mode, single worker, no Cloudflare ingest/multiworker claim.
- Đã đọc external `basler_yolo.py`, pyvenv.cfg và metadata/checksum `best.pt`; không sửa/copy/run. Checkpoint 5,438,725 bytes, SHA-256 `8dd19738476dcdb0101aa6e9f7b235f625fc3bda58f2c148569fc6bbc0d84cf5`. Static pickle-opcode metadata có yolo26n.yaml và names 0:Blister; không load model/GPU. Camera settings/FPS vẫn user-reported; chưa real smoke.
- Final offline checks: Vision **48 PASS**, full Python **243 PASS**, JS **72 PASS**, AST **90 files PASS**, JS syntax/pip/diff PASS. Tests dùng doubles; không camera/PLC/main DB/service thật. Dependencies/.env không đổi; không migration/DB writes. Final review chạy lại toàn bộ kết quả trên PASS, không sửa runtime/test. Commit chốt: `feat: add vision v0 observation pipeline for scada`; hash/trạng thái commit tra Git log. Không tag/push.
- Hướng dẫn cấu hình, reproduce offline demo, source evidence, integration seam vào worker ngoài repo và limitations: `Documentation/VISION_V0_INTEGRATION.md`. Worker attachment và REAL camera smoke là bước sau, cần review/authorization riêng. MISALIGNED không được thêm vào canonical taxonomy.

## 2026-10-12 — SW-MC-02 Reusable Mitsubishi read-only reader (FINAL REVIEW PASS)

- Baseline `44f9e9d`, hai tài liệu context/progress đã có edits; giữ toàn bộ thay đổi trước. Trước: code giao thức/socket nằm trong CLI. Sau: chuyển nguyên config/build/parse/decode sang `gateway/plc/mc_udp.py`, thêm `MitsubishiMCUDPReader` với config cố định, offline preview và explicit one-read. CLI dùng cùng implementation, không duplicate frame logic hay đổi schema/evidence gate/exit codes.
- API chỉ D-word read 0401/0000, uint16/int16/uint32/int32, timeout 0.1–10s, một send/receive mỗi invocation, no retry/poll/write. Không default D100/map; 32-bit là hai word cần được duyệt. Result/error thêm request/sender/transport/error kind; không biến timeout/thông tin thiếu thành số 0. Evidence records không tự chứng thực hoặc tự tiêu thụ one-use approval.
- User bàn giao D100=833 / end code 0000 / valid frame / GX=833 từ lần thành công khác; ghi đúng user report, không sửa lịch sử WinError 10054. Không live test trong lượt này. Tương quan D100:D101→66369/10 và D104:D105→signed -20/10 được ghi là giả thuyết, thiếu Ladder/QD75/HMI cross-reference; X/Y/Z semantic map chưa duyệt.
- Bổ sung tài liệu giải thích Python có số dòng/API/giới hạn và cập nhật device map/probe docs. SIMULATION/factory REAL guard, PLCInterface/Gateway/settings, database/frontend/WebSocket/Product Sensor/Ladder/parameters giữ nguyên; không tạo synthetic sort acknowledgement cho real telemetry, không sửa ignored live config/log.
- MC focused **32/32 PASS**, full Python **212/212 PASS**, AST **83 files PASS**, diff check PASS. 11 adapter tests mới dùng mocked UDP, guard import/preview không network/config-runtime side effects; 21 probe tests đổi mock target sang module được extract. Lần focused đầu một fixture unit rỗng bị chặn ở constructor; đổi fixture null để test live gate, giữ validator nguyên; focused/full sau PASS.
- Final review chạy lại focused **32/32**, full Python **212/212**, AST **83 files**, diff check **PASS**. So sánh AST builder/parser/config validator với baseline và xác nhận interface/factory/main/settings/FakePLC unchanged; không đổi logic code/tests. Staged check phát hiện blank EOF trong module mới, đã bỏ và chạy lại focused/full/AST/staged check trước commit. Chốt đúng 9 tệp SW-MC-02 với message `feat: add reusable read-only mitsubishi mc udp reader`; hash/trạng thái commit xem Git log và báo cáo bàn giao. Không tag/push.
- Đã ghi đánh giá authorization: mỗi explicit call vẫn có evidence gate trước socket, không tự load/reuse consumed record; chưa có enforce one-use/expiry/revocation. Continuous monitoring cần operator approval mới theo phiên/scope/rate/thời hạn và session guard kiểm tra trước mỗi read, tách policy/GX reference khỏi transport ở phase integration; không triển khai polling hay bypass trong phase này.
- Hardware accessed NO, PLC writes NO. Còn lại: Ladder writers/word order/sign/scale/unit, physical axis binding và snapshot consistency; normalized MitsubishiPLC/REAL pipeline cần phase riêng sau Device Map, không tự enable.

## 2026-10-10 — SW-MC-LIVE-01 Execute first real read (TRANSPORT FAIL; không retry)

- Operator explicit confirm approval + máy stationary/safe, không motion, không người trong hazardous area; báo active setting/network/GX checks PASS. Ghi đúng nguồn operator, không bịa độc lập safety/parameter readback. User cho phép dùng expected_raw=5904 từ ảnh ~17:04 như historical reference, semantic UNKNOWN/identity 1/0/raw_word.
- Existing validator và offline preview PASS; runtime source không đổi. Chạy đúng 1 live invocation D100/uint16/1 word tới 192.168.0.10:5040 UDP/Binary/3E/0401-0000, timeout3s, 0 retries; tool window 17:32:13–17:32:17 Asia/Saigon. Request: `50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 64 00 00 a8 01 00`.
- CLI exit1/READ_FAILED: `UDP socket error: [WinError 10054] An existing connection was forcibly closed by the remote host`. Không response hex/sender/end code/decoded value; Transport FAIL, value INCONCLUSIVE; không timeout. Một sendto attempt theo source nhưng CLI không chỉ ra lỗi ở socket operation nào, không packet capture nên không xác nhận successful delivery hoặc root cause.
- Full output lưu ignored `.runtime/mc_live_20261010_173213.json`; config ghi authorized invocation đã dùng, không tự chạy lại. PLC writes/device khác/machine commands NO. Giữ toàn bộ Git changes trước; chỉ local config/log và hai handoff docs thay đổi; không Gateway/DB/frontend/source/test change, không commit. Bước tiếp: review kết quả; chưa có real MC response thành công, mọi read tiếp theo cần yêu cầu mới.

## 2026-10-10 — SW-MC-LIVE-01 First real read request (BLOCKED; chưa gửi)

- Approval một request D100/uint16/1 word được tái xác nhận, không xin lại và chưa sử dụng. Giữ HEAD `44f9e9d` cùng mọi doc changes chưa commit; không sửa runtime.
- Operator báo Open Setting/network/GX verification PASS. Ghi đúng operator report vào local JSON; không bịa thời điểm/phương pháp parameter readback. Mạng có evidence cục bộ trước đó 192.168.0.20/24 on-link, không gửi packet kiểm tra thêm.
- GX evidence mới từ user text: ảnh ngày 2026-10-10 khoảng 17:04 local, D100=5904 decimal word; không trực tiếp xem ảnh, không đọc các device khác. expected_raw giữ null chờ fresh immediate pre-read value/time; 20 obsolete, semantic UNKNOWN.
- Thiếu explicit safe machine condition và fresh reference ngay trước test nên dừng trước live theo yêu cầu. Offline preview config mới PASS/exit 0, 1 D100 word, 0401/0000, max_attempts=1; không có response/end code, không transport hoặc value cross-check thật. Config live gate chưa đạt vì expected_raw null.
- Chỉ ignored config/context/FIX_PROGRESS thay đổi; code/tests/Gateway/database/frontend không đổi, không commit. Bước tiếp: safe condition + fresh GX value/time, sau đó mới đánh giá đủ điều kiện để gửi đúng một request, không retry.

## 2026-10-10 — SW-MC-LIVE-01 Final evidence (APPROVAL PASS; LIVE BLOCKED)

- Giữ HEAD `44f9e9d` và mọi thay đổi tài liệu chưa commit. Ghi approval explicit của người dùng ngày 2026-10-10: đúng một read-only 0401/0000 UDP/Binary/3E tới Q04UDEHCPU `192.168.0.10:5040`, D100/uint16/1 word, không thiết bị khác. Chưa dùng approval; lượt preparation không execute live.
- Config ignored ghi approval/raw scope có thật; expected_raw đổi từ ảnh cũ 20 sang null để chờ GX mới. Semantic UNKNOWN, scale=1/offset=0/unit=raw_word chỉ identity decoding. GX/active evidence còn rỗng; không giả lập readback/scaling/PLC parameter/safe state.
- Đọc local `ipconfig` và `route print -4`: Ethernet 2=`192.168.0.20/24`, route tới `192.168.0.0/24` on-link qua IP này. C route PASS chỉ ở tầng PC, chưa xác minh reachability PLC. Không ping/scan/gửi request.
- A approval PASS; B active setting PENDING; C local route PASS; D fresh GX D100/timestamp PENDING; E safe condition PENDING; F live config PENDING. Schema không có network/safe-state fields, các điều kiện này phải được operator kiểm tra riêng.
- Offline preview config mới exit 0, word_count=1/max_attempts=1, request D100 unchanged; không có response/end code thật. Code/tests/runtime không đổi, không regression rerun, không stage/commit. Cần bổ sung B/D/E, cập nhật config và preview lại trước bước thực thi riêng; không cần xin lại approval cùng phạm vi.

## 2026-10-10 — SW-MC-LIVE-01 Prepare first read (OFFLINE PREVIEW PASS; LIVE PENDING)

- HEAD `44f9e9dd6f6ee9c7f264a3bbd2ed44151fe4db8e`, ban đầu CLEAN. Trước chưa có config local; nay tạo `.runtime/mc_read_approved.json` ignored cho candidate D100/uint16/1 word, `192.168.0.10:5040`, timeout 3s, expected_raw=20 theo ảnh cũ. Identity 1/0/raw_word không phải engineering scaling; D100 semantic UNKNOWN.
- Bốn evidence/approval fields để rỗng đúng sự thật. Dataclass chấp nhận offline, live gate đòi đủ evidence riêng. UDP/Binary/3E/0401-0000 cố định; không có JSON transport/count hoặc CLI device/IP arguments.
- CLI offline preview đã chạy exit 0, OFFLINE_PREVIEW, word_count=1/max_attempts=1, request `50 00 00 ff ff 03 00 0c 00 10 00 01 04 00 00 64 00 00 a8 01 00`. Không chạy --live, không tạo socket/truy cập PLC, không có end code thật.
- A approval/B active parameter/C PC network/D fresh GX reference/E safe condition đều PENDING; F config schema/preview PASS, live readiness PENDING. Operator cần xác nhận các điều kiện và cung cấp evidence/approval thật trước một read; không coi ảnh cũ là fresh hoặc tên file là approval.
- Không source/test/Gateway/database/frontend change, không regression rerun, không commit. Chỉ config local và hai tài liệu handoff đổi; bước tiếp theo là bổ sung verified preconditions và explicit operator approval, chưa thực thi live.

## 2026-10-10 — SW-MC-01 UDP MC read-only probe (OFFLINE COMPLETE; live chưa được duyệt)

- Baseline `2c8144ad2527719cffe52c849b9e6a6db864c368`, working tree CLEAN; source xác nhận SIMULATION mặc định và REAL fail-fast. Git xác nhận WebSocket đã commit, sửa nhãn handoff cũ.
- Trước chưa có UDP probe; nay thêm `scripts/mc_udp_probe.py` và `tests/test_mc_udp_probe.py`: stdlib-only, độc lập runtime, mặc định offline preview. Live cần đầy đủ evidence/approval, duy nhất một read `0401/0000`, 1/2 D words, timeout hữu hạn, không retry/poll hoặc API command/write.
- Validate toàn frame/sender/end code/size; raw hex + signed/unsigned integer + scaling có evidence + GX expected match/mismatch. Frame valid/match không tự chứng minh hardware PASS. Unsupported datatype phải review riêng.
- Đối chiếu official Mitsubishi SH-080811ENG-Y §5.1 và SH-080008-AB §5/Appendix 7; CPU bỏ qua monitoring timer nên dùng Python socket timeout. Không cài TCP-only library.
- Ghi cấu hình ảnh do người dùng bàn giao vào device map: CPU `192.168.0.10:5040` DEC, Connection 2 UDP/MC/Binary, Start XY 0000H/0040H/0080H. Không nâng thành active/commissioned; D100 còn unverified, không có approved device.
- Focused 21/21 PASS; full Python 201/201 PASS; AST 81 files PASS; CLI help/diff check PASS. Lần đầu 4 CLI tests lỗi Temp permission; thay filesystem temp bằng JSON mock, chạy lại toàn bộ PASS. Không hardware/DB/network thật trong tests; không chạy service/generator/migration. JS không required.
- Live access NO, PLC writes NO, end code thật N/A; Gateway/PLCInterface/factory/settings/frontend/WebSocket/database/dependencies không đổi.
- Final verify sau user review: source/tests giữ nguyên; tái sử dụng 21/201/81 PASS theo yêu cầu, chỉ chốt tài liệu. Phạm vi commit đúng 6 tệp SW-MC-01, message `feat: add read-only udp mc protocol probe` (tra hash trong Git log); không tag/push. Rà source xác nhận chỉ 0401/0000, offline mặc định, live cần operator approval/evidence, 1 request hữu hạn và đầy đủ sender/frame validation; không có hidden network khi import/tests.
- Còn thiếu: current Ladder/HMI readback mapping và datatype/words/sign/order/scale/unit; GX Device Monitor value/timestamp; active MC setting và PC network evidence. Bước tiếp theo: review, bổ sung bằng chứng, trình cấu hình cụ thể và chờ approval riêng trước một bounded live read. Hướng dẫn/bằng chứng/giới hạn: `Documentation/MC_UDP_PROBE.md`.

## 2026-10-09 — SW-REALTIME-01 Authenticated WebSocket Snapshot (đã commit `2c8144a`; lifecycle/freshness fix)

- HEAD `b95140a`; phase ban đầu từ clean, lượt sửa giữ nguyên 7 file chưa commit, không reset/discard. Endpoint `/ws/snapshot` reuse `database.service.snapshot()` và cookie/session, exact Host/Origin, hai role đọc, recheck 5 giây, reject client command; không thay security/REST/domain contracts.
- Kết quả 11 realtime/172 Python/58 JS PASS trước final review chưa bao phủ lifecycle/freshness blockers. Red regression bổ sung bắt được 2 reader khi disconnect/reconnect giữa read bị chặn, nhiều reader khi churn; app chưa sở hữu hub/shutdown; hai JS test hiển thị FRESH thay vì STALE. Các test này được chạy FAIL trên implementation cũ trước khi sửa.
- Sửa hub từ global/lazy-cancel sang `app.state` do FastAPI lifespan start/stop. Chỉ một publisher ổn định, idle khi hết client, không cancel synchronous read khi unsubscribe. New subscriber dùng publisher cũ; tests blocked read + 20 reconnect cycles xác nhận peak reader = 1, không tăng publisher tasks. Startup không phụ thuộc PostgreSQL.
- Shutdown ngừng subscribe/read mới, publish shutdown signal và release subscription, handler đóng socket 1001, join task con; send/close timeout 2 giây. Reader đang chạy được giữ/chờ hoàn tất, không bị bỏ lại. Sau grace 5 giây ghi warning rồi tiếp tục chờ; cancellation shutdown cũng chờ drain trước khi propagate. Không tuyên bố tổng shutdown bounded: Python không kill được thread và timeout kết nối 3 giây/statement 5 giây không phải deadline toàn snapshot. Test finite blocked-reader xác minh đóng socket trước khi read xong, không schedule read tiếp, cleanup xong sau release; cả cancellation path được kiểm tra.
- Giữ cap 32 và queue replace-latest maxsize 1. Hai client chia sẻ một read; slow socket timeout giải phóng subscription. Lỗi read phát signal đóng transport, không gửi raw DB diagnostic. Không Redis/executor riêng hoặc infrastructure mới.
- Frontend bắt monotonic receipt/wall time ngay khi message đến, queue giữ cả payload và receipt; không lấy T2 sau REST chờ làm timestamp mới. Cộng phần độ cũ `as_of` lúc nhận; base/scoped REST dùng mốc bảo thủ tương tự. Giữ source/null/status, ordering, bounded reconnect và fallback; queued/old/silent snapshot không bị làm mới giả. Phần age trước receipt phụ thuộc đồng bộ clock client/server; sau receipt dùng monotonic clock. Chưa thêm heartbeat watchdog cho socket OPEN nhưng im lặng.
- Kiểm chứng sau sửa: focused realtime **19/19 PASS**; full Python **180/180 PASS**; full JS **61/61 PASS**; AST **79 files PASS**; JS syntax/diff check PASS. DB/network/service/hardware dùng doubles hoặc không gọi; không schema/migration, PLC/Vision runtime, machine commands hoặc dependency changes.
- Publisher per app/worker, launcher một worker; multi-worker có một publisher mỗi worker. Local ws/HTTPS wss selection giữ nguyên. Cloudflare live WebSocket smoke **NOT TESTED**; không start tunnel. Chưa commit, dừng review.

## 2026-10-05 — SW-HW-SYNC-01 Reconcile Hardware Checkpoint HW-R02 (đã commit `b95140a`)

- Bắt đầu từ HEAD sạch `b90d9c4`; chỉ audit source và đồng bộ tài liệu, không sửa Python/JavaScript/SQL, không database migration/write và không access hardware.
- Current rack authority: Q33B; Q61P → Q04UDEHCPU → QY42P → QX42 → QD75MH4. QD75MH4 final cho HW-R02; QD77MS4 bị quarantine là **LEGACY / SUPERSEDED / DO NOT USE FOR CURRENT COMMISSIONING**.
- Current motion assignment: X=HF-KP23, Y=HG-KRO53B, Z=HG-KR13B, conveyor=HG-KR13; amplifiers MR-J4W3-444B và MR-J4-10B. Không chuẩn hóa lại model string `HG-KRO53B` khi chưa có evidence mới.
- Device map giữ toàn bộ physical address/IP/datatype/unit/scaling ở TBD/UNVERIFIED. Đã thêm semantic groups cho per-axis motion, vacuum, Vision và safety/auxiliary nhưng không gán X/Y/M/D address, không thêm write allowlist hoặc machine command.
- Vacuum concept được ghi QY42P → relay K1 → 4V210-08 → vacuum generator → suction cup; software semantics `VACUUM_CMD`, `VACUUM_OK`, future `BLOW_OFF_CMD`.
- `MISALIGNED` trong checkpoint HW-R02 được ghi là **STALE CROSS-TEAM SEMANTIC / REQUIRES HARDWARE CHECKPOINT CORRECTION**. Software giữ OK/MISSING/BROKEN/WRONG_MODEL và routing PASS_THROUGH/BIN_1/BIN_2/BIN_3/UNRESOLVED.
- Audit xác nhận software foundation hiện có nhưng normalized runtime models chưa có per-axis state, vacuum, safety, Vision handshake, defect location, real encoder, Cycle/Trigger correlation hoặc real sort acknowledgement. Các gap chỉ được ghi nhận, không implement.

## 2026-09-29 — SW-SIM-MVP Simulation Tracking MVP & Software Freeze (đã commit `b90d9c4`)

- HEAD đầu lượt `0337b02`, working tree clean. Audit xác nhận chưa có routing intent runtime; `sorted_to` là synthetic acknowledgement nên không được overload.
- Thêm `routing_intent` riêng trong runtime-only `ProductTracking`: OK→PASS_THROUGH; MISSING→BIN_1; BROKEN→BIN_2; WRONG_MODEL→BIN_3; ERROR/TIMEOUT→UNRESOLVED. State vẫn là NO_ACTION_REQUIRED/ACTION_PENDING/EXCEPTION và defect vẫn thuộc Inspection.
- Gateway resolve routing sau process-state completion bằng raw `sorted_to=UNKNOWN`, trước `simulate_sorting()`. Cache retry giữ cùng Product ID/state/route/ack, reject cross-product entry, không gọi lại Vision và xóa sau persistence success.
- Automated E2E dùng FakePLC, Gateway, repository memory-double, SimulatedVision, routing, synthetic acknowledgement và persistence cho 6 product liên tiếp. Kết quả giữ ID/defect/state/route độc lập; không phải PostgreSQL, hardware hoặc encoder-based simultaneous tracking evidence.
- Focused 74/74 PASS; full Python 161/161 PASS; AST PASS — 77 files. JS not required. Không migration/frontend/hardware/address/Cycle ID/encoder/scaling/pick/motion.
- SIMULATION TRACKING MVP complete. Software freeze áp dụng cho hardware-independent tracking; chỉ tiếp tục bug fix hoặc REAL integration sau khi thông số/phần cứng được xác minh.

## 2026-09-28 — SW-P1C Tracking State Simulation Pipeline Integration (đã commit `0337b02`)

- HEAD đầu lượt `351a1f0`, working tree clean. Audit xác nhận flow cũ là durable trigger → Vision → `simulate_sorting()` → persistence, chưa gọi P1B state contract; schema không có process-state field riêng.
- Gateway nay khởi tạo `CREATED`, chuyển `INSPECTION_PENDING`, gọi Vision bằng exact Product ID, apply raw Inspection có `sorted_to=UNKNOWN`, sau đó mới gọi synthetic `simulate_sorting()` và persist theo behavior simulation cũ.
- OK → NO_ACTION_REQUIRED; ba defect NG → ACTION_PENDING; ERROR/TIMEOUT → EXCEPTION. State không mang target/bin, không xác nhận exit/reject vật lý và không phụ thuộc synthetic acknowledgement.
- Cache retry theo frame giữ cặp final tracking + acknowledged Inspection; DB retry không gọi lại Vision/transition. Cache xóa sau success, không global registry và không durable qua restart. Không migration, frontend, hardware, encoder/scaling, Cycle ID, routing/bin hoặc REAL acknowledgement.
- Focused product/tracking/regression/PLC/Vision 71/71 PASS; full Python 158/158 PASS; AST PASS — 77 files. JavaScript không required vì frontend unchanged.

## 2026-09-28 — SW-P1B Product Tracking State Machine (đã commit `351a1f0`)

- HEAD đầu lượt `8086c41`, working tree clean. Audit durable product event/Inspection/sorted_to/Gateway/history xác nhận chỉ có implicit pending/completed lifecycle; không có process-state model sẵn để mở rộng.
- Thêm pure-domain `ProductTracking` với top-level frozen: CREATED → INSPECTION_PENDING → NO_ACTION_REQUIRED (OK), ACTION_PENDING (NG), EXCEPTION (ERROR/TIMEOUT). Result/defect không bị copy thành state; NO_ACTION_REQUIRED không phải xác nhận product đã rời conveyor.
- Product ID phải giữ nguyên. Raw Inspection phải còn `sorted_to=UNKNOWN`; ACTION_PENDING không mang target bin và không phải physical completion. Same transition/result là no-op; mismatch/conflict/skip/backward/acknowledged input bị reject.
- `simulate_sorting()` giữ nguyên là synthetic SIMULATION acknowledgement, nằm ngoài state-machine contract. Không runtime/database/frontend integration, migration, Cycle ID, encoder/scaling, pick window, PLC/Vision handshake hoặc motion.
- Focused tracking/product/regression/PLC/Vision 70/70 PASS; full Python 157/157 PASS; AST PASS — 77 files và `git diff --check` PASS. JS not required.

## 2026-09-28 — SW-P1A Product / Cycle Identity Contract (đã commit `8086c41`)

- HEAD đầu lượt `6a0b2dd`, working tree clean. Audit ProductManager/ProductEvent/Gateway/product persistence/Vision/sorting/API consumers; không gọi database/network/hardware.
- Giữ Product ID hiện tại (`BL` + UUID): tạo một lần trong durable trigger row, giữ nguyên qua Vision/Inspection/persistence và làm idempotency key. Primary/unique constraints và retry checks hiện tại đã đủ cho lifecycle mô phỏng, không migration.
- Trigger/Cycle ID được định nghĩa là machine-side correlation identity riêng, không đồng nhất với Product ID. Chưa có verified PLC representation nên không thêm field/register/synthetic cycle ID; ProductEvent runtime không đổi. Legacy Vision generator nay cũng bắt buộc nhận Product ID từ caller và không tự gọi ProductManager.
- Không phát hiện ghép Vision/sort bằng latest product. Flow dùng originating sample và exact Product ID; classification vẫn tách khỏi routing intent/physical sort acknowledgement.
- Thêm một focused lifecycle regression bao phủ năm trigger khác nhau, ID ổn định qua ERROR/TIMEOUT và MISSING/BROKEN/WRONG_MODEL. Focused product/regression/PLC/Vision 62/62 PASS; full Python 149/149 PASS; AST và `git diff --check` PASS. JS not required.

## 2026-09-28 — SW-V1C Real Vision Result & Failure Semantics (đã commit `6a0b2dd`)

- HEAD đầu lượt `986b807`, working tree clean. Audit interface → simulator/Gateway → Inspection → JSONB → API/SCADA/export; không gọi database/network/hardware.
- Giữ bốn kết quả terminal tách biệt: OK không defect; NG bắt buộc MISSING/BROKEN/WRONG_MODEL; ERROR/TIMEOUT không defect, không NG và không xác nhận sort. Không phát hiện nhánh production ép non-OK thành NG.
- `inspection_time` nay optional nonnegative. Unknown time/confidence/camera/model/image dùng null; measured zero vẫn hợp lệ. Metadata text rỗng/whitespace bị reject.
- Simulator và Gateway exception fallback bỏ thời gian giả 0; inspection ban đầu vẫn `sorted_to=UNKNOWN`, còn `simulate_sorting()` chỉ là acknowledgement mô phỏng riêng.
- JSONB/API/frontend/export hiện hành hỗ trợ null và phân biệt bốn result nên không migration/frontend change. Structured error code/detail vẫn là future REAL-adapter gap, không dùng `defect_type` thay thế.
- Focused Vision/product 28/28 PASS; full Python 148/148 PASS; AST và `git diff --check` PASS. JS not required vì frontend unchanged.

## 2026-09-28 — SW-V1B Vision Runtime Source Selection & REAL-Mode Guard (đã commit `986b807`)

- HEAD đầu lượt `6ac8f07`, working tree clean. Reuse exact PLC factory/config style nhưng giữ `VisionSource` độc lập; không tạo global machine mode hoặc sửa PLC behavior.
- Thêm `BLISTER_VISION_SOURCE=SIMULATION|REAL`: absent mặc định SIMULATION; invalid/rỗng/case sai là lỗi, không fallback. SIMULATION tạo normalized SimulatedVision; REAL fail fast rõ ràng và không trả simulator.
- Gateway startup: resolve PLC/Vision source → create PLC/Vision adapter → create run → collection. Vision REAL/invalid dừng trước run/frame/inspection/persistence; Gateway không construct SimulatedVision trực tiếp.
- PLC/Vision config có thể chọn độc lập. Contract V1A/source SIMULATION/taxonomy/metadata null/initial sorted UNKNOWN giữ nguyên. Không REAL adapter/acquisition, handshake, Cycle ID, encoder, sorting thật, DB/frontend/hardware change.
- Focused Vision/config + V1A + PLC runtime + product lifecycle: 33/33 PASS; full Python 146/146 PASS; AST PASS. Frontend unchanged nên JS not required/not run.

## 2026-09-28 — SW-V1A Vision Contract Audit & Defect Semantic Normalization (đã commit `6ac8f07`)

- HEAD đầu lượt `f291265`, working tree clean. Audit path VisionInterface → SimulatedVision/Gateway → Inspection → JSONB persistence → API/SCADA/export/AI; không gọi database/network/hardware.
- Chuẩn hóa class mới thành OK/MISSING/BROKEN/WRONG_MODEL. WRONG_MODEL là model vỉ/sản phẩm khác bị lẫn vào line một model; nhãn cũ MISALIGNED bị supersede, không dùng cho pose/alignment/rotation/tracking.
- `Inspection` chỉ nhận ba defect code cho NG; NG thiếu defect và non-NG có defect bị reject. camera_id/model_version mặc định null, tránh REAL adapter kế thừa metadata mô phỏng. Không cần DB migration vì defect_type nằm trong JSONB free text; historical legacy values không bị rewrite.
- SimulatedVision giữ Product ID/source SIMULATION/OK-NG-ERROR-TIMEOUT, phát canonical NG codes và metadata mô phỏng explicit. Raw inspection chưa xác nhận sort; `simulate_sorting()` là acknowledgement simulation-only riêng.
- Routing concept: MISSING→BIN 1, BROKEN→BIN 2, WRONG_MODEL→BIN 3, OK tiếp tục conveyor. Không triển khai real sorting, Vision selector/guard, VisionPro/Basler, handshake, Cycle ID hoặc encoder correlation.
- Focused Vision/product/regression 35/35 PASS; full Python 139/139 PASS; AST PASS. Frontend source/test unchanged nên JS not required/not run.

## 2026-09-28 — SW-H1C PLC Runtime Source Selection & REAL-Mode Guard (đã commit `f291265`)

- HEAD đầu lượt `7856710`, working tree clean. Reuse config pattern `.env` + environment precedence + `BLISTER_` prefix; thêm duy nhất `BLISTER_PLC_SOURCE=SIMULATION|REAL` vào `.env.example`.
- Missing key mặc định SIMULATION để giữ startup cũ. Giá trị present nhưng rỗng/sai không được normalize/fallback; trả lỗi chỉ rõ hai giá trị hợp lệ. SIMULATION tạo FakePLC qua factory tập trung.
- REAL trả `PLCConfigurationError` trước `create_run`/frame/persistence, không khởi tạo FakePLC, không fake REAL data. Không tạo Mitsubishi placeholder, IP/address/protocol/library hoặc Device Map.
- Gateway không còn construct FakePLC trực tiếp; run source lấy từ `PLCSource.value`. Vision vẫn `SimulatedVision()` riêng, không chia sẻ source flag với PLC.
- Hybrid future REAL-PLC + SIM-Vision không bị design source flag mới cản. Runtime hiện vẫn simulation-only ở `process_frame()` và từ chối REAL trigger; orchestration REAL/hybrid phải được triển khai/review ở phase sau.
- Focused 40/40 PASS; full Python 131/131 PASS. Frontend unchanged nên JS not required/not run. Không DB/network/hardware access; AST và diff check thực hiện cuối phase.
- Chưa làm: MitsubishiPLC/REAL communication, reconnect, ladder heartbeat, Device Map, independent Vision selection, VisionPro, Product/Cycle ID, encoder correlation hoặc PLC write path.

## 2026-09-28 — SW-H1B Unavailable State & Adapter Health Contract (đã commit `7856710`)

- HEAD đầu lượt `38a43d8`, working tree clean. Không PLC/hardware/database/network access; không Mitsubishi protocol/library, REAL runner, Device Map, frontend, migration hoặc command/control.
- Trước: numeric telemetry bắt buộc nên adapter mất/thiếu data không thể đi qua domain mà không bịa số; PLC interface không có transport health. Sau: six live fields cho phép `None`, `connected` vẫn bool; domain cấm disconnected snapshot chứa giá trị live. `alarm` giữ 0/1/None để tương thích wire/SQL cũ.
- Thêm `AdapterHealth` CONNECTED/DISCONNECTED/ERROR với aware `last_success_at` và diagnostic tùy chọn. Gateway chỉ dùng `PLCInterface.get_health()`, kiểm tra health/snapshot nhất quán và không nhận product trigger lúc disconnected. Không thêm retry/reconnect hoặc heartbeat.
- FakePLC giữ lifecycle 24 tick và cadence product/counter. Tick connected giữ giá trị cũ; tick 18–19 disconnected trả live fields `None`, health giữ last success; không random failure.
- JSONB sample chứa `null` an toàn; `payload` object vẫn NOT NULL, không có telemetry column NOT NULL/default tạo số giả nên không migration. Persistence test xác nhận disconnect lưu null, machine run bị INTERRUPTED và connection event/alarm giữ semantics cũ.
- Alarm lifecycle chỉ clear từng condition khi input cần thiết known; thiếu RUN/speed/alarm giữ condition UNKNOWN. Snapshot vẫn FRESH về transport khi connected nhưng field thiếu được trả null và alarm assessment UNKNOWN. Dashboard sẵn có hiển thị null là `—/UNKNOWN`, không đổi frontend.
- Focused 61/61 PASS; full Python 124/124 PASS. Frontend unchanged nên JS not required/not run. MAIN database không đọc/ghi; AST và diff check thực hiện cuối phase.
- Chưa làm: REAL selector, MitsubishiPLC, reconnect policy, PLC ladder heartbeat, Device Map, Product/Cycle ID, encoder correlation hoặc PLC write path.

## 2026-09-28 — SW-H1A Normalize PLC Runtime Contract (đã commit `38a43d8`)

- HEAD đầu lượt `3add357`, working tree clean. Không PLC/hardware/database/network access; không Mitsubishi protocol/library, REAL mode, frontend, schema/migration hoặc command/control.
- Trước: `PLCInterface` chỉ có untyped `read_data`; FakePLC đặt public mutable `product_event`; Gateway đọc side channel trực tiếp. Sau: `MachineSnapshot` TypedDict + `ProductEvent` marker, interface có `read_data` và `read_product_event`; Gateway chỉ dùng interface.
- FakePLC giữ cùng 24-tick simulation, field/value, counter và trigger cadence; event pending là private và được consume một lần. Test lifecycle adapter được cập nhật, không đổi business lifecycle/database behavior.
- Thêm 5 focused contract tests; focused PLC contract + product lifecycle + machine run 28/28 PASS. Full Python 118/118 PASS. Frontend unchanged nên JS not required/not run; diff/syntax final check thực hiện cuối phase.
- Còn lại cho SW-H1B/H1C: REAL runner, MitsubishiPLC adapter, adapter health/heartbeat/reconnect, unavailable/UNKNOWN model, Device Map integration và hardware correlation fields. Không đánh dấu SW-H1 complete.

## 2026-09-28 — H0-HW Electrical & Wiring Design Freeze (đã commit `3add357`)

- HEAD đầu lượt `15aca4d`, working tree clean. Chỉ chuẩn bị tài liệu/pre-commissioning; không hardware access, wiring change, mains energization, PLC write/force, servo ON, motion, runtime, migration hoặc database access.
- Tạo `ELECTRICAL_ARCHITECTURE.md`: logical power tree 1 pha 220 VAC, PE/bonding, 24 V/5 V decision, motion SSCNET, Ethernet và cable-domain separation; không terminal/pin, protection rating hoặc conductor size tự đoán.
- Tạo `HARDWARE_BOM_STATUS.md`: recorded equipment, cable/connector/manual/physical/commissioning status. `AVAILABLE` không đồng nghĩa physical/compatible/safe; mọi gap giữ TBD/UNVERIFIED/NOT VERIFIED.
- Tạo `WIRING_CHECKLIST.md` và `COMMISSIONING_CHECKLIST.md`: physical checklist theo nhóm và stage C0–C15, tất cả ban đầu NOT VERIFIED/TBD; không full-speed authorization.
- Historical H0-HW review từng ghi QD77MS4 bốn trục SSCNET III/H; HW-R02 nay phân loại QD77MS4 là **LEGACY / SUPERSEDED / DO NOT USE FOR CURRENT COMMISSIONING**. Manual review vẫn ghi Q61P 100–240 VAC và rack 5 VDC; amplifier supply ranges; EKI-2728 12–48 VDC/no PoE. Không biến các facts thành final wiring design.
- Final fact reconciliation: Mitsubishi Transition Handbook xác nhận HF-KP23 + MR-J4W3-444B được hỗ trợ khi software amplifier D0 hoặc mới hơn; actual revision vẫn TBD/not verified. Y=HG-KR13 là historical H0-HW assignment, đã superseded bởi exact HW-R02 string Y=HG-KRO53B. Z=HG-KR13B và brake cable available; SSCNET cable available; exact part numbers/physical wiring chưa verified.
- Power update: 24 VDC PSU available/rated 5 A nhưng exact model và load adequacy TBD; 5 VDC PSU available nhưng final requirement TBD/possibly not required.
- Sensor update: OPTEX FA FASTUS Z3D-100N available/model confirmed, diffuse-reflective/NPN/10–30 VDC/≤500 µs, intended inspection trigger. Không gán QX address/terminal; cable type, QX42 common/polarity và wiring vẫn unverified.
- Motion concept user-confirmed: X song song conveyor, Y ngang conveyor tới bins, Z vertical vacuum; BIN1=MISSING, BIN2=BROKEN, BIN3=WRONG_MODEL, OK đi tiếp. H0-HW từng ghi MISALIGNED; SW-V1A supersede nhãn cũ. Ballscrew pitch/travel, pulley, gearbox/ratio, encoder scaling và servo parameters vẫn TBD.
- Safety blockers giữ nguyên: E-stop architecture, safety relay/controller, main contactor, STO wiring/components, main isolator và PE terminal arrangement TBD/not verified. H1 postponed tới C0–C4 evidence và authorization riêng.

## 2026-09-26 — H0-SW Hardware Contract & Device Map Sanitation (đã commit `15aca4d`)

- H0-SW đã commit 5 file tài liệu/context. Không PLC/camera connection, write/force/servo/motion, driver/library, runtime, migration hoặc database/hardware access.
- H0-SW hardware checkpoint ban đầu còn ghi Y TBD và HF-KP23/MR-J4W3 là compatibility question; historical H0-HW reconciliation từng ghi Y=HG-KR13, nay superseded bởi HW-R02 Y=HG-KRO53B và manual support có điều kiện D0-or-later. Chưa wired/commissioned, not safe to run.
- `PLC_DEVICE_MAP.md` là template commissioning, mọi device/type/scaling/read-write TBD, no write approved; legacy hardware/IP/mappings bị quarantine.
- `HARDWARE_INTEGRATION_HANDOFF.md` ghi runtime gaps; `VISION_HARDWARE_CONTRACT.md` ghi normalized classification/handshake/encoder tracking và roadmap H1–H12.

## 2026-09-23 — C3 Deferred / Optional (đã commit `da3d127`)

- User chưa có custom domain và hiện chưa muốn mua domain; C3 Named Tunnel/fixed hostname/Cloudflare Access được hoãn, không phải blocker. C2 Quick Tunnel đã PASS cho public HTTPS, development/demo và 4G/5G.
- Tạo `Documentation/CLOUDFLARE_C3_DEFERRED.md` với kiến trúc hiện tại/mục tiêu, prerequisites, Docker/credential policy, future acceptance tests và runbook daily startup/shutdown dùng đúng `-Mode Local`, `-Mode Tunnel -Origin` và Compose hiện tại.
- Không mua domain/tạo token/credential, không đổi Compose, không start tunnel, không sửa runtime/database hoặc triển khai C3. Quyết định được commit tại `da3d127`. Next primary phase: **PostgreSQL network hardening**; C3 không chặn phase này.

## 2026-09-23 — Phase C2.1 SCADA Identity Polish (đã commit `0f07195`)

- Thêm `dashboard/assets/favicon.svg` tối giản: nền xanh, chấm trắng và hình blister sáu viên; SVG tự co giãn, không dependency/build tool hoặc PNG fallback.
- `dashboard/index.html` dùng favicon bằng relative static path và title thống nhất `Blister SCADA`; giữ nguyên tên đầy đủ trong UI, không đổi layout/header runtime.
- Không sửa backend/database/Gateway/Auth/Cloudflare, không migration hoặc feature mới. SVG/HTML/browser PASS; JavaScript 53/53, syntax/diff PASS; commit `0f07195`.

## 2026-09-23 — Phase C2 Real Quick Tunnel Verification (đã commit `8007f9b`)

- C1 commit `058e9985fc287dd4acb7bf1e385f0fd71c4e6cab`. Quick Tunnel thật khởi động bằng Compose C1, tạo hostname `*.trycloudflare.com` tạm thời và chỉ forward `host.docker.internal:8000`; FastAPI giữ `127.0.0.1:8000`. Public HTTPS dashboard/static/protected API **PASS**, không Invalid Host/502/mixed-content/console error nghiêm trọng.
- Observer thật: login, `/auth/me=OBSERVER`, session qua navigation và refresh **PASS**; bảy trang HOME/OVERVIEW/PRODUCTION/VISION/EVENTS/ALARMS/HISTORY đều tải protected API và render SIMULATION. Observer read-only, không có ACK action. Manager thật: login, `/auth/me=MANAGER`, UI role và refresh session **PASS**.
- TrustedHost public hostname, exact HTTPS Origin/CSRF login và cookie `__Host-scada_session` với Secure/HttpOnly/SameSite=Strict/Path=/ **PASS** theo actual session + server branch; không wildcard/bypass. Có một lần cloudflared QUIC reconnect làm login UI nhận HTML thay JSON; refresh khôi phục nguyên session. Ghi **KNOWN LIMITATION** về độ bền thông báo lỗi khi Quick Tunnel chập chờn, không sửa source C2.
- Remote điện thoại Wi-Fi OFF, 4G/5G ON mở đầy đủ `/dashboard/`: **DIFFERENT-NETWORK PASS**; backend log có request từ client IPv6 ngoài mạng trả 200.
- AI qua public HTTPS **PASS transport**: response đơn, dùng context, không machine command. Nội dung suy diễn một số số liệu chưa đúng là known AI quality limitation, không sửa. Authenticated History/Events export qua public session HTTP 200, UI báo tải và filename hợp lệ: **EXCEL TRANSPORT PASS**. In-app Browser không đưa blob ra filesystem để openpyxl mở lại chính artifact C2; Phase 5 đã xác nhận generator/bytes/workbook hợp lệ.
- PostgreSQL binding `0.0.0.0:5432` và `[::]:5432`: **SECURITY FOLLOW-UP** riêng; tunnel không forward 5432 và C2 không sửa container. MAIN không migration/reset/manual SQL data; Gateway/auth/audit/report có ghi runtime dự kiến.
- Clean shutdown: logout, Gateway/backend Tunnel dừng, Compose down xóa `blister-cloudflared`; Local launcher HTTP 200 rồi dừng. Runtime Python/JS/SQL unchanged; không chạy lại regression, không commit/tag/push, không C3.

## 2026-09-22 — Phase C1 Cloudflare Tunnel Preparation (đã commit `058e998`)

- Giữ frozen baseline `08f9382` / tag `simulation-baseline-v1`; Git sạch trước khi bắt đầu. C1 chỉ thêm cấu hình deployment, launcher và tài liệu, không sửa Auth/frontend/backend runtime, SQL, .env, database hay PLC/Vision.
- `deploy/cloudflare/compose.quick-tunnel.yml`: image chính thức cloudflare/cloudflared, origin `host.docker.internal:8000`, không port/token/socket, `restart: "no"`. `scripts/start_scada_backend.ps1`: Local/Tunnel origin hợp lệ, backend Windows 127.0.0.1:8000, chỉ trust forwarded peer loopback, foreground, không auto-start dịch vụ khác. `Documentation/CLOUDFLARE_TUNNEL.md` mô tả kiến trúc, lệnh tương lai C2 và troubleshooting.
- Docker → FastAPI loopback **PASS** qua container cô lập (`GET /` 307, Host sai 400, forwarded HTTPS redirect nội bộ); không cần đổi 0.0.0.0/firewall. Compose config **PASS**; PowerShell parser **PASS**; origin validation **15/15 PASS**, validation-only không đổi environment/CWD. `git diff --check` ghi ở final C1 review.
- `BLISTER_WEB_ORIGIN` xác định TrustedHost một hostname, Origin/CSRF và Secure cookie; runtime hiện hành không cần sửa. `/ai-chat` dùng HTTP JSON, **NO QUICK-TUNNEL SSE BLOCKER DETECTED**. MAIN `blister_ai` không migration/ghi dữ liệu; probe không gọi endpoint DB, backend tạm dừng sạch.
- PUBLIC QUICK TUNNEL, remote HTTPS, remote login/cookie thật **NOT TESTED — C2**. Regression lịch sử không chạy lại do runtime source không đổi. Next: **C2 — REAL QUICK TUNNEL VERIFICATION** sau review; Mitsubishi PLC/VisionPro thật **NOT INTEGRATED**.

## 2026-09-13 — SIMULATION SOFTWARE BASELINE FROZEN

- Đóng gói baseline từ source clean `1db8a6c` theo yêu cầu documentation/commit only. Tạo `FINAL_SOFTWARE_E2E.md`, `HARDWARE_INTEGRATION_HANDOFF.md`; cập nhật PROJECT_CONTEXT. Không sửa source, migration, dependency, .env; không E2E/browser/regression mới hoặc database write ở lượt freeze.
- Giữ evidence: MAIN blister_ai, simulation pipeline và SCADA/Auth/Events/Alarms/History PASS. Manager ACK đúng principal hieukay, ACK không CLEAR; simulator tự clear. Stop sạch → UNKNOWN/speed ẩn/production historical; restart → collection mới/FRESH/RUN và readback không duplicate bất thường.
- Regression gần nhất ở E2E 13/9: 113 Python PASS, 53 JS PASS, syntax/pip/diff PASS. Kiểm tra lại riêng Git/documentation diff trước commit; không đổi kết quả cũ thành lần test mới.
- Excel feature Phase 5 PASS; file mới final checkpoint **NOT RE-VERIFIED**, không dùng workbook timestamp cũ thay bằng chứng. Email **DISABLED SAFE**, không SMTP thật. AI runtime path PASS nhưng nội dung mâu thuẫn/cắt câu là **KNOWN LIMITATION**, chưa sửa và không machine control.
- Hardware thật **NOT INTEGRATED**; hiện FakePLC/SimulatedVision source SIMULATION. Handoff nêu contract/runner gaps, unknown mapping TBD, các thông tin PLC/handshake/camera cần xác nhận. Không tạo address M/D/X/Y hoặc benchmark máy thật.
- Next: **REAL HARDWARE INTEGRATION** — Mitsubishi PLC → VisionPro/camera → final hardware E2E. Đây là bước sau, chưa triển khai trong checkpoint này. Commit/tag thực tế xem Git; các mục bên dưới giữ nguyên như lịch sử.

> Bổ sung ràng buộc simulation-first: đã cập nhật AGENTS.md, PROJECT_CONTEXT.md và mục 2.1–2.3 của SCADA_DASHBOARD_DESIGN.md về adapter/normalized contracts, độc lập PLC addresses, source/quality và supervisory control. Đã đối chiếu PLCInterface, VisionInterface, Machine/Inspection: PLC return type và quality model còn cần hoàn thiện. Chỉ cập nhật tài liệu, chưa sửa code hoặc kiểm thử thiết bị.

> Cập nhật sau refactor dở, 2026-09-07: kết quả test bên dưới là mốc lịch sử, không xác nhận phiên bản hiện tại. Backend/gateway đã chuyển một phần sang schema `blister`, nhưng dashboard/tests/migration runtime chưa đồng bộ. Xem phần trạng thái ưu tiên trong `PROJECT_CONTEXT.md`.
>
> Đã tạo `Documentation/SCADA_DASHBOARD_DESIGN.md` theo yêu cầu thiết kế Web SCADA: layout, nguồn dữ liệu/API, schema đề xuất, quyền, event/alarm/run lifecycle, Excel/email/AI và lộ trình kiểm chứng. Lần này chỉ cập nhật tài liệu; chưa triển khai các chức năng đề xuất, chưa chạy migration hoặc kiểm thử ứng dụng.

Mốc: 2026-09-07. Tham chiếu 14 nhóm R01–R14 trong PROJECT_REVIEW_2026-09-07.md.

Các mục đầu ghi kết quả đợt 1; cập nhật đợt 2 ở cuối tài liệu thay thế những nhận xét cũ về mẫu máy mới nhất.

## Hoàn thành trong code và kiểm thử cô lập

| Nhóm | Kết quả |
|---|---|
| R02 | CRITICAL không bị rule bỏ qua và không bị tô xanh; tương thích HIGH trong bản ghi cũ; mức lạ hiển thị chưa xác định |
| R05 | Simulator có ID, trigger giữ ID vỉ, logger kiểm tra dữ liệu trước mở connection; batch không còn thiếu product_id |
| R07 | HTTP timeout/status/JSON và cấu trúc dữ liệu được kiểm tra; offline là lỗi, không NO_ALARM; API AI trả mã lỗi có cấu trúc |
| R08 | Bỏ innerHTML cho dữ liệu/AI/câu hỏi; tạo DOM và textContent, giữ xuống dòng bằng CSS |

“Hoàn thành” ở đây là phạm vi code và kiểm thử cô lập, chưa phải nghiệm thu trên môi trường chạy đầy đủ.

## Sửa một phần
- R01: bỏ trạng thái máy ghi cố định, ghi rõ số liệu lịch sử, xóa số khi fetch lỗi. Chưa có endpoint trạng thái mới nhất/heartbeat/stale.
- R03: phân biệt chưa có bản ghi với lỗi đọc, đánh dấu bản ghi cuối là lịch sử. Chưa có active/cleared/chống lặp/điều kiện máy RUN.
- R04: ProductManager sinh BL + UUID thay bộ đếm làm ID, vẫn nằm trong VARCHAR(50). Chưa nối polling với sự kiện vỉ, chưa ghi sản lượng tự động hay chống ghi trùng khi retry.
- R09: bỏ chatbot trùng, thẻ div dư, selector lồng nhầm và các block chat CSS ghi đè. Chưa nghiệm thu layout ở kích thước màn hình/zoom thật; canvas vẫn có chiều cao cố định.
- R10: Chart không tải không làm dừng số liệu và chat. Chưa đóng gói Chart local, URL API vẫn localhost.
- R13: giới hạn câu hỏi, chặn gửi đồng thời trong UI, trạng thái đang phân tích, timeout Ollama, nêu phạm vi lịch sử trong prompt/rule. Chưa bỏ HTTP gọi về backend, chưa có lịch sử hội thoại/RAG, chưa validate mức độ do LLM viết ra. Không dùng kết luận LLM làm tín hiệu điều khiển.
- R06/R11/R12/R14 chưa triển khai sửa nền database/vận hành trong đợt này.

## Kiểm chứng
- 16 unittest Python trong `tests/test_regressions.py`: cú pháp; alarm CRITICAL/HIGH/mức lạ; lỗi/offline/timeout/JSON/schema; handler API; ID và batch Vision, validate trước kết nối.
- 5 test Node trong `tests/dashboard.test.cjs`: màu alarm, empty/offline, thiếu Chart, xóa số cũ, chat văn bản và khóa gửi đồng thời, HTML ID/div và selector CSS.
- Test Python mock `requests.request` và `psycopg2.connect` để chặn kết nối thật. Test Node dùng DOM/fetch giả; không phải browser thực.
- Không khởi động PLC, PostgreSQL, gateway hoặc generator thật; không ghi database. Chưa gọi model Ollama để thử câu trả lời.

Chạy từ `D:\Blister_AI_System` trong PowerShell:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/dashboard.test.cjs
node --check dashboard/dashboard.js
```

Chỉ discover trong `tests`: các file test cũ trong vision/ai_agent vẫn có tác dụng phụ khi import, cần xử lý ở R14.

## Thay đổi hành vi cần biết
- ID mô phỏng mới dạng BL + 32 ký tự UUID, không còn số thứ tự BL000001. ID đã có trong DB không bị sửa. Không suy ra sản lượng từ ID.
- `python -m vision.vision_simulator` chỉ in preview. Muốn ghi batch phải chạy rõ module batch generator (chưa chạy trong đợt sửa).
- Chat không thể lấy đủ dữ liệu sẽ trả lỗi cho người dùng thay vì gửi dữ liệu thiếu vào model.
- Dashboard vẫn hiển thị thống kê toàn lịch sử theo API cũ, đã đổi nhãn để tránh nhầm với trạng thái hiện tại.

## Bước kế tiếp
Đọc schema database đang dùng khi dịch vụ sẵn sàng, chuẩn bị migration bảo toàn dữ liệu và luồng trạng thái/alarms nhất quán. Các kiểm thử đợt 1 cần giữ lại để chống tái phát lỗi khi làm đợt 2.

## Đợt 2 — mẫu máy mới nhất và đánh giá cảnh báo theo mẫu

### Đã làm và thay đổi hành vi
1. Thêm GET `/machine-status` trong `backend/main.py`, service tại `backend/machine_status.py`. Đọc một mẫu mới nhất bằng SELECT cột rõ ràng, tách khỏi AVG lịch sử. Trả FRESH/STALE/NO_DATA/INVALID_TIMESTAMP/INVALID_DATA, timestamp, tuổi mẫu và ngưỡng 5 giây. Giữ mẫu cũ như bằng chứng nhưng không đánh giá alarm hiện tại từ mẫu đó.
2. Dashboard thêm tốc độ mẫu mới nhất, thời gian/tuổi mẫu, luật cảnh báo trên mẫu. AVG lịch sử vẫn được ghi riêng. Poll mẫu mỗi 2 giây, tự kiểm tra tuổi mỗi 0,5 giây bằng đồng hồ monotonic của trình duyệt; tính thêm thời gian request một cách bảo thủ. Quá hạn hoặc lỗi thì xóa số tốc độ hiện tại. Đồ thị tốc độ lấy timestamp/giá trị mẫu, không vẽ lại cùng ID/timestamp mỗi lần polling.
3. Chuyển `check_alarm` sang `core/alarms.py` để gateway và backend dùng chung luật. LOW_SPEED chỉ khi `running is True`; máy dừng hoặc thiếu RUN không bị coi là thấp tốc. HIGH_SPEED/PLC_ALARM vẫn đánh giá từ mẫu mới nhất. Ngưỡng tốc độ là ngưỡng mô phỏng, chưa nghiệm thu với máy thật.
4. AI context thêm current_machine từ endpoint mới, phân biệt với machine_status/vision_status thống kê và latest_alarm lịch sử. Rule đánh dấu mẫu cũ/không hợp lệ và nhận diện alarm của mẫu mới. Không suy diễn FRESH thành PLC kết nối hay máy an toàn; chưa có kiểm tra độ mới lần nữa sau khi LLM trả lời lâu.
5. Backend DB đặt connect timeout 3 giây, statement timeout 5 giây. Service mới luôn đóng cursor/connection cả khi query lỗi; endpoint trả 503 có mã lỗi khi PostgreSQL báo lỗi. Chưa refactor toàn bộ logger/endpoint cũ.
6. Ghi yêu cầu người dùng về giải thích từng đợt sửa vào AGENTS.md.

### Kiểm chứng
- Đọc schema sống bằng transaction read-only, connect/statement timeout 3 giây: chưa kết nối được (`OperationalError`). Không khởi động hoặc phục hồi DB, không chạy migration, không ghi dữ liệu.
- **27 test Python + 8 test JavaScript đạt**, gồm 21 test cũ và 14 test mới. Kiểm tra cú pháp Python/JS đạt.
- Test mới: mẫu rỗng/cũ/mốc 5 giây/thời gian âm, số liệu sai, LOW_SPEED có RUN, trả 503 và đóng kết nối, AI phân biệt hiện tại/lịch sử, UI hết hạn khi chưa có request mới và phục hồi sau lỗi.
- SQL mới được kiểm tra bằng mock về query/tham số/kết quả/cleanup. Chưa thực thi SQL trên PostgreSQL thật; chưa thử UI trong browser thực hoặc sinh câu trả lời bằng Ollama.

### Giới hạn và phần tiếp theo
- Chưa hoàn tất toàn bộ R01/R03: đây là độ mới của mẫu DB và cảnh báo suy ra từ mẫu, không phải heartbeat/kết nối PLC hoặc vòng đời alarm persisted.
- Bảng legacy theo backup dùng timestamp không có timezone; SQL diễn giải theo TimeZone của session PostgreSQL. Cần xác minh timezone/schema sống trước khi chạy thực tế; bản ghi từng tạo ở timezone khác có thể bị hiểu sai. Timestamp tương lai bị trả INVALID_TIMESTAMP.
- Bảng chưa lưu source/RUN/servo; API trả UNKNOWN/null. Không gắn nhãn SIMULATION cho dữ liệu lịch sử chưa có chứng cứ nguồn. Đây là trường cần bổ sung qua migration ở bước sau.
- Chưa sửa việc gateway ghi alarm lặp, chưa lưu raised/cleared, chưa nối telemetry → sự kiện vỉ → Vision → sản lượng.
- AI hiện gọi thêm `/machine-status`; backend và AI cần được cập nhật cùng phiên bản. Các API cũ được giữ nguyên. Không tự đổi schema để ép code chạy khi chưa đọc được DB.
- Bước sau: khôi phục khả năng truy cập môi trường PostgreSQL, đối chiếu schema/timezone/backup bằng thao tác đọc; sau đó thiết kế và kiểm thử migration cùng vòng đời alarm. Có thể tiếp tục xử lý cấu hình/entrypoint/test độc lập trong lúc DB chưa sẵn sàng.


## Thiết lập Git baseline trước SCADA
- Khởi tạo Git và bổ sung ignore cho môi trường, secret, cache, runtime, backup dữ liệu; source, Documentation, migrations và tests vẫn được theo dõi khi stage.
- Người dùng cho phép baseline sau rà staged; giữ .env local ngoài Git. Không sửa source/dependency hoặc chạy migration/ghi database. Git log là căn cứ xác nhận commit đã hoàn tất; baseline không đồng nghĩa các lỗi refactor đã được sửa.


## 2026-09-08 — Run Session foundation, chưa commit

### Baseline đã chốt
- Commit `d2a2b09`: `test: align regression tests with snapshot architecture`, chỉ hai test baseline, working tree clean trước phase này.

### Thay đổi nghiệp vụ
- Giữ `runs`/`run_id` trong API cũ là collection session; thêm `machine_runs` riêng, liên kết về `collection_run_id`. Mỗi sample trong khoảng RUN có `machine_run_id`; products đã có sample_id nên truy vết/thống kê bằng join, không đổi nghĩa products.run_id.
- Transition trong `database/machine_runs.py`, gọi từ record_frame trong cùng transaction với sample/product/alarm hiện có. STOP→RUN tạo một phiên; RUN→RUN cập nhật last_seen; RUN→STOP đóng; STOP→STOP không tạo. Mẫu đầu RUN, unknown, disconnected, stale hoặc khoảng quan sát gián đoạn không được suy thành một cạnh khởi động.
- Flow có source và ID logic, không chứa PLC address. Nguồn FakePLC ghi rõ SIMULATION; simulator hiện đã deterministic nên không thay đổi nó/interface/model.
- Startup mới cùng flow interrupt phiên cũ tại last_seen_at với reason RESTART, kết thúc collection cũ và tạo collection mới. Khóa advisory transaction dùng chung thứ tự trước row lock; unique partial indexes chống hai ACTIVE. Writer cũ bị từ chối; finally của process cũ không đóng nhầm phiên mới. Retry create cùng ID active trả ID cũ; ID đã ended không được tái sử dụng.
- DATA_GAP/COLLECTION_ENDED/RESTART là INTERRUPTED; ended_at biểu thị lần RUN được xác nhận cuối, không giả định máy STOP. Không có watchdog nền; bản ghi ACTIVE còn tồn tại lúc gateway chết im cho tới startup/ingestion tiếp theo. Người đọc không coi ACTIVE là trạng thái live.

### Schema và API
- Tạo `002_machine_runs.sql`: runs.flow_id nullable (không đoán flow cho lịch sử), bảng machine_runs, samples.machine_run_id, FK cùng collection và unique ACTIVE theo source/flow. Dữ liệu cũ giữ nguyên; tạo collection mới khi chuyển code. SQL 001 không thay đổi, không migration/ghi DB trong phase.
- GET `/runs` giữ shape id/name/source/started_at/ended_at, tối đa 100 collection.
- GET `/machine-runs?collection_run_id=<UUID>` mới: id/collection_run_id/source/flow_id/started_at/ended_at/status/end_reason/last_seen_at/duration_seconds, tối đa 100, sort thời gian rồi ID. duration_seconds chỉ có khi ENDED/STOP, ACTIVE/INTERRUPTED trả null. Không thêm history UI hoặc tổng sản lượng trùng.

### Kiểm chứng và giới hạn
- 36 Python PASS (27 baseline + 9 mới), 0 FAIL/ERROR; 8 JavaScript PASS; dashboard JS syntax PASS. DB/HTTP đều giả; không gọi dịch vụ thực, migration hoặc thiết bị.
- Tests kiểm tra logic repository và thứ tự khóa bằng cursor trong bộ nhớ, không chứng minh DDL/transaction concurrency trên PostgreSQL. Các FK/partial unique cần nghiệm thu integration trên DB cô lập sau khi người dùng review; chưa tuyên bố runtime đang hoạt động.
- FakePLC có chuỗi STOP, STOP, RUN, RUN và giai đoạn disconnected/STOP xác định. Không bổ sung scenario ngẫu nhiên hoặc mapping phần cứng.
- Không commit phần Run Session; bước tiếp theo là review phase, sau đó thống nhất kiểm thử migration/runtime cô lập. Không tự chuyển sang feature SCADA khác.


## 2026-09-08 — Product / Vision lifecycle, chưa commit

### Trước và sau
- Trước: build_frame sinh UUID và gọi Vision ngay khi cờ event bật, trước khi repository xác minh machine_run. Product có thể gắn sample không có machine run; retry chỉ so frame ID; dashboard vẫn đòi OK+NG=Total.
- Sau: telemetry và product event tách biệt. record_frame xác minh machine RUN/độ mới/active machine run, lưu sample và trigger có ID ProductManager trong transaction. Build_frame không sinh ID/call Vision. Không event hoặc không có active run thì không cấp Product ID.
- product_events là bảng trigger vỉ tối thiểu, không phải full Event system. ID, sample_id, ordinal đủ định danh; source, trigger timestamp, collection và machine run lấy qua sample, không nhân bản foreign key machine_run hoặc totals vào sản phẩm.
- process_frame đọc trigger pending, gọi VisionInterface.inspect với ID có sẵn ngoài transaction. SimulatedVision hỗ trợ results=(OK,NG,OK) xác định, trả SIMULATION/timestamp; simulate_sorting ánh xạ OK/NG, giữ ERROR/TIMEOUT UNKNOWN, cho phép mismatch để kiểm tra.
- record_inspection khóa trigger rồi so toàn bộ kết quả canonical nếu ID đã có: giống trả no-op, khác báo conflict. PK/FK/unique bảo vệ identity ở DB; frame retry kiểm tra cả timestamp/payload. Không dùng frontend chống duplicate.

### Schema/API và điều cần biết
- Migration mới 003_product_events.sql, chưa chạy; không sửa 001 hoặc 002 trong phase này. Constraint products→events và sample/collection đặt NOT VALID để không giả lập trigger cho lịch sử cũ; ghi mới vẫn được kiểm tra. Guard DB yêu cầu sample thuộc ACTIVE machine run và connected/running=true; kiểm tra freshness thuộc repository khi nhận sample.
- Kết quả đến sau STOP/collection end được lưu nếu trigger đã được xác nhận trước đó. Không ghi trigger mới sau STOP. Do vậy thống kê lịch sử có thể tăng khi pending được xử lý; immutable report snapshot chưa thuộc phase này.
- /snapshot, /analytics/all, /production-summary, /vision-summary, /vision-result thêm machine_run_id optional; khi chỉ đưa machine_run_id thì resolve collection, khi đưa sai cặp trả 404. Bộ lọc áp dụng cho products/vision summary/pending; telemetry/alarm giữ scope collection. product_scope trong snapshot/analytics ghi rõ hai ID.
- API giữ timestamp trigger; thêm inspection_timestamp, source, sample_id, machine_run_id, collection_run_id trên mỗi result. Field result/ID/sorting lấy cột canonical, không để JSON payload ghi đè.
- Total/total_checked/total_product là tổng terminal OK+NG+ERROR+TIMEOUT. pending_count riêng. OK/NG rate dùng mẫu số OK+NG, null nếu không có kết quả chất lượng. Hai summary cùng service/query, AI build_context cũng dùng snapshot đó.
- Dashboard không đổi layout: validator cộng ERROR/TIMEOUT, chart có bốn loại, tooltip tổng hiển thị lỗi/pending; dữ liệu null/âm hoặc tổng sai vẫn bị từ chối. Rule AI chỉ sửa câu báo pending để không nhầm là chưa có vỉ.

### Kiểm chứng và giới hạn
- 47 Python PASS (36 cũ + 11 lifecycle), 0 FAIL/ERROR; 9 JS PASS (8 cũ + 1 thống kê); node --check PASS. Test dùng DB cursor/transaction giả, không PostgreSQL/network/PLC/Vision thật.
- Kịch bản deterministic qua gateway→repository→Vision→sorting→service/public API: Total=3/OK=2/NG=1, đúng machine run. Bao phủ ERROR/TIMEOUT, mismatch, rates, source/ID, retry và conflicting result, pending, late result, STOP/UNKNOWN/no-event, filter hai machine runs.
- Chưa áp dụng/thử DDL/FK/trigger/concurrent transactions trên PostgreSQL, chưa browser thật; SQL giả trong test không thay thế integration test.
- Trigger pending có ID bền vững trong DB khi runtime được triển khai; chưa có worker startup tự quét pending cũ. Retry trong process giữ inspection result trong cache; chưa có outbox kết quả tồn tại qua crash. Không fabricate OK hoặc duration để lấp khoảng thiếu.
- Legacy vision_trigger/vision_logger/batch còn phục vụ đường public cũ; không được dùng như đường ghi mới cho SCADA. Không đổi dependency, không chạy migration/ghi DB thật và không commit.


## Phase Alarm lifecycle — 2026-09-09, chưa commit

- Trước phase: `5f2376be1b5c39215a81f9d4b78daf1af273c0f1` đã gộp Run Session/Product Vision; working tree clean. Các ghi chú chưa commit của hai phase trước là lịch sử.
- Trước/sau: từ active theo collection, chưa ACK/restart continuity → instance theo source/flow, raise một lần, ACK không CLEAR, quan sát false mới CLEAR, re-raise ID mới. Giữ lịch sử event cũ, bổ sung migration 004 chưa chạy.
- Tạo `database/alarms.py`, `database/migrations/004_alarm_lifecycle.sql`, `tests/test_alarm_lifecycle.py`, `Documentation/ALARM_LIFECYCLE.md`.
- Sửa `database/repository.py`, `database/service.py`, `backend/main.py`: transition trong transaction cũ, snapshot quality, hai API GET active/history; không có ACK endpoint khi chưa Auth.
- Sửa `ai_agent/rule_engine.py` để nhận alarm assessment UNKNOWN; `dashboard/dashboard.js` chỉ nhận WARNING/CRITICAL là alarm severity. Không redesign hoặc thêm AI feature.
- Sửa fixture `tests/test_machine_runs.py`, `tests/test_product_lifecycle.py` để lưu/đọc lifecycle thật trong DB giả; `tests/test_regressions.py` thêm status ASSESSED vào fixture, giữ assertion; `tests/dashboard.test.cjs` xác nhận NORMAL/INFO không là severity hợp lệ.
- 13 test mới bảo vệ raise/poll/retry, ACK idempotent/không CLEAR, CLEAR/re-raise, restart/ACK/origin run, UNKNOWN/stale/disconnected, kết thúc collection, nguồn/severity/run, isolation flow, timestamp lỗi, API chỉ đọc, rollback và schema guard tĩnh.
- Kiểm chứng: **60 Python PASS / 0 FAIL / 0 ERROR; 9 JavaScript PASS / 0 FAIL; JS syntax PASS**. Không DB/network thật; không migration hoặc service/thiết bị thật. Test doubles chưa chứng minh DDL/concurrency/backfill PostgreSQL.
- Giới hạn: chưa watchdog, protected ACK/UI, pagination history >100, hoặc link mọi machine run bị ảnh hưởng. Legacy không có flow giữ UNKNOWN; ngưỡng mô phỏng chưa phải ngưỡng máy thật. Chi tiết tại `Documentation/ALARM_LIFECYCLE.md`.
- Cập nhật PROJECT_CONTEXT cùng phase. Dừng ở thay đổi chưa commit để người dùng review; bước integration DB/Auth/UI chưa tự thực hiện.


## Phase Event / Audit foundation — 2026-09-09, chưa commit

- Checkpoint Alarm đã chấp nhận: `4a27370df2f2b11c397f552ad3366f35f8d6bbdd`; working tree clean trước phase. Các ghi chú Alarm chưa commit phía trên là lịch sử.
- Trước: chỉ có product trigger/alarm transition tables; chưa nhật ký nghiệp vụ chung. Sau: events append-only, actor nullable, UTC và metadata; giữ riêng nguồn sự thật Product/Alarm.
- Tạo core/events.py, database/events.py, migration 005_event_audit.sql chưa chạy, tests/test_events.py và Documentation/EVENT_AUDIT_FOUNDATION.md. Không sửa migrations 001–004.
- Repository/machine_runs ghi gateway/machine/connection events đúng transition trong cùng transaction; state kết nối riêng giữ dedupe qua restart. API GET /events có limit/cursor/time/category/type/source/run filters; không có mutation endpoint/Auth/ACK API.
- Thêm 14 tests; mở rộng fixture tests/test_machine_runs.py, không bỏ/làm yếu assertion cũ. **74 Python PASS / 0 FAIL / 0 ERROR; 9 JS PASS / 0 FAIL; syntax JS PASS**. DB/HTTP/DOM đều giả, không gọi DB/network/service thật.
- Event immutable qua insert-only service và trigger chống UPDATE/DELETE/TRUNCATE; test idempotent/conflict giữ nội dung cũ và rollback khi audit write lỗi. Chưa xác minh DDL/trigger/FK/concurrency trên PostgreSQL thật, nên chưa coi là nghiệm thu vận hành.
- Cập nhật PROJECT_CONTEXT và ghi chú SCADA design trong cùng phase. Chưa Auth/Events UI/email/Excel/PLC/VisionPro/AI feature/worker. Dừng chưa commit để review; integration DB và Auth là bước sau chưa tự chạy.


## Phase Authentication + RBAC — 2026-09-09, chưa commit

- Checkpoint Event `3783428bab62019cf4ec5294211b39739fdd8cd8` đã chấp nhận, working tree clean trước phase. Auth chưa commit; các mục Event chưa commit là lịch sử.
- Trước: monitoring public, ACK chưa có endpoint. Sau: session HttpOnly/CSRF + backend OBSERVER/MANAGER enforcement, monitoring cần login, Manager ACK/audit đồng thời, Observer đọc vận hành/AI nhưng không ACK và không xem AUTH events.
- Tạo core/auth.py, backend/auth.py, database/auth.py, database/users.py, migration 006_auth.sql chưa chạy, tests/test_auth.py và Documentation/AUTH_RBAC_FOUNDATION.md. Thêm dependency argon2-cffi==25.1.0; không framework lớn, không tạo account tự động.
- UI chỉ thêm login/logout/role/ACK; giữ dashboard panels, relative same-origin API, xóa dữ liệu khi logout/401 và chặn response session cũ. .env.example thêm cấu hình không chứa credential; .env local giữ nguyên.
- LOGIN_SUCCESS/FAILED/LOGOUT và ALARM_ACKNOWLEDGED qua Event foundation; actor ACK là UUID/name từ session, không trust client. Password hash/token không trả ra API/audit. Lỗi audit rollback ACK.
- 14 Auth tests ASGI mới + 74 regression: **88 PASS / 0 FAIL / 0 ERROR**. JS 9 cũ + 4 Auth: **13 PASS / 0 FAIL**. Syntax JS, git diff --check và pip check PASS.
- Lượt test đầu lỗi fixture Windows socketpair/lazy-router/DOM username. Đã sửa fixture, giữ assertions; kiểm thử HTTP xác nhận 401/403/200, CSRF, role downgrade, inactive, expiry, revoke, audit và giữ ACK đầu tiên. Không làm yếu permission test để PASS.
- Đã cập nhật PROJECT_CONTEXT và SCADA design. Chưa migration/DB user/network service thật; có tải dependency từ PyPI. Chưa PostgreSQL DDL/concurrency, TLS/browser/LAN hoặc distributed throttling. CLI bootstrap được viết và hướng dẫn, chưa chạy.
- Không làm PLC/VisionPro, email/Excel, public registration/reset, full History UI hoặc AI feature. Dừng chưa commit chờ review; integration cô lập/bootstrap/browser là bước tiếp theo chưa tự triển khai.


## Database runtime validation — 2026-09-09, bị chặn môi trường

- Checkpoint Auth/RBAC `6d0449cb39c9d37a4d4b327fcdf471417f22bbfc` đã commit. Docker API chưa khả dụng; kết nối PostgreSQL cấu hình local port 5432 thất bại OperationalError.
- Chưa tạo DB validation, chưa chạy migration 001–006, chưa kiểm chứng SQL constraints/triggers hoặc runtime/Auth API với PostgreSQL thật. Không đánh dấu migration FAIL khi chưa chạy được.
- Không sửa code/migration/dependency; không ghi DB chính, không đổi .env hoặc tự bật Docker/container. Không thể đối chiếu schema/state DB chính trực tiếp do mất kết nối.
- Bộ offline: **88 Python PASS / 0 FAIL / 0 ERROR; 13 JS PASS / 0 FAIL; JS syntax, pip check, git diff --check PASS**. Không thay thế được nghiệm thu PostgreSQL runtime.
- Lưu DATABASE_RUNTIME_VALIDATION.md và PROJECT_CONTEXT. Chưa commit, chưa bắt đầu frontend. Cần PostgreSQL sẵn sàng rồi tiếp tục trên database disposable riêng.

## Database runtime validation — tiếp tục 2026-09-09, PASS

- Sau khi môi trường sẵn sàng, PostgreSQL 18.6 kết nối thành công. Mốc BLOCKED phía trên là lịch sử.
- Database chính blister_ai chỉ kiểm tra read-only; fingerprint schema và dữ liệu trước/sau trùng khớp. Không migration/ghi/xóa dữ liệu chính, không thay .env.
- Tạo database disposable blister_ai_validation_20260909_d95efdf5. Migration 001→006/checksum/rerun PASS; 13 tables, 20 FK, 38 indexes, 3 triggers; negative constraint/immutability checks PASS.
- Runtime SIMULATION collection/machine/product OK+NG/alarm raise-ACK-clear/events PASS với PostgreSQL thật. Auth/API ASGI login/Observer/Manager/ACK actor/idempotency/logout/revoke PASS; session thử đã revoke.
- Không phát hiện SQL bug cần sửa; không sửa runtime/migration/tests/dependency. Python 88 PASS/0 FAIL/0 ERROR; JS 13 PASS/0 FAIL; JS syntax/pip check/git diff --check PASS.
- Cập nhật DATABASE_RUNTIME_VALIDATION.md và PROJECT_CONTEXT.md; chưa commit. Đủ gate DB để bắt đầu SCADA frontend simulation-first, chưa làm frontend.
- Chưa kiểm chứng migration dữ liệu legacy, concurrency/load, browser/TLS/LAN hoặc thiết bị thật. DB chính vẫn chưa schema mới. Giữ DB disposable để review; chuyển đổi DB chính cần bước riêng.

## Promote MAIN database — 2026-09-10, BLOCKED trước migration

- Đã đọc yêu cầu, cấu hình loader/connection, migrations 001→006 và CLI user. Target cấu hình là blister_ai.
- Kết nối mới OperationalError; port 5432 không reachable; Docker thiếu pipe dockerDesktopLinuxEngine. Chưa inspect/fingerprint/backup được MAIN nên dừng trước migration, không ghi hoặc xóa dữ liệu.
- Chưa runtime/Auth smoke hoặc kiểm tra user; không tự tạo credential. Chưa xác minh lại validation DB, không xóa nó.
- Offline: 88 Python PASS/0 FAIL/0 ERROR; 13 JS PASS/0 FAIL; syntax/pip/diff check PASS.
- Chỉ tài liệu thay đổi, chưa commit. Lưu MAIN_DATABASE_PROMOTION.md và context; không sửa runtime/config/dependency/frontend.
- Tiếp theo: PostgreSQL sẵn sàng → inspect → backup xác minh → fingerprint → migration chuẩn → bảo toàn legacy → simulation smoke → Auth nếu có user.

## Promote MAIN — tiếp tục 2026-09-10: migration/simulation PASS

- Start lại container PostgreSQL hiện có (lúc inspect vẫn Exited). Inspect MAIN chỉ public legacy, không conflict.
- Backup pg_dump custom blister_ai_pre_scada_20260910_084135+0700.dump, 246830 bytes; archive listing và table-data entries PASS, Git ignored.
- Fingerprint legacy trước/sau migration/smoke không đổi. Migrations 001→006 + checksum ledger PASS; schema 13 bảng/20 FK/38 indexes/3 triggers enabled.
- Smoke giữ trên MAIN: 6 samples, 1 machine run ENDED, Total=3/OK=2/NG=1, 5 events, SIMULATION. Không chạy thiết bị thật.
- MAIN users=0: Auth smoke chờ người dùng bootstrap bằng CLI, không tạo mật khẩu. Chưa frontend.
- .env hash không đổi, MAIN vẫn blister_ai; validation DB còn nguyên. Không chạy lại offline tests đã PASS (88 Python/13 JS); diff check PASS.
- Chỉ cập nhật tài liệu và helper/receipt/backup ignored, không sửa runtime/config/SQL/dependency, chưa commit. Xem MAIN_DATABASE_PROMOTION.md để tiếp tục Auth.

## Auth MAIN sau bootstrap — 2026-09-10, chờ tương tác

- User hieukay/MANAGER và observer/OBSERVER active đúng MAIN; chưa login/session/audit. ASGI protected không cookie trả 401 PASS; không active alarm.
- Chưa xác minh login/monitoring/Observer403/ACK/logout. Không bypass auth hoặc thay password.
- Helper ignored .runtime/main_auth_smoke.py syntax PASS, chưa chạy: nhập ẩn tại terminal local, Auth/DB thật, report không secret.
- Cập nhật context/MAIN_DATABASE_PROMOTION. Không sửa runtime/migration/history; không lặp offline checks; diff check PASS. Chưa chốt phase/frontend.

## Chốt MAIN Auth / promotion

Report smoke MAIN đã xác nhận hai role login/me/monitoring/logout PASS, Observer403 và unauthenticated401 PASS. Manager ACK NOT_RUN vì không active alarm phù hợp, được người dùng chấp nhận. Chốt database phase; chỉ commit tài liệu, không credential/backup/runtime.

## SCADA Frontend 1 — 2026-09-10, chưa commit

- Commit docs database d8d808e trước frontend, working tree clean; không commit secret/runtime/backup.
- Trước: dashboard cũ nhiều endpoint/biểu đồ, lịch sử alarm và ACK trên HOME. Sau: Login/shell/HOME công nghiệp, snapshot thống nhất, active alarm thật, history/chart/ACK UI để phase sau; không thay API backend.
- UI source/freshness/run/servo/vision/production, placeholders và AI scroll/Enter/loading/XSS-safe. Stale timer xóa số live, lịch sử gắn nhãn rõ; logout401 chặn response cũ.
- Tests frontend cập nhật coverage phù hợp scope, giữ backend Auth/ACK regression. Python88 PASS, JS21 PASS, syntax/pip/diff PASS.
- Browser Edge thật: Login/401 API trên MAIN PASS; HOME dùng fixture session browser và MAIN snapshot read-only. 1366/1920 không overflow sau chỉnh spacing; chat dài scroll riêng, không pageerror. Không xác nhận login browser thật/AI model/TLS/máy thật.
- Chỉ frontend/tests/docs thay đổi; không migration/DB write/account/config/dependency. Đã lưu SCADA_FRONTEND_1.md/context/design note; frontend chưa commit, dừng review.

## SCADA Frontend 2 — 2026-09-10, chưa commit

- Baseline Frontend1 commit 4d65ed3; bắt đầu clean. Reuse shell/Auth/HOME, hoàn thiện Overview/Production/Vision; không backend/schema đổi.
- Trước: ba trang placeholder. Sau: Overview process với subsystem NOT AVAILABLE có căn cứ, Production đúng active machine run và 10 latest products, Vision latest/summary/defects collection gắn nhãn history/source.
- No-active/stale/offline không fake số live, Production không lẫn collection totals; scoped timer không bị poll mới gia hạn sai. DOM an toàn cả product/defect.
- Python88/JS31 PASS, syntax/pip/diff PASS. Browser 1366/1920 cả ba trang PASS, không pageerror, table bounded; MAIN read-only và fixture browser rõ ràng, không login user thật trong lượt này.
- Không DB write/migration/credential/control/thiết bị thật, không Phase3. Lưu SCADA_FRONTEND_2/context; chưa commit để review.


## SCADA Frontend 3 — 2026-09-11, chưa commit

- Baseline Frontend2 4331a09 đã commit, working tree clean. Thay Events/Alarms placeholder bằng hai trang dùng API hiện có, không backend/schema đổi.
- Events: filter đúng API, cursor opaque 50/request, cap 500; safe DOM, actor null, AUTH theo role. Alarms: Active/History riêng theo flow, history cleared trong 100 instance API, condition UNKNOWN khi stale, ACK không CLEAR.
- Manager ACK không gửi actor, có CSRF/busy/retry/error/refresh; Observer không request ACK. Logout/401/role change loại bỏ response và dữ liệu cũ.
- Python88/JS42 PASS, syntax hai JS/pip/diff PASS. Browser Events/Alarms 1366/1920 PASS; MAIN read-only event/cursor thật, browser session/ACK fixture riêng; unauthenticated HTTP401 thật PASS.
- Runtime Manager ACK MAIN NOT TESTED vì chưa có authenticated Manager session, active=0 lúc đọc; không SQL demo/đổi domain. Không ghi MAIN blister_ai, migration, account, dependency hoặc thiết bị thật.
- Bàn giao SCADA_FRONTEND_3.md/context, helpers/ảnh ignored .runtime; dừng chưa commit, không Phase4.


## SCADA Frontend 4 — 2026-09-11, chưa commit; MAIN runtime còn chờ

- Frontend3 d101b26 đã commit, bắt đầu clean. HISTORY từ placeholder thành danh sách/select/filter, summary theo machine_run scoped, 10 products, charts OK/NG và inspection time SVG.
- Thêm start/end read-only cho /machine-runs, filter timezone-aware/inclusive started_at trước limit100; không duplicate aggregate/schema/migration. Không fabricate telemetry/cumulative chưa có API.
- Historical values độc lập freshness; ACTIVE chưa final, INTERRUPTED không giả STOP/duration. Hai role, safe DOM, empty/error và pending-response guard.
- Python92/JS49 PASS; syntax/pip/diff PASS. Browser fixture History 1366/1920 PASS, không overflow/pageerror; unauthenticated401 thật PASS.
- MAIN read-only inspection chưa chạy thành công: port5432 refused, Docker engine chưa sẵn sàng. Đã mở Desktop và backend local; chưa xác minh current_database/history runtime. Không ghi MAIN/reset/migration/account/credential.
- Bàn giao SCADA_FRONTEND_4.md/context, helpers/ảnh .runtime ignored. Chờ MAIN read-only smoke, dừng chưa commit; không Excel/email phase.


## Chốt Frontend 4 MAIN smoke — 2026-09-11

- PostgreSQL sẵn sàng, MAIN blister_ai xác nhận read-only. API ASGI thật + isolated auth fixture: 38 runs, 4 filter checks và summary/products đối chiếu SQL cả 38 PASS.
- Browser MAIN payload 1366/1920 PASS; ENDED selection, ACTIVE/ENDED/INTERRUPTED, source SIMULATION, OK/NG distribution và 1 inspection point đúng; không JS error/overflow. MAIN không có empty-products run, offline regression đã PASS; không chèn dữ liệu demo.
- Không sửa runtime source trong lượt chốt, không DB write/migration/FakePLC/login-session DB. Cập nhật tài liệu, diff check PASS; commit Phase4 theo phê duyệt, không Excel.


## Phase 5 — Excel Report / Export, 2026-09-11, chưa commit

- Thêm backend-generated XLSX History/Events/Alarms và ba download buttons; reuse snapshot/EventQuery/list_events/list_alarms, readonly repeatable transaction. Không workbook DOM, không aggregate/schema/Auth redesign.
- Scope: selected run (full results/telemetry bounded10000), applied Events filters/role, alarm flow + cleared limit100. Workbook typed UTC/rates, headers/freeze/filter, text-only runtime strings; metadata/raw payload secret omitted. openpyxl3.1.5 mới.
- MAIN readonly export PASS: History1 product/2 telemetry khớp SQL; Events75, AlarmHistory72. Không data/session DB write. Đã xem6 sheet render; browser3 downloads1366 PASS, filename và bytes khớp workbook MAIN, error/retry đúng, no pageerror.
- Python100/JS53 PASS; syntax/pip/diff PASS. Runtime/test browser dùng isolated auth fixtures, chưa Microsoft Excel desktop hoặc session thật end-to-end. Giữ cap rõ ràng, không silently truncate.
- Cập nhật EXCEL_REPORT_EXPORT.md/context; artifacts .runtime ignored. Dừng chưa commit, không Email/schedule/PDF/control.

## Phase 6 — Email Notification, 2026-09-11, chưa commit

- Bắt đầu clean tại Phase5 6ba0f46. Thêm worker notifications riêng, chỉ đọc RAISED committed, mặc định CRITICAL; WARNING opt-in. Không SMTP trong Gateway/FastAPI, không lifecycle/API/frontend/schema/dependency thay đổi.
- Một lần thử/instance, cursor consume trước SMTP, skip backlog khi restart; notification-only advisory lock chống worker trùng. Lỗi SMTP log mã an toàn, không retry/rollback alarm; ACK/CLEAR và generic events không email.
- Environment opt-in/TLS/socket timeout; .env.example placeholders, không .env/credential thay đổi. CLI --check, --test một SIMULATION/TEST message, worker terminal riêng. Không thêm trạng thái UI vì chưa heartbeat.
- Python113/JS53 PASS; syntax/pip/diff PASS. 13 tests mới mock SMTP/DB, gồm concurrent ACK khi SMTP chờ, timeout không rollback. Local config DISABLED; chưa email thật.
- MAIN read-only smoke query/lock BLOCKED ngay connect (OperationalError, SQLSTATE null), chưa SQL runtime PASS. Không migration/write/reset/history/account/session/FakePLC.
- Policy best-effort: không replay downtime, không delivery ledger/retry; cursor có thể bỏ sót khi concurrent producers commit lệch ID. Không tuyên bố exactly-once delivery. Bàn giao EMAIL_NOTIFICATION.md/context; dừng chưa commit, không Final AI/E2E.
