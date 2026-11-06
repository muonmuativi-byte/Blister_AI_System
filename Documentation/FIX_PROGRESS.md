## 2026-10-30 — FIX status publisher and unified LIVE Web

- Lỗi trước: temp cố định + Windows sharing window làm `os.replace` WinError5, exception trở thành runtime ERROR dính; canonical LIVE không cấp legacy V0/Overview.
- Hành vi sau: single writer lock, unique temp+fsync, bounded retry/read, fail-closed recovery; same-owner canonical preview và telemetry hợp nhất ba panel, machine/servo không suy diễn.
- Tests:181Python+46Vision+96JS PASS; concurrent reader/writer, multiple writer, interrupted replace, recovery, no truncation/stale/dedup/no-write covered.
- Chưa hoàn thành: operator chưa chạy joint hardware acceptance 60s sau fix. Next duy nhất: chạy hai Terminal trong report và gửi canonical artifacts+screenshot. No PLC write/motion/commit.

## 2026-10-30 — Real PLC polling inside canonical Vision runtime

- Trước: canonical run_vision pipeline chỉ xuất PLC RevC MOCK_ONLY; REAL PLC READ nằm ở Phase09E sidecar, nên Camera runtime và Web chưa có cùng authoritative PLC status.
- Sau: canonical runtime trực tiếp sở hữu một Phase09D allowlisted READ worker; poll async, status/history/correlation cùng Vision/Gateway, Web hiển thị class/confidence/D200/D270/ACK/RTT/read count. Không có sender/write/motion path.
- Real smoke:2poll/10responses/endcode0000; D200/D270/ACK/epoch/lease/D3080 all0; CONNECTED+NOT_READY_ZERO_EPOCH_LEASE; write/motionfalse. Mock test xác nhận disconnect clears values và stale gate.
- Tests114Python+46Vision+96JS PASS; `git diff --check` PASS. Chưa chạy Basler LIVE/dashboard screenshot hoặc physical reconnect trong Codex.
- Chưa hoàn thành: operator 30s BASLER LIVE cùng Web/PLC, approved recipe/source2/MACHINE sync/epoch lease/RevC journal/GXSim/physical safety. Next: chạy hai lệnh trong `REAL_CAMERA_PC_PLC_WEB_ACCEPTANCE.md` và gửi run folder+screenshot.

## 2026-10-30 — Canonical runtime and RevC mock contract

- Lỗi kiến trúc trước: Quality/Candidate/Gateway chỉ chạy trong CLI/Phase09E sidecar; GUI `run_vision.py` chỉ hiển thị latest preview nên canonical runtime chưa phát Job lifecycle/Web status.
- Sau sửa: `VisionSession` phát snapshot đã persist vào bounded worker; cùng Object UID đi qua Observation/Quality/Candidate/blocked Gateway, Web đọc atomic canonical status. Queue overflow fail-closed; inference không đợi PLC/SQLite/Web.
- RevC: decoder provisional và terminal SQLite consumer chỉ mock/local; ACK receipt, execution, motion và terminal outcome vẫn tách biệt. Không hardcode journal device và không có PLC writer.
- Kiểm chứng: real stored replay307/305/1UID→1Candidate, official Quality UNKNOWN, queue0/overflow0/writefalse/motionfalse; 112+46+95+15 tests PASS.
- Chưa hoàn thành: operator UI run, GX Simulator2, GXW/native log/retention/ownership, journal address approval, live RevC read/write và physical AUTO.
- Bước tiếp theo: operator chạy `run_vision.py` ở REPLAY REAL cùng backend và trả canonical `active_status.json`.

## 2026-10-30 — Phase09E real observability integration

- Trước: VisionSession có UID nhưng Web V0 chỉ Blister detection; Phase30 MC chỉ one-shot CLI; Web không có camera+PLC+Gateway joint health. Không có combined owner/freshness/log entry point.
- Sau: một owner Basler + một READ-only PLC worker + Candidate ledger blocked + atomic Web status; endpoint/UI hiển thị camera/FPS/latency/UID/quality, PLC/D200/readiness và Gateway. Stale/stop/failure xóa live values; zero epoch/lease NOT_READY; recipe PROPOSED, queue0, write/motionfalse.
- Kiểm chứng: real PLC poller5/5/endcode0000; stored LIVE305obs=>1UID/1Candidate/dedup;82Python+22handoff+94JS PASS, syntax/diff PASS; external Vision Python DRY_RUN PASS. Không mở camera/browser LIVE từ Codex, không PLC write/GXW/model/tracker/calibration/protocol edit.
- Chưa hoàn thành: operator combined 60s LIVE acceptance, GX Online Compare, PLC F1–F6, approved recipe/groundtruth, MACHINE/TCP+capture sync, source2/status channel. Bước tiếp theo duy nhất: operator chạy lệnh Phase09E trong report và gửi `health_report.json` + `status_history.jsonl`.

## 2026-10-29 — Phase09D real MC READ acceptance

- Lỗi/rủi ro trước: công cụ read cũ không bao phủ đúng Phase30 ranges; chưa có log 5 vùng cùng timestamp/RTT/end-code; ping/route không đủ chứng minh MC; Phase30 bridge dễ bị hiểu nhầm là đã vào AUTO staging.
- Sau: thêm diagnostic allowlist D200, D270, D1100..1115, D1480..1483, D3080..3082, dùng lại `mc_udp.py`, DRY_RUN mặc định, xác nhận LIVE riêng, mỗi vùng đúng một 0401, không WRITE/motion. Hardware 5/5 PASS từ đúng endpoint, endcode0000, mọi word=0, RTT0.9857..3.3439ms.
- Kiểm chứng: Phase30 SHA khớp; render/đọc Ladder pages165/167/169; Ethernet direct/ARP; không active Python sender/camera. 91project relevant+22official handoff=113PASS/0FAIL bằng repo venv. Lần broad discovery bằng system Python thiếu dependency bị loại khỏi kết quả. Không online-compare CPU, không GX Simulator2, không TEST WRITE.
- Chưa hoàn thành: bridge M838..M841→AUTO staging, consume/backpressure/reset, source2 và identity-bound lifecycle feedback. Physical AUTO khóa. Bước tiếp theo duy nhất: PLC specialist GX Works2 online compare Phase30 trước review TEST WRITE source1 cô lập.

## 2026-10-29 — Product Recipe V1 draft + REAL validation preparation

- Trước: Quality Engine runnable nhưng thiếu recipe, slot centers và ground-truth process;5real results UNKNOWN.
- Sau: đo305 LIVE observations, tạo draft10slot layout5+5 và numbered preview. Tách MEASURED khỏi proposals0.96 confidence/0.015 tolerance/3frames; mọi mục vẫn operator approval required.
- Thêm versioned recipe persistence/production approval gate và explicit diagnostic draft mode. Diagnostic proposesOK trên305/305 frames nhưng official result vẫn UNKNOWN/code0/validfalse, Gateway/motion false; production loader từ chối draft.
- Thêm REAL-only ground-truth record validator/tool theo full Object UID; synthetic/test bị cấm khỏi real acceptance, occluded/ambiguous không mang quality label. 199project relevant+22handoff=221PASS.
- Chưa hoàn thành: product identity, operator approval, real MISSING/BROKEN/WRONG_MODEL/occlusion samples, independent validation/confusion matrix, MACHINE/TCP/encoder/source2. Bước tiếp theo: operator review preview/recipe và ký/chỉnh approval fields.

## 2026-10-29 — Quality Decision Engine offline

- Lỗi/trống trước: năm YOLO class mới chỉ là evidence; chưa có approved recipe/slot/temporal mapping, nên Candidate luôn NOT_EVALUATED và không có QualityResult versioned.
- Sau: thêm recipe-bound Object-UID engine, one-to-one normalized slot matching, temporal/confidence/ambiguity/occlusion guards và immutable final result. Class mapping kiểm tra được: OK1/MISSING2/BROKEN3/WRONG_MODEL4; mọi thiếu/xung đột trả UNKNOWN0. Không suy OK từ blister_full hoặc MISSING từ detection vắng.
- Nối Candidate bằng immutable quality view; Gateway ghi lifecycle quality nhưng vẫn không queue/motion vì geometry/encoder/source2 gates. 5UID thật từ LIVE+3replay đều UNKNOWN đúng do recipe thiếu; no ground truth/accuracy claim.
- Kiểm thử:195 relevant project+22 official handoff=217PASS/0FAIL. Synthetic rules tách rõ khỏi real replay. Artifacts `.runtime/quality_decision/final`; report `Documentation/QUALITY_DECISION_ENGINE.md`.
- Chưa hoàn thành: approved product recipe, registered slots, labeled real defects, threshold/confusion-matrix acceptance, MACHINE/TCP, encoder sync, source2. Bước tiếp theo duy nhất: operator cung cấp một approved recipe+Object-UID ground-truth package để chạy acceptance.

## 2026-10-29 — Phase09B.3/09C Candidate→offline Gateway

- Lỗi/trống trước: Phase09A schema chưa tích hợp; Candidate thật chưa có durable queue/ledger; receipt ACK dễ bị hiểu nhầm là Job/Motion DONE; PC queue chưa tách receiver cache; reconnect/reset chưa có lifecycle rõ.
- Sau: Phase09B.3 pin source legacy thật và tạo5Candidate từ evidence; Phase09C thêm hash-chain ledger, bounded queue, one-writer lock, Sender V2 reuse, restart/reconcile failclosed. REAL candidates chỉ CANDIDATE/BLOCKED; TEST fixture riêng mới tới MAILBOX_ACKED. ACK không thể gọi bridge/DONE; source2 vẫn khóa.
- Kiểm thử cuối:119project+22handoff=141PASS/0FAIL. Cache4:4ACK+2pending; capacity10 test:10ACK. LOST ACK reconcile same seq, epoch reset no replay, NOT_READY/full/expiry/invalid/reserved/source2/OK-no-motion đều test. Không PLC/GX/camera/motion/DB.
- PLC mới: prompt nêu PhaseMAIN snapshot D1328→D3000, seq D1332→D3080, count D3082, M812 diagnostic; chưa có file GXW/PDF/Xref để xác minh. Contract chỉ rõ overwrite handshake, identity/status, class route và acceptance cần PLC specialist.
- Chưa hoàn thành: quality/TCP/encoder sync, source2 protocol, durable production service, PLC ACTIVE/DONE status, GX Simulator2 và hardware. Bước tiếp theo duy nhất: bổ sung exact PhaseMAIN GXW+PDF+Xref/Device List rồi review `Documentation/PHASE09C_PLC_BRIDGE_CONTRACT.md` với PLC specialist.

## 2026-10-29 — Phase09B.2 LIVE timing audited; stale protection prepared

- Audit toàn phiên LIVE run-20261029T055358685286Z:307frames/305confirmed observations/309ledger events khớp nguồn;1confirmed UID, thêm1tentative UID hết hạn sau gap2.863s. Confidence0.964918–0.968525; source REAL_LIVE, Job0, motionfalse.
- Predict P50/P95/P99/max=83.943/110.692/149.081/2787.662ms; bỏframe0 max214.671ms. Host age94/125/171.04/2843ms; processing cadence10.172Hz. Outlier nằm trong first model.predict, chưa đủ trace quy riêng warmup/YOLO/scheduler.736skipped block IDs không phải packet-loss measurement; chưa thấy backlog tăng dần, chưa xác minh exposure age.
- Thêm vision/observation_timing.py + scripts/phase09b_timing_audit.py; instrument standalone_session host end/domain/resolution/predict stages; adapter/CLI thêm STALE_OBSERVATION, configurable250ms diagnostic-only, failclosed unknown/domain mismatch; historical export không cấp motion. Giữ model/ROI/H/tracker/mailbox. Legacy307frames TIMING_UNKNOWN do thiếu metadata; không bịa timestamp/schema.
- 91testsPASS (timing7+audit2+adapter11+runner11+standalone21+V1538+mailbox31); reexport whole sessionPASS;19protected/original hashes unchanged. Artifacts .runtime/phase09b2_timing_audit; report Documentation/PHASE09B_2_LIVE_TIMING_ACCEPTANCE.md. Không camera/PLC/motion/GX/commit/tag/push.
- Chưa nghiệm thu ngưỡng motion, root cause2.8s chưa phân rã, Phase09A/schema/bridge vẫn chờ. Một bước operator: capture LIVE30s bằng lệnh trong report để có metadata/predict diagnostics mới, Job0/PLCfalse.

## 2026-10-29 — Phase09B/12 observation CLI runnable; Job schema/PLC bridge blocked

- Đọc đúng PLC_PHASE12_HANDOFF/PHASE12_INTEGRATION_INPUT_2026-10-29 (MD/GXW/PDF167p/README); bộ này xác nhận không có 5file Phase09A builder/demo/jobs/MAILBOX_PROTOCOL/MAILBOX_V1_6. Không bịa schema/Job/codec. Operator báo GX một Job108/class2 PASS; không test lại PLC và không gọi Codex GX PASS.
- Thêm scripts/phase09b_observations.py: defaultDRY_RUN, --frames export, --replay fresh YOLO, --live --confirm-camera-free --seconds30 cho operator. Reuse VisionSession và OS owner.lock; SDK từ chối Pylon busy. Sau session close export toàn frame log thành observations/detections/objects_summary/session_summary/validity_report + last historical preview; batch, chưa online dispatcher. Không source/tracker/model/H/ROI/mailbox edits; không camera/PLC thật.
- 958fresh realBMP replay=319+319+320 →175+274+362confirmed observations,1/1/2UID,0duplicate events; raw detections khớp baseline, protected hashes/input hashes khớp. Source REAL_REPLAY; quality UNKNOWN, MACHINE/encoder null, motionfalse. Job=0 vì schema thiếu. Output .runtime/phase12_integration_audit/fresh-1..3; real-replay-observation-example.json UID thật d781ba28-5be8-5179-a857-7b2e30b95624.
- 53testsPASS (11runner+11adapter+31mailbox simulation); existing TEST demo4/4DELIVERED/accepted4, độc lập REAL vision. PYTHON_SIMULATOR_PASS giới hạn TEST mailbox; GX_SIMULATOR_PENDING/PLC_HARDWARE_PENDING/LIVE_CAPTURE_PENDING cho integration. Không BUSY execution acceptance hoặc full end-to-end claim.
- PDFp165 Direct D210..213/M510|M540→D220..223, p166M640→D260..265/M699/D270/M650, p167M670completion chỉD27020; M520 riêng mớiD20040. Không thấy mailbox receipt→Direct bridge; M601full không gate intake. Spec Documentation/PHASE12_BRIDGE_PATCH_SPEC.md gửi PLC, không sửa GXW.
- Báo cáo/lệnh operator: Documentation/PHASE09B_PHASE12_SOFTWARE_INTEGRATION.md. Một bước operator tiếp theo: release Pylon/Standalone rồi capture observation30s bằng CLI trên, không khởi động motion. Mapping Job/migration/queue/finalize/bridge chờ schema gốc và PLC specialist. Không commit/tag/push hoặc giả QD75DONE.

## 2026-10-28 — Phase09B adapter observation độc lập; chờ schema Phase09A

- User xác nhận Phase08/09A PASS và source đang ở chatbox PLC riêng, sẽ đưa vào Documentation/PLC_PHASE09_HANDOFF; chưa có bộ file tại lần kiểm tra cuối. Không tìm thấy 6file bàn giao/builder/demo/protocol đã nêu; không tự tạo Job schema/codec hay test lại PLC.
- Thêm vision/job_observation.py và tests/test_job_observation.py: normalize snapshot ObjectLedger thật, xác thực session/generation/UID/frame/event/parent-pocket, dedup last-frame retry, camera/host time riêng, raw snapshot đầy đủ. Observation envelope nội bộ KHÔNG phải Job Phase09A; chưa queue/migration/CLI LIVE/integration Gateway. Không camera/model/PLC owner mới.
- Quality NOT_EVALUATED/null/false, BOARD PROVISIONAL riêng, MACHINE world_mm và encoder-at-capture null, sync UNSYNCHRONIZED, motion false. Không thay VisionSession/tracker/model/H/ROI/mailbox/GXW.
- 11adapter +8V1.5.3 tests=19PASS. 958/958 BMP hash cùng model/H/ROI/manifest khớp. Bản adapter cuối chạy trên log replay319+319+320:811confirmed observation events,1/1/2UID,958identical retry bị bỏ; Job=0. Đây không fresh inference hoặc LIVE. Artifacts .runtime/phase09b_source_audit; report Documentation/PHASE09B_SOURCE_AUDIT.md.
- LIVE_CAPTURE_PENDING / JOB_GATEWAY_MAPPING_PENDING. Bước tiếp: đọc bộ file user bổ sung rồi thực hiện mapping/migration/queue/CLI và fresh replay; không phát lệnh PLC/motion, không commit/tag/push. Đã hỏi và user đã xác định đường dẫn; không cần hỏi lại.

## 2026-10-26 — V1.6.3 READ PASS; scratch WRITE BLOCKED sau audit hồ sơ mới

- Operator xác nhận READ thật 192.168.0.10:5040 PASS: D400/401=[36173,5], D1100..1115/D1400..1403/D1480..1483 đều 0. Không yêu cầu đọc lại; không tái kiểm raw log trong task.
- Trong task PLC_HANDOFF được cập nhật bên ngoài Codex: đã có pr_24_10_TEST_GXW2.gxw + Print_Ladder_GXW2yv.pdf (157 trang) + DEVICE_MAP_V1_6.csv. Đã hash bộ mới, trích toàn PDF, xem ảnh p7/35/74/135, audit block ranges/DMOV. Bản gốc ngoài repo bị khóa khi hash; bản handoff hash được, chưa xác minh khớp CPU.
- CSV/PDF xác nhận D1400..1403 state/READY, D1480..1483 epoch/lease; staging D1200..1391, CRC D1500..1560, receipts D1600..1855 đều loại khỏi scratch. Không chọn khoảng hở. Còn thiếu full Device List/Cross Reference cho candidate, HMI/external writers, module Auto Refresh và xác nhận một D dành riêng. WRITE BLOCKED — EVIDENCE_MISSING, chưa PREPARED; không tạo writer/allowlist/frame1401.
- 5/5 communication mock/offline tests PASS; scratch-plan SCRATCH_NOT_APPROVED/allowlist=[]/frame=null tại .runtime/plc_communication_check/run-20261026T032738709313Z. Chỉ tài liệu/context/progress; không LIVE/network/DB, không sửa Vision/mailbox/GXW/parameters/Ladder hay commit. Hồ sơ mới do bên ngoài thêm không phải thay đổi Codex.
- Bàn giao: Documentation/V1_6_3_REAL_MC_WRITE_READBACK_PREPARATION.md, gồm bằng chứng/range audit, danh sách exports còn thiếu và lệnh offline. Bước tiếp: hoàn tất bằng chứng một D trước khi tạo utility DRY_RUN/approval/cô lập/phục hồi; không chạy lại READ.

## 2026-10-24 — Fast PLC communication A ready, B/C blocked

- Operator reports24OctGXW written/monitoring/manualservo working; newGXW/PDF/CSV not found in PLC_HANDOFF or known GxWork2 folder. Scratch UNAPPROVED, no numeric candidate/allowlist or1401frame invented. Fullmailbox BLOCKED pendingACK/epoch/lease/READY/cache/compile/isolation.
- Added raw MCBlockReadConfig to existing MitsubishiMCUDPReader (same0401transport, no secondclient) and scripts/plc_communication_check.py. DefaultDRY_RUN; explicit --live-read --confirm-read-only for operator ONLY: D400x2,D1100x16,D1400x4,D1480x4,0.5stimeout,stoponerror,rawresponse/endcode/words/RTTlogs. --scratch-plan offline returnsSCRATCH_NOT_APPROVED and restoration design; noLIVEWRITE.
-89focusedPASS/0FAIL, dryframes and scratchplan verified .runtime/plc_communication_check/run-20261024T065500541483Z and065500700107Z. Nohardware/servo/camera/PLCwrite/commit. Report Documentation/VISION_V1_6_FAST_COMMUNICATION_TEST.md. NextoperatorrunsreadonlyA,sendslogs; Bneedsnewfullcrossref/GOT/refreshapproval,Cremainsblocked. NoVision/H/ROI/mailboxschema changes.
## 2026-10-23 — V1.6.1 offline preflight + DATN master

- Added scripts/plc_integration_preflight.py reusing existing sender/MC codec/simulator and31mailbox negative tests. No LIVE flag; socket guard;33PASS/0FAIL/6LIVEBLOCKED. Golden101..104 exact;64/16words,CRC,3E1401/0401,allowlist/commit-last verified offline. Protocol/schema and production modules unchanged. Runtime .runtime/plc_integration_preflight/run-20261023T093816952244Z.102regressionPASS (99existing+3wrapper; nested test invocations not additional unique tests). Initial2wrapper errors were Windows TEMP permission; tests moved to workspace runtime and rerunPASS.
- Added REAL_PLC_TEST_READINESS.md; old handoff TEST→motion/epoch/CRC/COMMIT issues remain BLOCKER until new GXW exports/compile/GOT/fullmap/isolation proof. AUTO MOTION locked; LIVE sender not implemented, no hardware/network/commit.
- DATN Master23sections,30row Evidence Matrix,58file Source Index and documentation-only HANDOFF_PACKAGE/ZIP prepared under Documentation/DATN. Verified source/raw log counts319+319+320; V1.5.1CPU11.40/12.13FPS differs V1.5.2CPU11.60/13.50; no generic FPS acceptance. DigitalTwin source is DEFERRED placeholder, Gateway factories REAL still reject despite StandaloneBaslerLIVE. Dataset provenance/quality/sync/MACHINE/TCP/flyingpick pending. Operator LIVE500baseline and corrected PLC/encoder are reports, not new logs.
- Next: operator supplies new whole-program GXW Ladder/IL export+parameters/GOT/compile/simulation evidence; use preflight and readiness checklist before separate WRITE approval. DATN package must retain implemented/offline/hardware/operator/design/pending distinctions.
## 2026-10-23 — V1.6 real PLC integration offline review BLOCKED

- GXW supplied in PLC_HANDOFF and original GxWork2 path match SHA256 ddef4c389c11ae0a34bd2a1b293fd6506ec84a2e3a0d97e69a4696a1b4482570; Markdown copies match too. Binary OLE detected, no supported Ladder export/compiler interface available in session: GXW_LADDER_NOT_VERIFIED. No claim real networks verified. Handoff text connects M26→M200/Y81 and TEST D1010→D200→motion, clears PC COMMIT, echoes epoch/lease, status0 and no ACK CRC implementation. LADDER_NOT_DOWNLOAD_READY / full mailbox-GOT-staging audit PENDING.
- Existing sender remains DRY_RUN/SIMULATED only. Added ACK READY/status enum validation, IDLE echo stays UNKNOWN, durable accepted-count baseline/check before delivery; old journals without baseline remain blocked.99focusedPASS (31mailbox+32MC+21Axis4+15sync),4/4simulated101..104 DELIVERED;80word vectors identical prior. Runtime .runtime/v16_integration_review/run-20261023T052635048349Z and .runtime/result_handoff/SIMULATED-20261023T052709824989Z. No hardware/write/commit; Tracking/model/H/ROI/MC/GXW protected hashes unchanged.
- Report Documentation/VISION_V1_6_REAL_INTEGRATION_REVIEW.md; V1_6_PLC_PATCH_PACKAGE contains network-change plan, symbolic non-importable IL,80word audit. No scratch allocation or compiled CRC/PLC patch claimed. Next operator provides whole-program GX Ladder/IL export, parameters/refresh/cross-reference and GOT audit on COPY before approval; DATA TEST not live-ready, AUTO MOTION locked.
- Operator reports V1.5.3 LIVE200mm/min2blisters→3UID,500/1000mm/min4→4 and encoder fixed after correct download;500mm/min selected baseline. These are operator reports, not newly audited logs; multi-object remains conditional, no synchronization/quality/motion acceptance inferred.
## 2026-10-23 — V1.5.3 real multi-object PARTIAL

- New dual-20261023T040514505384Z-4301c38f verified: 320 BMP, 328 hashes, 19/19 MC responses; operator confirms conveyor RUN, but encoder delta -0.0471 mm conflicts with image movement. No inferred encoder sync/freshness. Two visually distinct blisters; second parent appears only at frame251, despite earlier visible object.
- Fresh same-YOLO before/after: full UID3→2, LOST6→4, expired1→0; simulated11FPS UID4→2 (112/320frames),12FPS3→2 (122/320). Fixed tiny nested parent creating duplicate UID, 2-observation noisy velocity, and strict confirmed recovery grace0.3s beyond nominal0.9s (IoU>=0.60/size guard); gate100px unchanged. Raw YOLO identical; no model/H/ROI/mailbox edits. A first UID stable in baseline too; exact operator LIVE1→2 not reproduced. Near/occlusion/exit/crossing-positive not covered; PARTIAL, not LIVE acceptance.
-255focusedPASS/0FAIL/0SKIP; three MP4 decoded320/320/112frames, JSONL/CSV histories and simulated age/drop diagnostics saved .runtime/vision_v153_multi_object/run-20261023T040901932067Z. Report Documentation/VISION_V1_5_3_MULTI_OBJECT.md. All machine/calibration/pick gates unchanged. Next: operator reviews replay, supplies identifiable2blister full entry/near/exit footage with actual LIVE ID-change log if recurring. No hardware/commit.
# 2026-10-22 — V1.5.2 stable Object UID

- Before: S1 bbox jitter creates wrong velocity/gate rejection and0.661s dropout exceeds0.6s expiry; S2 full/partial duplicates defer69frames. After: median temporal velocity, Standalone0.9s expiry, conservative confirmed-track parent hypothesis preserving both evidences; generic ambiguity/ROI/quality guards retained.
- Fresh638BMP inference matches baseline raw boxes. S1/S2 oneUID each; LOST7/3, expired0/0. Diagnostic crossing y650 gives0/1, no PLC result. Simulated11FPS cadence keeps oneUID each while explicitly dropping207/319frames. Existing latest-frame camera policy retained, telemetry exposed.
-247focusedPASS/0FAIL/0SKIP; broad initial Vision discovery8Backend-dependency import errors documented, proper focused env suites pass. Output .runtime/vision_v152_stable_tracking/run-20261022T105530035719Z; report VISION_V1_5_2_STABLE_TRACKING.md. Remaining: real multi-object close/occlusion/reentry evidence; next operator supplies identifiable2blister sequence. No hardware/model/H/ROI/PLC/mailbox changes, no commit.

# 2026-10-22 — V1.6 final mailbox/Ladder review

- Before: v1 had no counts/ROI/BOARD/MACHINE fields. After: v2 uses previously reserved words, preserves existing offsets; TEST-only invalid coordinate guards retained, count UNKNOWN explicit. Simulator has local isolation and full immutable queue snapshots; no actual Ladder/source project modified.
- New report `VISION_V1_6_FINAL_MAILBOX_LADDER.md`: all80words, exact101–104 vectors, operator evidence, range audit gaps, symbolic GX rungs. MAP_NOT_APPROVED / GOT_AUDIT_PENDING / LADDER_NOT_DOWNLOAD_READY. No fabricated COPY or allocated scratch addresses.
-108 PASS/0FAIL/0SKIP; offline4/4 DELIVERED and dry-run verified. Latest runtime SIMULATED-20261022T075817717728Z. Next: operator reviews COPY/map/GOT evidence before any separately approved download/live integration. No hardware, motion, commit.

# Tiến độ sửa — các đợt 1 và 2

## 2026-11-03 — Q2A atomic status instrumentation

- Lỗi đang đo: Q1 chứng minh `STATUS_PUBLICATION` 300–477 ms làm đầy queue8, nhưng stage cũ gộp global active status và session latest status.
- Trước: không biết serialize/write/flush/fsync/replace/retry nào chậm; 1523 publications không phân loại call site. Sau: hai path có metric/sub-stage/retry/WinError/identity/reason riêng, bounded trong RAM và persist trong timing artifacts; execution vẫn synchronous và crash-safe.
- Static audit: 1335 frame +187 PLC update +1 terminal giải thích đủ Q1 count; một writer duy nhất. Replace retry viết/fsync temp file lại với backoff là cơ chế có thể gây stall nhưng chưa được hardware Q2A chứng minh.
- Kiểm thử: focused ran17=16PASS/1 expected skip; combined ran32=31PASS/1skip; Vision preview18, realtime20, Vision Standalone24 PASS; source compile và diff check PASS. Một broad invocation sai discovery và Phase09F baseline drift không thuộc Q2A được ghi trong report.
- Chưa hoàn thành: hardware Q2A capture và Q2B optimization. Không đổi queue/policy/publication frequency/thread/fsync/atomic replace, không camera/PLC hardware, write/motion/dispatch hoặc commit.

## 2026-10-22 — V1.6 PC→PLC RESULT offline DATA TEST

- Before: read-only MC and blockedVisionhandoff. After: pureMCmailboxframe codecs reused in TESTsender/ACK/journal and in-memory Ladder model; no networkwriter or livecommand. PROPOSEDaddressranges only, hardwareallocation/conflicts unknown. SymbolicLadder/HMI design documented, noGXprojectmodified.
-4TESTcodes end-to-end4DELIVERED/accepted4; UNKNOWN/stale/duplicate/epochreset/incomplete/queue/network/permissionguard tests.104PASS/0FAIL/0SKIP, diffcheckPASS, outputSIMULATED-20261022T061910685926Z. Fullreport VISION_V1_6_RESULT_HANDOFF.md.
-Allmachine/calibration/sync/quality gates preserved; noPLCwrite/parameter/Ladder/map/Vision/modelchange, no commit. MissingGX/GOTcross-reference, actualmailboxapproval, CRC/epoch/retention/scanreview and gatedliveintegration remain required before hardwaretest.

## 2026-10-22 — V1.5.1 REAL replay/timebase

- Replayed638realframes through existing VisionSession/V1 profile/ROI/tracker/ledger, independentUIDs. S1fragmented3tracks, S2oneIDwithlost; allCALROIreject, noBOARD. Produced2MP4/JSONL/CSV/plots and hostarrivalproxy diagnostics, not capture sync. Sourcehashes/model/H/ROI verified unchanged.
- Before dualhostclockGetTickCount64 quantizedRTT; after optional perf_counter_ns injection in existing read_sample/live_frames and same-clock dualscheduler/markers/revision/rawns. Existing nondual defaults preserved; no transport/client/enginefork. Real sync rejects missing ROI/CPU/servo status. No duration/rate change.
-139focusedPASS/0FAIL/0SKIP, dryrunQPC100nsmetadataPASS, diffcheckPASS. No hardware/PLCwrite/motion/commit. Report VISION_V1_5_1_REAL_REPLAY_TIMEBASE.md; output run-20261022T054103274187Z. Highspeed notaccepted: CPU11–13FPSvs31.79, sourceclock/epoch/coherence/uncertainty/MACHINE pending. Next optionaloperator stationary10s jointtest for newtimebase, not dynamicaccuracy acceptance.

## 2026-10-22 — Dual real audit và R/S usability

- Audited both real sessions separately,638BMP/39valid MC responses, all hashes/CSV/JSONL match, both contain R/S in-window despite user describing post-COMPLETE keys. Moving blister visible, encoder deltas20.7526/22.1689mm. AcquisitionPASS/syncPARTIAL; host15.625msquantization prevents precise RTT interpretation; no source artifact edits.
- Before: one startup message/no immediate marker feedback. After: countdown, focus/noEnter guidance, durable marker ack, explicit end banner, result marker status and deadline guard. Kept existing acquisition/MC/window/polling/clock; no hardware/motion.
-134focusedPASS/0FAIL/0SKIP, diff-checkPASS; report VISION_V1_5_TWO_REAL_RECORDINGS.md and runtime audit-20261022. No recapture requested now; clarify marker relation to HMI, then review timing evidence. No commit/model/calibration/ROI/PLC changes.

## 2026-10-22 — V1.5 dual recording

- Before: separate captures and pure sync helper, no common recording session. After: scripts/dual_recorder.py coordinates existing live_frames and MC read_sample with shared session/host-clock metadata; distinct camera clock retained. No new transport/engine/GUI; tick_frequency_hz metadata added to live_frames.
- Bounded streaming BMP and encoder logs, existing camera/diagnostic ownership locks, default offline/two explicit LIVE flags, stop/error cleanup, human R/S annotations. 2Hz/max20/10s/0.5s retained; request starts stop at9.5s. Source validity/epoch/coherence and actual synchronization remain unknown. Same-UID motor delta helper only accepts qualified associations.
-132 focused tests PASS/0FAIL/0SKIP; real-path CLI dry-run exit0. No camera/PLC accessed, no Ladder/map/model/H/ROI/GUI edits, no commit. Full baseline/operator/evidence limits: Documentation/VISION_V1_5_DUAL_RECORDING.md. Next operator joint capture after baseline/safety review; high-speed and MACHINE/TCP not accepted.

## 2026-10-21 — Pr.21 newRUN + V1.5 offline synchronization

- NewofficialRUN11495320/20MCpass,+31.698mm,observed200.0513mm/min;19positiveintervals. PriorC−0.0469mm retainedhistorical. Pr.21revisionUSERconfirmed; source-time/coherence/limits/backupnotaccepted. Fullreport VISION_V1_5_OFFLINE_SYNC.md/artifacts run-20261021T115417559505Z.
- Before synchronizationdesignonly; after pureencoder_sync helper+12tests, reuseexistingObjectLedgeridentity/encoderresult. Simulatedclockinterpolation11mm; unrelatedrealBasler/encoder rejectedNO_CLOCK_MAPPING. Machine/belt/blister/pickremainblocked; noGUI/transport/parser/Ladder/map/model/calibrationchanges.
-95PASS/0FAIL/0SKIP (32MC+20Axis4+12sync+17tracking+14V1.4),nohardware. Nextbaselineparameterpackage then separatelyapprovedjointtimestampcapture. No commit.

## 2026-10-21 — Batch3realencoder sessions analyzed

- All3folders/12logs audited,60MCresponses valid,CSV/JSONL/rawdecode consistent. A/BdirectionPASS,+11.0637/−9.8133mm. C continuousmotion not verified:net−0.0469mm despite20/20MCpass. No arbitrarytolerance/reset explanation; no needrepeatA/B.
-52regressionPASS, runtimeanalysis/chart/sourcehashes saved run-20261021T112533735964Z. Report `AXIS4_BATCH_V15_PREPARATION.md` plus context updated; V1.5clock/UIDcontract design only, held before implementation/control. No production source/test or hardware changes/commit. Next:C-only correlatedHMI/status/source evidence.

## 2026-10-21 — P4.6 official encoder log audit / Phase A ready

- Verified110348session4files/20packets/counts/CSV/JSONL:COMPLETE20/20,endcode0,raw29360constant. RTTmedian3.643650/max8.983300ms,intervalstddev0.154519ms,no>1sgap. Stationary-valueLIVEreadPASS,notmotionPASS.105348unavailable;103428notused.
- Existing dynamic observer sufficient, no source changes.52PASS/0FAIL/0SKIP,dryrunPASS; only updated report/context/progress with evidence/hash and gated A/B/C protocol. No PLC/camera request,motion,map/Ladder/model/calibration/commit. Stop pending operatorPhaseA.

## 2026-10-21 — Axis4 dynamic observer preparation

- Follow-up checked operator-supplied103428folder: JSON/CSV1failed sample,WinError10054,no raw/endcode. Logged hashes; not20/20successfulsession. Pending correct105348files for independentRTT/jitter audit; no logs altered.

- Before stationary-only flag; after separate --mode dynamic/--confirm-dynamic-observation-safe in same runner. No transport duplication or motor code; fixedpair/limits preserved. Adds diagnostic-only rawdelta/direction, rejects missing/error/timegap/wrap; never certifies epoch/coherence.
-52PASS (32MC+10encoder+10diagnostic), dynamic dryrun verified; no hardware requests. USER successful stationary folder absent locally, stats remain reported pending files; no replacement by old READ_FAILED log. Report `AXIS4_DYNAMIC_OBSERVER.md`. Context updated; no Ladder/map/Vision/model/calibration edits/commit. Pending operator log and dynamic test.

## 2026-10-21 — Axis4 stationary read-only diagnostic command

- Trước parser offline chưa có runner log/timing. Thêm script fixedD400:D401 dùng MCreader/parser cũ, defaultdryrun;2cờ explicit cho operator LIVE,2Hz/max20/10s,timeout0.5s,dừng lỗi,lock,Ctrl+C cleanup,JSON/CSV. Không fake source freshness/epoch/atomicity; validityfalse.
-49PASS/0FAIL/0SKIP và dry-run thực; tests mock socket. Lỗi test tempfile ACL Windows đã tránh bằng unique runtime fixture directories. Mẫu JSON/CSV đánh dấu SIMULATED. Không đọc PLC thật, không sửa transport/parser/map/Ladder/Vision/artifact. Report `AXIS4_READONLY_DIAGNOSTIC.md`; chờ operator stationary logs, chưa nghiệm thuLIVE. Không commit.

## 2026-10-21 — 4.4.6 Axis4 MC audit / offline encoder contract

- Trước: shared MC0401 reader có int32/2words nhưng chưa có encoder contract/timing/epoch. Sau: thêm pure parser `gateway/plc/axis4_encoder.py` reuse response decoder, không thêm client/socket/polling. Host timestamps/RTT, proposed sequence consistency, reset/epoch/stale/error guards; camera UNSYNCHRONIZED, validity=false, machine_ready=false.
-32MC regression +10encoder tests =42PASS/0FAIL/0SKIP. Synthetic packet/clock/sequence; ba raw USER kiểm tra số học100.1067/129.6889mm, không LIVE read evidence.
- Manual builtin Ethernet không hỗ trợ0601/directMd.101; đề xuất CPU mirror symbolic TBD. Thiếu GX/Ladder/AutoRefresh/cross-reference, chưa chọn D hoặc đổi map. Report `AXIS4_MC_ENCODER_AUDIT.md` chứa evidence/manual, limitations, design và kế hoạch READ-ONLY tương lai cần duyệt. Không PLC/camera/motion, không Vision/model/calibration/artifact edits, không commit.

## 2026-10-21 — V1.4 Detection ROI + per-object contract offline

- Trước chỉ calibration ROI, vẫn track pixel ngoài vùng nhưng không có observation-window config/contract object evidence. Sau thêm detection_roi helper/config riêng +4biên trong Setup/files; center gate và bbox-visible flag, parent index giữ nguyên sau filter. Không nới polygon H, không đổi matching/association; projection ngoài guard không xuất. Bounds95/110/1210/958 là PROPOSED vì thiếu screenshot khung đỏ để đối chiếu.
- ObjectLedger cùng session: unique UID qua Reset/generation, event sequence/id, temporal raw evidence riêng từng track, duplicate/stale/clock guards, LOST/expiry/session-end invalidation; candidate vocabulary có5labels nhưng mọi final decision/result_code/encoder/deadline còn null, UNKNOWN/BLOCKED/NOT_SENT. Các state commit/handoff/ack chỉ là thiết kế reserved, không code routing/transport.
- 137PASS/0FAIL/0SKIP (14tests mới); V0/V1 thật60BMP, V1 one UID,37observation DETpass/CALreject khôngBOARD,16geometryPASS PROVISIONAL,7LOSTframes/5lost-events,61object events. Actual Tk full/simple/setup và60native overlays; multi-object/ROI exit/five-label proposals chỉ SIMULATED, không quality accuracy/hardware PASS.
- Report `VISION_V1_4_ROI_CLASSIFICATION_CONTRACT.md`, runtime `.runtime/vision_standalone/v14-review-20261021-01/` backups/hash, `final/` evidence cuối. Operator xác nhận V1.3.1 LIVE; V1.4 chỉ OFFLINE RUNNABLE, cần duyệt ROI/recipe/slot/mapping/temporal/UNKNOWN policy. Không camera/PLC/motion/encoder read/weights/calibration/Web/Device Map/Ladder/commit changes.

## 2026-10-20 — V1.3.1 pocket UI readability

- Trước: pocket tím nhạt1px thu nhỏ, label dài không nền, E/O/W khó đọc và panel nhiều track không có selection. Sau: palette class rõ + short label nền tối + viền ≥2px sau resize, legend; FULL chọn Track ID/counts đúng frame, SIMPLE tóm tắt cùng track. LOST/no track/Reset không giữ số cũ; V0 N/A, Counter zero buckets xử lý đúng.
- Chỉ3source presentation files: standalone, tracking_offline overlay, standalone_session hoãn vẽ pocket đến GUI. Không đổi association/quality/ROI/inference/worker ownership/model/guards. Setup/files, Reset và view switching giữ.
- 123PASS/0FAIL/0SKIP (11tests UI mới); replay V0/V1 thật60BMP mỗi model, actual Tk screenshots SIMPLE/FULL. Frame30real10ok/0empty/0wrong, 0/7/3 chỉ SIMULATED UI test. No camera/PLC/motion/commit. Rendering median worker1.78→1.54ms, preview35.69→1.29ms; không kết luận LIVE FPS từ benchmark này.
- Report `VISION_STANDALONE_V1_3_1.md`, evidence/backups `.runtime/vision_standalone/v131-review-20261020-01/`. Operator xác nhận V1.3 LIVE hoạt động; V1.3.1 UI offline PASS, LIVE readability/performance chờ operator reload và kiểm tra. Quality NOT_EVALUATED/calibration PROVISIONAL/flagsfalse giữ nguyên.

## 2026-10-20 — V1.3 support V0 + five-class parent/pocket model

- Trước: Start từ chối V1 vì guard V0; bridge/map/tracker/GUI đều giả định Blister. Nay detect exact V0/V1 profile, giữ raw class names/IDs; chỉ parent blister tracking, pocket ownership hình học full-bbox/unique parent; uncertain không đoán owner/quality. Không engine/camera owner/framework mới.
- Refactor shared bridge normalization giữ Web V0 filter, reuse P3/H/track gates; thêm pure profile/group helper, stopped-only background model inspect/metadata, worker model cleanup, GUI parent+pocket overlays/FULL counts, Reset/SIMPLE/Setup giữ. Default model từ env/Browse, không ép path V0.
- Baseline101testsPASS; final112PASS/0FAIL/0SKIP. Real V0 replay60BMP khớp semantic baseline; V1 real60BMP/1ID,7double-parent ambiguous frames gây5lost/0expired,530assigned+70ambiguous pocket observations. Không có pocket_empty/wrong trong chuỗi; không quality/accuracy acceptance. V1 CPU median70.52ms; LIVE model mới cần operator test.
- Evidence/backups/hash/GUI saved-real screenshots `.runtime/vision_standalone/v13-review-20261020-01/`, report `VISION_STANDALONE_V1_3.md`. Operator đã xác nhận V1.2 LIVE/Reset, nhưng task này không camera/PLC/motion/train/dataset/model/calibration change/commit. Tiếp theo V1 LIVE static test và BMP lỗi thật+recipe/quality mapping; chưa machine-ready.

## 2026-10-17 — PLC Axis4 encoder handoff: hồ sơ evidence offline

- Đọc Device Map/HW handoff/BOM, electrical/commissioning/wiring, draft Vision contract và PLCInterface; tìm cả ignored files nhưng chưa có GX Works2/Ladder/parameter export. Không tuyên bố review rung đã nạp. StartXY0080H là lịch sử cần xác minh; không dùng D100/D104 suy Axis4. Ghi rõ BOM QD77/Y cũ mâu thuẫn checkpoint QD75MH4.
- Thêm `PLC_AXIS4_ENCODER_EVIDENCE.md`: bảng nguồn/địa chỉ/TBD/type/unit/cycle, phân biệt actual/command/belt displacement, yêu cầu parameter và screenshot theo5bước; XYZ/HOME/limits/TCP/camera→pick còn thiếu. Đối chiếu manual QD75MH chính hãng chỉ để hiểu semantics, không cấp mapping runtime.
- Không sửa source/map/Ladder/parameter, không test máy/PLC/camera/motion/commit. Tests101PASS là lịch sử V1.2, không chạy lại khi chỉ sửa docs. Tiếp theo cần operator gửi I/O Assignment, module tree, Axis4 Basic/Detailed và bản project offline/revision; chưa mở PLC AUTO/read-only integration/flying pick.

## 2026-10-17 — V1.2 audit LIVE / Reset ID / handoff draft

- Trước: New54/Lost77/Expired53 nghi ngờ fragmentation, chưa biết operator đưa vỉ ra/vào; không có Reset UI/generation liên kết reset event. Nay đối chiếu1790frames thực:60lost do không qua gate,13no detection,4ambiguity. User xác nhận in/out nhiều lần; không kết luận tracker lỗi hay tăng timeout.108frames riêng9.5s giữ1ID/0lost/expiry, center range0.741×0.255px; chưa đủ60s. LIVE streaming có evidence, thay cho checkpoint0frame cũ.
- Chỉ thêm diagnostics trong tracker, không đổi matching/ROI/gates. Session thêm stopped-only reset/lifecycle lock/UUID generation/event persistence + timestamp tuổi host; GUI thêm nút chung SIMPLE/FULL, clear counters0000/table/packet, giữ Setup/files. Start mới dùng tracker rỗng/T00001, không giả Product_ID; histories cũ giữ nguyên. Reset đang running/stopping/error bị từ chối, disk-write failure không xóa state.
-101PASS/0FAIL/0SKIP, gồm5tests mới. Logged real detections replay1790+108+7532frames khớp old fields. Actual Tk synthetic/mock demo3tracks→Reset0000→Start T00001/new generation, view switching và history hashes PASS; không camera/network. Screenshots/logs/backup `.runtime/vision_standalone/v12-review-20261017T092310905932Z/`.
- Báo cáo/lệnh/operator steps `VISION_STANDALONE_V1_2.md`; draft `VISION_PLC_ENCODER_HANDOFF_DRAFT.md` chỉ schema/TBD, không nối PLC/encoder, không sửa map/backend/SCADA/model/P1 guards. Cập nhật context. Tiếp: operator static60s + Reset/Start/Stop/Exit thật; **V1.2 PENDING OPERATOR TEST**, không nghiệm thu machine. Không commit/tag/push.

## 2026-10-17 — V1.1 LIVE audit, sửa Stop khi đang chờ frame

- Trước: SDK timeout trong lúc operator Stop có thể bị báo ERROR; LIVE worker đặt RUNNING khi mới chuẩn bị mở nguồn. Regression mới tái hiện1error trước sửa. Nay: chỉ timeout khi Stop/Exit đang chờ mới hủy sạch; timeout thường vẫn lỗi rõ ràng500ms, disconnect/cleanup errors không bị che. LIVE giữ STARTING đến frame đầu đã qua inference. Sửa tối thiểu `vision/standalone_session.py`; GUI/launcher/P1–P4 không đổi.
- Thêm5tests vào `tests/test_vision_standalone.py`, gồm stop khi Retrieve/inference, restart không chồng owner, disconnect/model-error cleanup và cleanup-failure.96focused testsPASS/0FAIL/0SKIP, mock hardware. Không mở camera hoặc PLC; không screenshot LIVE mới. Operator live log có0frames, chưa đủ nghiệm thu hardware.
- Hướng dẫn exact PowerShell + static blister/Start/Stop/restart/Exit tại `Documentation/VISION_STANDALONE_V1_1_LIVE.md`; source backup/logs/hash ledger `.runtime/vision_standalone/v11-review-20261017T044029222097Z/`. BASLER LIVE PENDING OPERATOR TEST. Không engine/service mới, không Web transport/encoder/PLC/motion/model changes/commit/tag/push; giữ mọi sessions cũ.

## 2026-10-17 — Resume P4, Standalone V1 AI TEST chạy được

- Chốt P4 real sau gián đoạn:60BMP/hash/timestamp/BlockID,60MP4frames và746protected files kiểm tra lại. PASS một vỉ chuyển động thật,1track/0IDchange/14ROI PASS/46REJECT; không nghiệm thu multi-object/exit/encoder/metric/flying pick. User cho phép tiếp tục GUI trong cùng lượt.
- Trước: chỉ CLI replay. Nay thêm `run_vision.py`, `vision/standalone.py`, `vision/standalone_session.py`; một worker/model/camera owner, cùng lõi YOLO→P3→P4, SIMPLE/FULL đổi view không reset. Tk dùng dependency có sẵn; không service/DB/GUI demo khác. Khắc phục cấu hình chiếm quá nhiều chiều cao bằng Setup/files thu gọn và footer được dành chỗ. Không sửa P1–P4/Backend/SCADA/model/worker.
- Replay GUI thật60/60frames khớp từng detection/track/time/guard với P4, Start/Stop/Exit PASS. Screenshot HWND thật + report `.runtime/vision_standalone/verification/verify-20261016T175605923058Z/`; replay `sessions/run-20261016T175610623852Z/`. Capture31.79FPS/inference khoảng10FPS phân biệt rõ, không claim live realtime. Các lần thử screen-grab và automation chưa đạt được giữ nguyên, lần cuối passed=true.
-91testsPASS/0FAIL/0SKIP:72regression+8capture mock+11Standalone. Live adapter chỉ unit-tested, mở khi operator Start+confirm; kiểm tra serial/settings/timestamp và finally close. **LIVE HARDWARE NOT VERIFIED**. PROVISIONAL/NOT_EVALUATED/flagsfalse giữ nguyên; PLC LIVE khóa. Không truy cập camera/PLC/motion trong task; không commit/tag/push.
- Report/lệnh độc lập: `Documentation/VISION_STANDALONE_V1.md`. Dừng để operator kiểm tra GUI; bước sau cần duyệt LIVE thực/shared Web transport, chưa P5/P6/routing/encoder/quality classifier.

## 2026-10-16 — P4 real verification PASS cho một vỉ di chuyển

- Trước: chỉ simulation, chờ frame thật. Nay operator cung cấp60BMP Basler serial22452240;60hash/CSV/H hash và1280×960 khớp, capture ticks125MHz, span1.855940576s/FPS31.789810925, BlockID1–60 không gap. Replay bằng code hiện hữu, source/tests không đổi.
- Một detection mỗi frame, unique/new track1 (T00001),0IDchange/lost/expired; tâm bbox dịch410.737681px lên ảnh, source frames đối chiếu xác nhận chuyển động thật.14ROI PASS/46REJECT, track REJECT không BOARD; PROVISIONAL/NOT_EVALUATED/flagsfalse giữ nguyên. Chưa full-exit/expiry/multi-object/encoder; không giả frame trống hoặc tự nâng machine-ready.
- 72testsPASS/0FAIL/0SKIP;60overlayPNG+JSON/CSV+MP4 decode60frames dưới `.runtime/p4_tracking/real_verification/run-20261016T104803534323Z/`. Audit/displacement/statistics riêng `audit-20261016-01/`; report `Documentation/VISION_P4_REAL_VERIFICATION.md` có lệnh replay đã chạy và giới hạn noise/metric. Không mở camera/PLC/motion/GUI hoặc commit trong đợt P4 này; Standalone được user duyệt và triển khai ở entry2026-10-17 phía trên.

## 2026-10-16 — P4 REAL capture preparation, chờ operator

- Trước: capture script bên ngoài chỉ SPACE→PNG/no timestamps; tài liệu P4 có SDK snippet chưa thành CLI. Nay: `vision/capture_sequence.py` dùng lại flow đã mô tả, thu hữu hạn40–60BMP nguyên1280×960+hardware timestamps/host arrival/BlockID/setup/hash. Không GUI/engine mới; một camera owner theo serial, từ chối busy trước Open, không auto-reconfigure; timeout/Ctrl+C đóng camera, giữ incomplete evidence. Không sửa script ngoài hoặc P1–P4 core/artifacts.
- 8capture mock tests +16tracking regression =24PASS/0FAIL/0SKIP; --help PASS; chưa chạy RECORD/hardware hoặc simulation demo mới. Chưa có Basler sequence thật, không tracking real PASS/overlay thật mới. Báo cáo/lệnh operator trong phần cuối `Documentation/VISION_P4_TRACKING.md`; logs `.runtime/p4_capture_review/`. Bước tiếp: operator chạy RECORD60frames rồi gửi folder, trước khi replay YOLO→ROI→tracker. Calibration PROVISIONAL/quality NOT_EVALUATED/machine false giữ nguyên; không PLC/motion/model/Backend/SCADA/GUI/commit/tag/push.

## 2026-10-16 — P4 offline multi-object tracking; real data pending

- Trước: P3 xử lý độc lập từng ảnh, chưa có visual track identity/time/expiry. Nay: thêm tracker thuần dữ liệu và runner saved-sequence dùng lại P3/bridge/calibration/YOLO; không sửa P1–P3 hoặc engine/backend đang chạy. IDs chỉ trong session, không Product_ID; count là confirmed tracks, không production count. Association mơ hồ deferred; LOST/REJECT không xuất BOARD hiện tại, mọi machine/calibration flags vẫnfalse.
- Timestamp capture phải có clock/provenance, simulated time ghi rõ; không dùng inference time/mtime. Chưa có encoder contract/scaling/direction/clock đã xác minh. Không PLC/camera/motion/vacuum/conveyor commands, UI, routing hoặc model changes.
- Chưa tìm thấy chuỗi Basler vỉ thật. Đã chạy36frame synthetic,3track, mất detection2frame nối lại đúngID, expiry từngtrack một lần. Overlay/JSON/CSV `.runtime/p4_tracking/demo/run-20261016T094741017617Z/`; source/time đều SIMULATED, không real tracking PASS.16tracking+9P2/ROI+39calibration+8bridge=72PASS/0FAIL/0SKIP. Initial fixture numpy/tensor mismatch đã sửa ở phần mới, giữ log lỗi và kết quả rerun.
- Báo cáo/lệnh độc lập/hướng dẫn operator thu40BMP+camera timestamps (chưa chạy hardware): `Documentation/VISION_P4_TRACKING.md`. Còn thiếu20–60frame thật, review ID switch/count error/gate và encoder evidence; chưa triển khai Standalone/Web integration. P4 REAL TRACKING PENDING DATA. Bảo toàn artifacts, không commit/tag/push.

## 2026-10-16 — P3 ROI offline runnable demo PASS

- Tiếp tục sau gián đoạn: không phát hiện lỗi cần sửa source/tests; chạy lại56 tests (9 P2+ROI,39 calibration,8 bridge),0 FAIL/0 SKIP. Demo/overlay mới `run-20261016T091309870632Z` giữ nguyên kết quả;521 protected hashes và git diff --check PASS. Chỉ cập nhật bằng chứng trong report/context/progress, giữ mọi artifact cũ; P3 ROI OFFLINE DEMO — PASS, dừng trước commit/P4.
- Trước: P2 kiểm tra bbox trong ảnh và tâm trong ROI; chưa phân biệt toàn bbox vượt ROI/sát biên ảnh. Nay: tận dụng core.inside để kiểm tra4góc trong polygon lồi, thêm center/full-bbox/image bounds/clipping suspicion/ROI decision; không thay H, guard hay module calibration/bridge.
- BMP P2 thật vẫn center(614.454834,483.981995)px→BOARD(44.561504,26.438453)mm; toàn bbox trong ROI, không sát ảnh, ROI PASS. Calibration PROVISIONAL/quality NOT_EVALUATED/validity flags false; future PICK ROI chưa định nghĩa. Không coi không chạm biên là bằng chứng vật thể không bị cắt.
- 9/9 P2+ROI +39/39 calibration tests PASS; chưa có bộ ảnh cùng vỉ thật ở biên/cắt nên các ca đó là SIMULATED TEST CASE. Real demo/overlay kiểm tra; 521 protected files SHA unchanged, git diff --check PASS. Report `Documentation/VISION_P3_ROI.md`; output riêng `.runtime/p3_roi/`, không đè P1/P2. Chưa P4/tracking/PLC/motion/Backend/SCADA/V3/commit. Dừng sau demo.

## 2026-10-16 — Close P1 diagnostic, P2 offline YOLO → BOARD

- Trước: có YOLO/bridge và calibration riêng, chưa nối saved BMP detection sang BOARD; context chưa có số đo P1 mới. Nay: thêm `vision/offline_board_demo.py` dùng lại bridge trong RAM và calibration.predict, không sửa checkerboard/worker/model/Backend/SCADA.
- P1 sáu controls hash khớp, RMS0,6405849804/max0,8864869098mm, diagnostic threshold1e-6mm. Operator đóng PHYSICAL DIAGNOSTIC COMPLETE, không ACCEPTED cho máy.155mm được đính chính là khoảng cách lens→mặt đo; giữ hồ sơ gốc và backup7file+SHA manifest.
- BMP thật operator chỉ định: một Blister/conf0,6721848249; center(614,45483398;483,98199463)px→BOARD(44,56150421;26,43845291)mm. PROVISIONAL/quality NOT_EVALUATED/calibration_valid=false/machine_ready=false; chưa PICK/TCP.
- Kiểm chứng5/5 adapter +39/39 calibration tests PASS; demo CPU chạy lại ổn định; xem overlay1280×960; git diff --check PASS; hash protected inputs/source giữ nguyên. Report/command/backup: `Documentation/VISION_P2_OFFLINE_DEMO.md`. Chưa có tolerance nghiệm thu, validation trên mặt vỉ hay BOARD→MACHINE/TCP. Dừng sau demo; không mở thiết bị hoặc commit/tag/push.

## 2026-10-15 — Vision Gate P1: READY FOR PHYSICAL VALIDATION, NOT ACCEPTED

- Audit lại Direct H của A12-20-34: (640,480)→BOARD(43,25982345;27,68551317)mm giữ nguyên; H/schema/size/setup/ROI checks PASS. Bổ sung từ chối status thiếu/lạ, cờ validity mâu thuẫn và horizon qua ROI khi load. Không đổi H hoặc bắt dùng K chưa ổn định.
- Template physical-controls.csv vẫn sáu dòng trống; validation/ chưa có ảnh thật, tolerance chưa có. P1 NOT ACCEPTED, P2 chưa mở theo gate. Hold-out mean0,070566/RMS0,091467/max0,315889mm không phải independent physical error. Không tìm thấy LO_TRINH_VISION_4_4_2_DEN_4_4_8_BLISTER_AI.md trong repo; đối chiếu yêu cầu hiện tại, không tự nhận toàn lộ trình đã đạt.
- Thêm lệnh `python -B -m vision.calibration collect-controls`: ảnh lưu sẵn, zoom/cuộn/click pixel gốc, X/Y đo độc lập nhập tay; ghi CSV và measurement-record.json (hash calibration/image/CSV, dụng cụ/độ chia/uncertainty/frame/plane/setup/tolerance). Thiếu dữ liệu thì không điền0; không dự đoán H để điền measured. Không camera/PLC/backend. Output mới, không overwrite; lưu controls vẫn NOT_ACCEPTED.
- Validation core giữ guard validity cũ, bổ sung RMS_X/Y,max|X/Y|, residual từng vùng với vùng trống=null. Raw H có thể được kiểm tra sai số mà không cần K; CLIcalibration_valid vẫnfalse với lens=None. GateP1 cần review physical controls/tolerance/uncertainty, không bậtVALID bằng việc gắn K unstable.
- Hướng dẫn rõ giữ O/+X/+Y; nếu mất mốc cũ thì không nhận gốc bảng đã di chuyển là BOARD cũ: cần registration độc lập với>=3fiducial cũ đã biết hoặc revision plane mới (bảo toànH cũ), rồi>=6controls khác mốcfit/registration. Không cần chụp lại bộintrinsics chỉ để đo controls.
- Report `Documentation/VISION_GATE_P1.md`; source core/__main__ sửa tối thiểu, controls.py và tests/test_camera_calibration_p1.py mới. 39/39focused testsPASS,0skip; TkGUI smoke cửa sổẩn PASS (zoom100/200%,scroll,measured còntrống), chưa operator thử với controls thật. Evidence `reprint/output-p1-01/`; source calibration vẫnuncommitted, HEAD705ecff/indexempty. Không reset/revert/clean/commit/tag/push, không motion/YOLO/worker/Backend/SCADA/V3/tracking/routing/DigitalTwin.

## 2026-10-15 — PIXEL TO BOARD MM: READY FOR REVIEW, PROVISIONAL

- Yêu cầu hiện tại cho phép directH raw và hold-out bằng dữ liệu hiện có; không chặn bước thử bằng yêu cầu chụp thêm intrinsics. Giữ NEW16B/4A, ô6×7; không nguồn cũ/ảnhmàn hình.3 modelOpenCV (5coeff/fixk3/fixk2k3), cùng16B và21fit/model (full16+16LOO+4split), sourceCLI khôngđổi.
- Fixk3 candidate hợp lý hơn cho review: RMS0,675858 vs0,674548; maxdelta correctedA split6,196px vs17,734px. Fixk2k3 RMS0,675963/maxdelta7,633px. Focalstability chưa cải thiện: fixk3 LOOfx2029,59…2213,68;early8/late8fx1927,82/2283,73. KhôngchọnRMSthấpnhất, chưaVALIDoptics; radialbậccao nhạy dataset là bằngchứng, chưachốtphysicalrootcause.
- DirectH khôngkhửméo trên4A; ảnhchọn12-20-34 theo quality đãghi trướcholdout. Detector có thểđảo180° cùngpixel; canonical reindexgốc trongdưới-phải,+Xtrái,+Ylên, khôngtráo6/7/sửapixel. Hfinal135góc cho(640,480)→BOARD(43,25982345;27,68551317)mm. CLIpredict vẫnINVALID/calibration_valid=false/machine_ready=false, khônggantry.
- Splitprimaryfit68/held67 xen kẽ toànlưới:mean0,070566/RMS0,091467/max0,315889mm,bias(+0,007197;−0,000528)mm. RMSX/Y0,083710/0,036864. Maxindex75 gầnphảitrênảnh;4heldpoints sátbiên ngoài hulltrain vẫnđượcbáocáo. ComplementaryOOF135RMS0,092755. Tấtcảlàcornerhold-out từgeometrygrid, KHÔNGindependentphysicalvalidation.
- Evidenceignored `reprint/output-pixel-mm-01/`; dùng `planes/12-20-34-board-frame-plane.json`, `planes/prediction-640-480.json`, holdoutresidualCSV, modelcomparison vàpixel-to-board-reviewPNG. Root-level2planeattempts đượcđánh dấu supersededdoassertordering. Report `Documentation/CAM_CAL_PIXEL_TO_BOARD.md`, CSV6dòngtrống/hướngdẫnđo6controlsđộc lập; ưu tiênđo vàchốttolerance, khôngyêucầuthêmảnhintrinsicsđểlàmbướcnày. SettingsB/A vàframe/setup phảiđượcxácnhậntrướcsửdụngảnhkhác.
- 28/28focusedtestsPASS,0skip; source/tests khôngđổi. HEAD705ecff/indexempty; bảo toànartifactcũ, khôngcamera/PLC/motion/worker/backend/SCADA/V3/commit/tag/push. BOARDregistration/TCP/Z vàVALID vẫnchưađạt.

## 2026-10-15 — Reprint verified6×7: PROVISIONAL intrinsics, mapping INVALID

- Operator in lại A15×9/B9×5, xác nhận vạch50mm, outer96×70/60×42 và spans84×56/48×28mm. Ô chữ nhật6×7 là cố ý; CAM-CAL-04 geometry conflict thuộc bản cũ. NEW inputs22B/4A nguyên1280×960 được copy SHA-identical vào `.runtime/camera_calibration/reprint/intrinsics_B/` và `plane_A/`, tách `validation/`; không dùng ảnh cũ thu nhỏ/màn hình cho fit.
- B21/22 đủ45corners;12-24-40 thiếugrid. Fit all21 giữ riêng RMS0,923978px. Native blur/corner sensitivity loại5 ảnh khỏi quality candidate:12-23-15,12-23-27,12-23-45,12-24-10,12-24-13; không chọn theoRMS/sửađiểm. CLI hiện hữu fit16, đúngpitch6/7:Kfx2168,543600/fy2154,702786/cx585,835767/cy478,787218;d=[−0,1519438940,2,6355008688,0,0034516794,−0,0114026824,−27,5187336988],RMS0,674548px.
- K/d chưa ổn định:LOOfx2032,189…2218,024;nhómđầu8/cuối8fx1927,017/2281,779. Chênh corrected cùnggócA tối đa17,734px so main16 trong nhóm8; đây không phải accuracy độc lập. Pose candidate2,15…19,00°, coverageunion50,99%; cần thêm pose nghiêng rõ hai trục và ảnh nét ởbiên. Rotation90°audit giữ9×5/pitch6×7, không swaptrục.
- Operator xác nhận4A đúng cao độ; chưa trả lời tường minh settingsB/A giữ nguyên. K/d chưa phù hợp nên khôngH/validate/predict; previewundistortedPROVISIONAL chỉđểxem. Cần>=6controlsđộc lập, tolerance/uncertainty, BOARDorigin và sau này machine/TCP/Z. calibration_valid=false,machine_ready=false; chưaPLC/PICK.
- Đã chạy28/28focusedtestsPASS (0skip) trong lượt này; source/tests unchanged. Evidence/CLI argv/quality/selection/subset/preview/validationheader/hash ở `reprint/output-20261015-01/`; report `Documentation/CAM_CAL_REPRINT_20261015.md`. HEAD705ecff/indexempty, không source/YOLO/backend/SCADA/V3/device/commit/tag/push. Giữ mọi thay đổi/artifact cũ.

## 2026-10-14 — CAM-CAL-04: GEOMETRY_CONFLICT, chưa refit (UNCOMMITTED)

- Operator xác nhận outer A≈92×67mm/B≈58×40mm không gồm viền trắng; tiếp tục báo ô6×6 rồi sửa khoảng6×6,5mm. Các số chưa nhất quán: pitch6×6,5 đòi outer A96×65/B60×39mm. Không làm tròn6,5 thành7; không tự dùng lại6×7mm. Xác nhận span48×28/84×56 cũ bên dưới là lịch sử đang bị phép đo mới đặt lại vấn đề.
- Source/CLI đã hỗ trợ pitchX/Y riêng và phân số; không sửa source/tests. Grid/parser với A5,75×6,70 và B5,80×(40/6) PASS nhưng đây chỉ là phép tính điều kiện, chưa geometry thực đã nghiệm thu. 21 ảnhB và4 ảnhA khớp SHA; tái dùng được nếu đo đúng bản không đổi hình học từ lúc chụp. Không trộn ảnh màn hình.
- Không refit khi geometry mâu thuẫn, không K/d/RMS mới hoặc finalH. Baseline21 RMS1,800200px/K-d unstable giữ nguyên làm lịch sử, mapping INVALID cho PLC/PICK. Chưa kết luận cần in lại: cần đo qua nhiều ô, nhiều hàng/cột, dụng cụ/độ chia/độ phẳng; chỉ in lại nếu hình học/khả năng đo không đạt yêu cầu đã thống nhất. >=6 controls độc lập, tolerance và mặt chuẩnA vẫn thiếu.
- Báo cáo `Documentation/CAM_CAL_04.md`; evidence mới `output-cam-cal-04-geometry-01/geometry-review-v2.json`, form đo trống trong cùng thư mục ignored. Không chạy máy/PLC; không stage/commit/tag/push. 28/28 tests là checkpoint trước, không tuyên bố chạy lại trong đợt chỉ sửa tài liệu này.

## 2026-10-14 — CAM-CAL RECAPTURE B9×5 / A15×9: PROVISIONAL

- Trước:10 ảnh in cũ đã được fit theo quyết định mới, không tiếp tục chặn bằng quota15–25. K/RMS/subset/corner35/28tests và hình minh họa có tại `CAM_CAL_03_NUMERICAL_FIT.md`, output ignored `output-cam-cal-03-numerical-01/`; giữ nguyên. Source CLI min8 không cản10, không cần sửa. Old K unstable:fx324,8…1963,6px khi LOO.
- Sau:24 ảnhB mới9×5,4 ảnhA15×9 nguyên1280×960. Operator xác nhận spans48×28/84×56mm vàsetup giữ nguyên; metric6×7mm không suy từ print100%. CLI hỗ trợ sẵn9×5. Không mix pattern/ảnh màn hình.22 B detect;2 ảnh18-25-39/18-26-00 reject grid.18-26-33 blur + detector disagreement20,785px → reject quality. Giữ all22fit và final21fit riêng, không chỉnh góc.
- Candidate21 Kfx2376,013636/fy2373,261317/cx713,826653/cy549,493128; RMS1,800200px. Pose cải thiện nhưng distortion instability chưa đạt: cùngA corners chênh31,651px giữa subsets. Không homography/predict/validation thật; PROVISIONAL, mappingINVALID, PLC không được dùng. Nguyên nhân physical các ảnh lỗi chưa chốt; không ép RMS thấp bằng xóa điểm.
- Newreport `Documentation/CAM_CAL_RECAPTURE.md`, updateCAM_CAL_03/context/handoff; outputs `.runtime/camera_calibration/output-recapture-01/` gồm metadata/selection/K/per-image/subset/overlays/controls-header/checks. Hướng dẫn đo>=6 controls độc lập, approved tolerance, A plane/origin/height/uncertainty; cần kiểm tra ảnh blur/cục bộ/bảng phẳng/edge coverage.
- Tests28/28 PASS trong cùng lượt liên tục; source/tests không đổi sau chạy, không claim rerun. New9×5 rectangular geometry/CLI persistence/flags/AST PASS. Giữ artifacts từ lượt cũ, không sửaYOLO/model/backend/SCADA/source/tests, không thiết bị/motion/tracking/commit/tag/push. HEAD705ecff/index empty; preservation records lưu ở output.

## 2026-10-14 — CAM-CAL-03 continuation: mixed target geometry / NEEDS MORE EVIDENCE

- Trước:10 ảnh bảng in6×7mm; operator chỉ dẫn thêm11 BMP tại `.runtime/cam-cal-02/`. Sau kiểm tra:21 ảnh gốc1280×960,17 đủ135 góc/4 không detect đủ; không phải17 views có thể ghép chung geometry.
- Operator xác nhận **mẫu mới trên màn hình, ô4×4mm**, expected inner span56×32mm.42×65mm là kích thước ảnh hiển thị. Camera/lens/focus/ROI giữ nguyên; zoom xuyên bộ và uncertainty chưa xác nhận. Bảng in cũ vẫn6×7mm/span84×56. CLI hiện dùng chung một grid cho một fit nên không trộn hai nhóm hoặc đổi pitch theo rotation.
- Nhóm in10 và màn hình7 chưa đạt15–25 views; chưa chứng minh tilt hai trục. Giữ toàn bộ originals/copies; tạo nhóm copy11 màn hình trong ignored `intrinsics/screen_4mm/`, hashes khớp. Detection rejects có lý do không đủgrid135 ở cả hai detector; chưa xác định cause. Audit topology/coverage/perspective/blur/saturation/subpixel đã lưu; không thay corner/detector để giảm lỗi.
- Corner35: bằng chứng cũ dịch9,76–10,17px vẫn còn; màn hình khác mẫu không kiểm chứng đã sửa lỗi bảng in. Cause chưa chốt. Chưa fit K/d, chưa đánh giá subset stability, chưa có corrected plane/independent validation (plane/validation0file). Mapping INVALID; không tạo số đo/K/error giả.
- Cập nhật CAM_CAL_03/context/handoff; quality/order audit, contact sheet17 overlays, groups/status/baseline/preservation records dưới `output-cam-cal-03-followup-01/`. Source/tests giữ nguyên;28/28 là checkpoint trước. Bước tiếp: thêm8–10 ảnh màn hình4mm đạt với tilt trái/phải/trước/sau, kiểm tra zoom/span/phẳng, reference plane và >=6 controls/approved tolerances. Không thiết bị/PLC/camera/motion/backend/SCADA/worker/model/stage/commit/tag/push.

## 2026-10-14 — CAM-CAL-03 preflight (AWAITING REAL IMAGES)

- Giữ nguyên source/tests CAM-CAL-01/02; HEAD `705ecff`, index trống. Không tạo lại tool, không sửa detector hay ghi đè artifacts calibration cũ.
- Vấn đề: cần intrinsics/validation thật nhưng dataset ban đầu 15 ảnh cắt bảng chỉ 1 full grid. Dataset được thay đổi bên ngoài task; snapshot cuối có 10 BMP mới 14-42-02…14-43-18, **10/10 đủ135 góc**, nguyên1280×960. Copy nguyên byte vào ignored `.runtime/camera_calibration/intrinsics/`; plane/validation trống. Evidence current: `output-cam-cal-03/dataset-inventory-v3.json`.
- Còn thiếu >=5 ảnh tốt để đạt15–25 và tilt diversity/settings xác nhận, ảnh plane và >=6 independent controls/ảnh validation, approved tolerance. Dừng physical calibration, không fit K/d hoặc tạo corrected H/prediction giả. Mapping INVALID; RMS/max/bias độc lập null. Không tự dùng mức min8 của tool thay yêu cầu15–25.
- Điều tra góc35 ảnh cũ: window11/15 tinh chỉnh lệch ~9,76/10,17 px so với điểm lưu; chứng cứ nhạy định vị detector, chưa khẳng định ground truth. Crop/JSON saved; không thay điểm/refit để giảm max. Không biến kết quả refinement thành validation độc lập.
- Thêm `Documentation/CAM_CAL_03.md`, update context/handoff; lưu inventory/overlay/contact sheet/checklist trong ignored output. CLI help đã xác nhận tham số; 28/28 là kết quả phase trước, không chạy lại suite không đổi. Bước tiếp: operator bổ sung ảnh/controls/limits theo hướng dẫn rồi mới calibration offline. Không PLC, camera startup, motion, tracking execution, Sensor/Digital Twin, worker/model/backend/SCADA/DB hoặc commit.
- Bàn giao: SHA-256 157 tệp ngoài ba tài liệu cập nhật không đổi; source/tests/worker/model giữ nguyên. 10 bản copy ảnh khớp hash; đếm cuối intrinsics10/plane0/validation0. Git ignore/whitespace/diff PASS, index trống, HEAD `705ecff`.

## 2026-10-14 — CAM-CAL-02 REAL saved-image calibration (PROVISIONAL, READY FOR REVIEW)

- Trước: CLI CAM-CAL-01 chỉ có square-mm, sai mô hình nếu áp cho bảng 6×7 mm. Sau: mở rộng đúng module hiện có bằng cell-width-mm/cell-height-mm, cả hai bắt buộc khi dùng rectangular, không trộn square; lưu hai bước và span riêng. Giữ toàn bộ 24 tests cũ, thêm 4 tests rectangular (grid/H, invalid args, K recovery, CLI/persistence): **28/28 PASS**.
- Git prerequisite PASS: HEAD `705ecff`, S-V0.3 commit riêng; CAM-CAL-01 pending được giữ nguyên và mở rộng có giới hạn. Không stage/commit.
- Hai BMP trong Downloads đã đọc ở nguyên 1280×960, copy nguyên byte vào ignored `.runtime/cam-cal-02/input/`. 13-04-37 không có bảng → reject; 13-05-01 có 135 góc. Plane/predict chạy qua CLI hiện hữu. K/d chưa có; không chạy intrinsics từ một ảnh hoặc validate với controls bịa.
- Artifact A–F và lệnh/path/SHA tại `.runtime/cam-cal-02/`; báo cáo review `Documentation/CAM_CAL_02.md`. H raw→BOARD mm có expected span 84×56; gốc detector dưới-phải, +X trái/+Y lên. Fit RMS **0,111725 mm**, max **0,822872 mm** ở index 35; không loại điểm lệch. Independent RMS/max/bias **null**. Ví dụ (640,480)→(42,107188;28,068199) mm vẫn INVALID. JSON reload/transform persistence PASS; chưa kiểm chứng độ chính xác thực.
- Chưa đủ VALID: thiếu nhiều view intrinsics, physical frame/height/flatness và camera setup provenance, ít nhất 6 controls đo độc lập cùng frame/ảnh riêng, tolerance RMS/max; cần kiểm tra vùng góc 35. BOARD→gantry/TCP/Z chưa đo, không PICK. Bước tiếp: review rồi cung cấp ảnh/số đo bổ sung, chỉ xử lý offline. Không PLC/camera startup, worker/model/SCADA/DB, servo/vacuum, tracking execution, Sensor hoặc Digital Twin.
- Final AST/whitespace/diff PASS; SHA-256 152 tệp ngoài phạm vi (gồm worker/model) không đổi, BMP gốc/copy khớp hash. Artifacts Git ignored, index trống, HEAD `705ecff`.

## 2026-10-14 — S-V0.3 FINAL REVIEW / OPERATOR ACCEPTED

- Operator approved REAL Basler acA1300-30gm / YOLO26n integration, Overview annotated frames, Vision metadata and recovered continuous preview; accepts approximately 2–5 FPS. Historical pending operator notes below are superseded. DETECTED remains NOT_EVALUATED, never QUALITY_OK.
- Final regression: Vision 77 PASS; full Python 273 PASS / 0 FAIL / 0 ERROR, plus 24 separate calibration tests SKIP in backend venv; JS 92 PASS; external worker offline doubles 5/5 PASS; AST 96 S-V0.3 files (+4 pending calibration), JS syntax/pip/diff PASS.
- Scope-only commit message: `feat: integrate basler vision live preview into scada`. Preserve unrelated CAM-CAL-01 files and shared-doc changes outside index. No runtime edit, reset, camera/PLC access, DB migration, push or tag during this review.
- External worker backup and hashes verified; exact unified diff and replay instructions saved in `Documentation/VISION_V0_LIVE_PREVIEW.md`. No credentials/model/dataset/runtime files staged. FakePLC, SimulatedVision, production statistics and PLC Device Map unchanged.
- Next checkpoint CAM-CAL-01 only: reported 1280×960 / 15×9 inner corners / 6×7 mm cells require dimension orientation and real print-size confirmation; camera→gantry transform remains unverified. Digital Twin deferred to end of project.

## 2026-10-14 — CAM-CAL-01 offline camera calibration (READY FOR REVIEW, UNCOMMITTED)

- Vấn đề trước: YOLO V0 có pixel gốc nhưng chưa có công cụ đổi sang mm mặt phẳng camera; chưa có cơ sở chuyển tới PICK. Camera fixed, không eye-in-hand. S-V0.3 REAL hoạt động theo người dùng; tối ưu preview deferred, sensor deferred và Device Map frozen.
- Sau: thêm module calibration offline riêng, không nối worker/backend. Intrinsics từ nhiều ảnh; full-grid detection/overlay; khử méo trước homography; lưu metadata/version/source/setup/transform; kiểm tra control độc lập RMS/max/bias và ROI; predict BOARD mm kèm validity. Không mặc định kích thước bảng 100×75 thành kích thước ô, không gán tọa độ gantry/TCP hoặc PLC addresses.
- Git trước sửa: HEAD `af36758`, S-V0.3 15 modified + 8 untracked, index trống. Giữ nguyên 23 tệp đó ngoài việc thêm mục CAM-CAL vào context/progress; code/tài liệu calibration tệp mới riêng. Không stage/commit. Khi review commit sau cần tách shared-doc hunks, không `git add .`.
- Kiểm thử: **24/24 PASS** bằng external Vision Python 3.10 / OpenCV 5.0.0 / NumPy 2.2.6. Ảnh/points tổng hợp, temp files dưới `.runtime`; không camera/model/network/DB. Bao phủ actual saved-image CLI intrinsics và plane→validate→predict, độ méo/phối cảnh, error gates, partial/occluded/missing corners, original size/setup/source, ROI, stale geometry và chống overwrite. Test tìm ra khác biệt OpenCV 5 (iterative undistort overload) và detector cần fallback; đã sửa, test lại PASS.
- Không cài dependency; backend venv thiếu cv2 nên không lấy skipped tests làm PASS. Full backend/JS regression không chạy lại vì không sửa runtime tích hợp. OpenCV 4 branch chưa chạy. Không giả kết quả REAL từ fixture: calibration_valid false cho SIMULATION, machine_ready luôn false.
- Tài liệu mới `Documentation/CAM_CAL_01.md`, `VISION_PICK_HANDOFF.md`: cách đo/chụp bảng và chạy offline; công thức frame/encoder displacement, capture timestamp và clock synchronization, latency/slip/error budget, một vỉ/correlation thật, logical target handoff/expiry/ACK. Chưa triển khai tracking hay PLC handoff.
- Chưa hoàn thành ở phần cứng: board/image/control measurements, tolerance, lens/plane REAL validation, BOARD→MACHINE/TCP/Z, encoder scaling/time sync, slip, correlation/PLC AUTO. Bước tiếp: review; chốt S-V0.3 riêng; người dùng cung cấp ảnh gốc/số đo, thử calibration offline theo tài liệu. Dừng trước commit và mọi thao tác máy thật.
- Kiểm tra bàn giao cuối: 24/24 PASS; AST 4 Python files mới/whitespace/diff PASS. SHA-256 21 tệp S-V0.3 ngoài context/progress + worker/model (23 tệp) không đổi. Index vẫn trống và HEAD `af36758`; chưa commit.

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
## 2026-10-30 — Unified launcher + one-shot Mailbox V2 TEST gate

- Lỗi/thiếu trước: launcher chưa có kết quả validation cuối; official sender chỉ simulator và retry; Web chưa có trạng thái one real TEST; bằng chứng PLC hiện không cho live write.
- Sau sửa: launcher validation PASS. Thêm one-shot source1 TEST theo official codec, strict live D allowlist, commit-last, stable CRC ACK/full correlation, durable one-attempt ledger và no-resend UNCERTAIN behavior. Thêm authenticated Web status; ACK vẫn không phải Job DONE.
- Current PLC preflight: BLOCKED trước socket vì thiếu `PHASE30_REVC_PLC_LIVE_MONITOR_HANDOFF_20261030.zip` và specialist approval; RevC live NO-GO/GXSim NOT_RUN cộng các gate M896/State900/Reason310/epoch0/lease0/Battery1600 chưa clear. DRY_RUN write=false.
- Kiểm thử: 38 focused Python PASS, 97 dashboard PASS, py_compile/node syntax/diff check/launcher ValidateOnly PASS. Không hardware/write/motion/GX/model/ROI/tracker/commit.
- Chưa hoàn thành: real CPU ACK. Bước tiếp theo là nhận package+approval hash-bound từ PLC specialist; operator review rồi mới chạy đúng một lệnh LIVE trong report Phase09F.
## 2026-10-31 — One-click launcher and RevD binding

- Trước: PowerShell chỉ LOCAL, DB không auto-start, Vision UI còn cần thao tác Start, status ghi RUNNING sớm; Phase09F bind RevC và `WRITER_LOCK` chưa dùng.
- Sau: Python GUI chính thức điều khiển một PowerShell owner; LOCAL/REMOTE, current tunnel URL/origin security, exact existing PostgreSQL container, programmatic existing VisionSession BASLER LIVE, service matrix/DEGRADED, bounded backend restart và owned-only STOP. STOP không được mô tả là E-Stop.
- RevD audit ghi đúng 1488/1488 + GS02/06/07/08/16 Simulator PASS; không suy physical CPU MATCH. Phase09F bind exact RevD hash, physical approval gates và exclusive writer lock; launcher vẫn read-only.
- Chưa hoàn thành: operator hardware one-click run; Docker engine hiện DOWN trong Codex environment, nên full LOCAL/REMOTE services không start ở lượt này. Physical Mailbox TEST vẫn BLOCKED.
- Kiểm thử cuối: 52 focused Python PASS/1 expected skip, 21 Vision environment PASS, 97 dashboard PASS; LOCAL/REMOTE ValidateOnly, PowerShell/Python/JS syntax và diff check PASS.
- Chốt GUI: Close khi coordinator còn chạy sẽ chờ owned-only STOP hoàn tất; STOP nonzero/timeout được báo lỗi và không đóng GUI giả thành công. Rerun trực tiếp 10 launcher + 7 Mailbox gate tests PASS.

## 2026-11-02 — Critical one-click publisher/lifecycle recovery

- Trước: session `0bee6560-...` start backend/Vision rồi chết tại `File.Replace(temp,active,$null)` trên Windows PowerShell 5.1; cleanup dừng children nhưng state kẹt STARTING. Tái hiện độc lập: source/destination absolute, HResult `0x80131501`, backup path null bị coi empty/illegal. Vision stdout chỉ có startup line và bị coordinator cleanup; không có bằng chứng model crash.
- Sau: atomic publisher dùng full same-directory temp, flush-to-disk/close và `MoveFileEx` replace/write-through; retry hữu hạn Win32 5/32/33, structured failure log. `active.json` chỉ do coordinator ghi; STOP là session-bound request. Dead coordinator recovery phải giữ lifecycle lock và exact session. GUI fail-closed thành COORDINATOR_EXITED/STALE và xóa current UID/camera/PLC.
- Vision headless nhận session stop-file, log elapsed startup milestones, gọi existing `VisionSession.stop()` trước PID escalation. Health RUNNING bắt buộc fresh frame/inference progress, fresh PLC response progress, canonical RUNNING, backend và canonical Gateway hợp lệ. Stale không giữ STREAMING/CONNECTED/UID.
- Focused validation: 15 launcher tests +22 VisionSession mock tests PASS; PowerShell parser/Python compile/LOCAL+REMOTE ValidateOnly/atomic 100 updates+concurrent GUI reader PASS. Session lỗi đã recovery idempotent thành STOPPED/RECOVERED_AFTER_COORDINATOR_EXIT, active_owned_pids rỗng. Không camera/model inference/PLC write/motion/hardware start.
- Còn lại: operator hardware 60 giây START→STOP→START. RevD physical CPU MATCH, receiver READY, epoch/lease, isolation và Mailbox V2 LIVE ACK vẫn PENDING/BLOCKED.
## 2026-11-02 — One-click Vision GUI auto-live prepared

- Lỗi UX: LOCAL launcher khởi động headless bằng `python.exe`, nên Windows hiện console child trống dù Vision/camera vẫn chạy. Đây không phải bằng chứng lỗi model hoặc camera.
- Hành vi mới: LOCAL dùng `pythonw.exe` trong đúng Vision environment, mở `VisionApp` hiện hữu và auto-start BASLER LIVE trên chính `VisionSession`/canonical sink của cửa sổ. REMOTE giữ headless. Lệnh thủ công `run_vision.py` không cờ không đổi.
- Ownership/shutdown: vẫn giữ `vision_standalone/owner.lock`; không thêm viewer, camera reader hay inference engine. STOP theo session được GUI theo dõi; đóng GUI, callback GUI lỗi hoặc process thoát đều dừng session và để coordinator cleanup launcher-owned processes. Canonical `ERROR` làm coordinator fail ngay.
- Observability: launcher state có `vision_preview` riêng (`OPEN`, `HEADLESS`, `EXTERNAL_OWNER`, `STALE`, `STOPPED`); stdout/stderr vẫn redirect vào session logs. Không PLC WRITE, motion, model/ROI/calibration/tracker/Gateway contract change.
- Web audit: header SIMULATION/ENDED là machine collection/run lịch sử; REAL VISION là canonical live stream; Latest Recorded Product là record lịch sử. Không sửa DB/source hoặc đổi quality.
- Kiểm chứng offline: Python compile PASS; PowerShell LOCAL ValidateOnly PASS; 15 launcher tests PASS; 24 Vision-env mocked tests PASS. Không mở Basler/PLC và chưa xác nhận hardware GUI display. Bước tiếp theo duy nhất: operator chạy LOCAL START→STOP→START và đối chiếu GUI/Web cùng Object UID.
## 2026-11-02 — One-click Vision GUI hardware acceptance: NOT ACCEPTED

- Có một phiên sạch `3038980e-...` / Vision `run-20261102T041100329240Z`: GUI auto-live, 609 frames trong 81.752 s canonical history, 3 Vision UID = 3 canonical UID, 83/83 PLC polls hợp lệ, max success gap 1.016 s, không stale/error/write/motion; STOP operator cleanup thành công.
- START kế tiếp thực sự mở camera và xử lý 721 frames/94.240 s, nhưng canonical kết thúc `ERROR: SNAPSHOT_QUEUE_OVERFLOW_NEWEST_REJECTED`; coordinator cleanup với ERROR. Phiên sau xử lý 2524 frames/327.912 s rồi Basler báo incomplete grab/buffer/network performance; 6 PLC poll thất bại.
- Hai lần mới nhất 11:38–11:39 không phải acceptance: một lần `Khong tim thay dung mot camera theo serial`, lần cuối STOP sau khoảng 9.4 s với 0 frame. Canonical cuối ghi PLC DISCONNECTED, 5/5 vùng READ timeout và 0 valid response.
- Safety toàn bộ ba canonical session dài: không record nào có PLC write hoặc motion true. Active state cuối STOPPED/OPERATOR_STOP_REQUESTED, owned PID list rỗng; các PID coordinator/backend/Vision đã kiểm tra đều không còn sống.
- Có chênh PID giữa `Start-Process -PassThru` record và PID thật do Python tự in (ví dụ record3968, runtime12920). Stop-file đã đóng child trong các phiên quan sát, nhưng fallback escalation chưa chứng minh nhắm đúng interpreter child nếu nó treo.
- Kết luận: một clean cycle PASS nhưng checkpoint tổng thể FAIL; chưa commit. Sửa tối thiểu đề xuất: giữ lỗi gốc trong canonical/coordinator, xử lý queue overflow đúng policy không biến thành lỗi mơ hồ, và ghi identity của actual interpreter child/process group; sau đó chạy lại một START→>=60s→STOP→START→>=60s với PLC Ethernet fresh.
## 2026-11-02 — Phase Q1 canonical queue diagnostics

- Trước: overflow chỉ có code sticky; không biết queue wait/consumer stage/I/O, coordinator làm mất message và có thể đọc ERROR còn lại từ runtime trước.
- Sau: monotonic bounded timing cho Queue/Quality/Ledger/JPEG/Status/JSONL/Total, status gap, queue depth, current/slow stage và latest successful frame; final session giữ `timing_diagnostics.json` cùng structured overflow evidence.
- Launcher forward code/message và pin canonical runtime UUID mới, bỏ qua baseline document cũ; mismatch sau pin fail-closed. Policy capacity8/reject-newest/ERROR không đổi.
- Tests: Canonical7 PASS trong project env (preview test skip vì OpenCV ở Vision env); Launcher15 PASS; Vision24 PASS; Job39 PASS; Quality15 PASS; atomic focused rerun2 PASS. Một lượt atomic concurrent-reader trước rerun có 1 bounded-read miss; rerun tách PASS. Vision-env canonical import bị chặn do environment đó không có FastAPI, không phải runtime failure.
- Chưa xác định stage hardware thực sự chậm: old session không có timing. Operator cần một hardware run mới và trả canonical timing artifacts. Không PLC write/motion/hardware run/commit. PID-child cleanup giữ thành issue riêng.

## 2026-11-03 — Q2A hardware closeout; Q2B deferred

- Trước closeout: Q2A mới chỉ offline-validated; hardware publication stall/queue impact chưa biết. Hai lần START mới cần tách vì lần đầu operator quên bật PLC.
- START1 verified direct failure là Vision camera serial lookup, zero frame; không có MC artifact để xác minh PLC unreachable. Cleanup fail-closed. START2 chạy 511.095s launcher/497.557s live evidence: 3887 accepted, queue max1, overflow/reject/error/stale=0, operator STOP và toàn bộ PID ghi nhận đã dừng.
- PLC JSONL 498poll/2490 valid response/endcode0000, RTT avg/p95/max4.979/7.492/14.070ms, gap max1.022s; write/motion/dispatch luôn false. Readiness ZERO_EPOCH_LEASE vẫn là blocker riêng, không thay đổi durable RevD Sequence1 ledger.
- Global atomic4390 total avg/p95/max4.304/10.233/24.025ms; session4385 5.204/11.026/17.207ms. Tám WinError5 global retry một lần đều thành công, không slow atomic/publisher failure. Total consumer có một spike785.504ms nhưng queue0 và Vision producer cũng gap; root cause chưa xác minh, không đủ lý do sửa Q2B.
- Sau closeout: Q2A hardware và Canonical Basic Stability PASS trong cửa sổ test; Q2B NOT REQUIRED FOR CURRENT BASIC ACCEPTANCE. Không sửa runtime, không chạy lại tests đã PASS. Còn backlog PID mismatch/hung fallback, Phase09F broad helper drift, readiness zero. Báo cáo `Documentation/PHASE_Q2_CANONICAL_STABILITY_CLOSEOUT.md`.

## 2026-11-03 — Q3 Vision-to-Pick read-only foundation

- Trước: Canonical chỉ có UID/bbox center; provisional BOARD nằm trong ObjectLedger nhưng không có Pick Target contract/UI. Vision artifact REAL vẫn UNVALIDATED; không có Conveyor/MACHINE/TCP/encoder transform.
- Sau: một pure read-only builder phát provenance đầy đủ và fail-closed reason codes. Snapshot giữ calibration identity/status/size/frame; Canonical và Web hiển thị cùng target. Pixel bbox-center ghi rõ diagnostic; BOARD chỉ hiện khi validity thật; world/TCP/encoder null và mọi motion/write/dispatch flag false.
- Real stored Q2 audit:3852 confirmed nhưng0 board projection/0 calibration ROI pass. Example `.runtime/q3_pick_target/real-live-stored-preview.json` target invalid do calibration unvalidated, outside region và thiếu transforms/encoder.
- Tests:17 PickTarget+Canonical chạy=16PASS/1 expected skip; Vision env28 calibration+11 control guards+24 Standalone+7 PickTarget PASS; dashboard97 PASS direct. Initial py_compile hit existing tests/__pycache__ permission and Node test-runner spawn EPERM; source imports/unit tests/direct Node all pass.
- Chưa hoàn thành: resolve checkerboard geometry, stable intrinsics, plane at blister height, independent controls+tolerances, BOARD→MACHINE/TCP/Z registration, Axis4 capture sync/slip. Không hardware/PLC/model/ROI/tracker/queue-policy/GXW/commit. Report `Documentation/WEB_SCADA_Q3_PICK_COORDINATE_FOUNDATION.md`.
## 2026-11-03 — Q3B physical calibration forensic and recovery preparation

- Lỗi đang xử lý: direct raw-pixel homography fit rất nhỏ nhưng sáu physical controls có RMS0.640585/max0.886487 mm; chưa biết do geometry, distortion, fixture hay phép đo.
- Trước: bằng chứng nằm rời trong plane/measurement/validation JSON và không có lệnh tái tính hash-bound một lần; record 155 mm còn mâu thuẫn ý nghĩa.
- Sau: `scripts/q3b_calibration_forensics.py` tái tính sáu điểm, vùng ảnh, bias, affine/metadata hypotheses, detector replay và hashes; luôn forensic-only, candidate/validity/write/motion false. Report v2 cho thấy grid15×9/pitch6×7/interval đúng; root cause sub-mm vẫn NOT VERIFIED.
- Kiểm thử: Q3B3/3, calibration28/28, P1 guards11/11, Pick Target7/7 PASS bằng approved Vision Python. Không hardware, PLC packet, motion, model/ROI/tracker/Q2/ladder edits.
- Chưa hoàn thành: lens distortion/setup ROI chưa được ràng buộc; tolerance/error budget và measurement uncertainty phù hợp chưa có; chưa recapture hoặc tạo candidate. Bước tiếp theo duy nhất là operator chốt tolerance/error budget và đo lại pitch A/B trước bộ ảnh Q3B mới.
## 2026-11-03 — Q4 read-only conveyor shadow

- Trước: Canonical PLC poller không đọc D400; calibration UNVALIDATED làm Web không có demo BOARD; current encoder chưa gắn vào cùng canonical status.
- Sau: cùng poller read-only đọc D400–D401, Web có provisional BOARD riêng và conveyor shadow diagnostic. Không camera/tracker/MC codec/PLC owner thứ hai; current D400 không bị gọi là encoder-at-capture.
- Safety: calibration/world/TCP/target/shadow/motion/write/dispatch vẫn false hoặc null; stale/disconnect/reset/rollover fail-closed. Phase09D/Mailbox/Epoch/Lease/Sequence 1 không đổi.
- Validation: 54 Python focused PASS +1 SKIP, 11 dual-recorder PASS, 97 JS PASS; tổng162PASS/1SKIP, diff check PASS. Hardware Q4 chưa chạy.
- Còn thiếu: encoder latch+epoch, Camera↔PLC clock mapping/uncertainty, belt mm/count+sign, conveyor datum/transform, TCP/tool/pick point acceptance. Next: One-Click LOCAL read-only 60s và thu canonical artifacts.

## 2026-11-03 — Final Web SCADA demo baseline

- Lỗi xử lý: `Start-Process -PassThru` có thể ghi PID wrapper khác PID Python thực, khiến fallback cleanup không chứng minh đúng owner; terminal Vision error cũng có thể bị che bởi thông báo Canonical rỗng.
- Trước: launcher dùng record từ wrapper; graceful stop đã hoạt động nhưng hung-child fallback chưa có identity actual interpreter. Sau: `core/launcher_identity.py` và `scripts/launcher_process_ownership.ps1` tạo handshake token/session/executable, xác minh PID start time và ancestry bằng Toolhelp, theo dõi wrapper/actual riêng, stop graceful trước exact owned-tree fallback. Không kill theo tên/PID đơn thuần.
- Ba lỗi Phase09F broad drift nằm ở test helper cũ (`approval_package`, old hash constant, in-process lock assumption), không phải sender hiện tại. Tests đã đổi sang RevD project/main/trace, current approval fields và cross-process OS lock; 7/7 PASS.
- Validation: 63 focused Python PASS +1 skip, 24 approved Vision-env PASS, 97 Dashboard DOM PASS, LOCAL ValidateOnly PASS, compile/parser PASS. Monolithic project-env discover chạy 107 tests rồi dừng ở import `cv2`; calibration/Vision được tách sang approved Vision env.
- Readiness: Q4 read-only evidence map đúng zero epoch/lease→`NOT_READY_ZERO_EPOCH_LEASE`, zero ACK→`ALL_ZERO_UNVERIFIED`. Durable Sequence1 ledger lại là `UNCERTAIN_PLC_EPOCH_CHANGED`, trái với operator Physical PASS statement; không sửa/xóa/resend ledger. Cần specialist read-only reconciliation.
- Chưa hoàn thành: forced cleanup trên Vision hardware treo, hardware visual DOM sau source change và một START→>=60s→STOP→START acceptance. Full report/staging: `Documentation/WEB_SCADA_FINAL_DEMO_ACCEPTANCE.md`. Không Camera/PLC/write/motion/commit.

## 2026-11-03 — Milestone 2 integrated sorting foundation

- Blocker xử lý: PC chưa có versioned Motion Job/lifecycle tách receipt ACK khỏi EXECUTING/DONE; PLC AUTO Executor device/status contract chưa được bàn giao.
- Sau: `gateway/motion_job.py` tạo immutable DRY_RUN shadow, null/invalid cho field chưa có, SHA256 integrity và durable lifecycle ledger. Simulator chỉ nhận fixture SIMULATED_TEST; REAL source fail-closed `WAITING_FOR_PLC_EXECUTOR`.
- Canonical sử dụng contract mới để phát `gateway.motion_job` và lưu `motion_jobs.jsonl`/`motion_lifecycle.jsonl`; Dashboard thêm Job/lifecycle/ACK/execution/blocker read-only. Không writer/client/device address mới.
- Safety giữ nguyên: provisional calibration, unsynchronized encoder, proposed recipe, source2/write/motion/dispatch false; ACK không tạo DONE; timeout/epoch mismatch không tự resend.
- PLC cần trả versioned executor contract cho atomic identity, queue/readiness, EXECUTING/DONE/FAULT evidence, axis ownership và recovery. Chi tiết `Documentation/MILESTONE2_INTEGRATION_CONTRACT.md`.
- Validation: 142 Python PASS +1 expected OpenCV skip; 97 Dashboard DOM PASS; compile/diff check PASS. Initial package-style invocation có2 stale helper import errors và đã được rerun đúng tests import path. Không hardware/network test.

## 2026-11-03 — Urgent launcher Vision identity handshake hotfix

- Lỗi trước: session `5e4dec92-29fc-4a83-899a-bd4bfc715df1` launch đúng `yolo_basler_env\Scripts\pythonw.exe`, nhưng Windows venv redirector chạy actual child bằng base image `Python310\pythonw.exe`. Handshake v1 so hai binary path khác vai trò và từ chối hợp lệ; vòng chờ sau đó báo sai thành `VISION_IDENTITY_HANDSHAKE_TIMEOUT`.
- Hành vi sau: Vision identity v2 báo riêng `sys.executable`, `sys._base_executable`, `sys.prefix`, `sys.base_prefix` và loại environment. PowerShell xác minh exact approved launch path, exact venv prefix, exact base mapping từ `pyvenv.cfg`, process image, token/session, PID/creation time và ancestry. Redirector hợp lệ PASS; wrong venv/base/path, stale PID, token/session mismatch và foreign process REJECT.
- Error semantics: identity hiện diện nhưng sai trả `VISION_IDENTITY_REJECTED` ngay; wrapper/child thoát trước identity trả `VISION_CHILD_EXITED_BEFORE_IDENTITY`; không có identity khi wrapper còn sống mới là timeout. STOP/hung fallback chỉ kill exact owned process tree; test chứng minh stale/unowned process còn sống.
- Files: `core/launcher_identity.py`, `scripts/launcher_process_ownership.ps1`, `tests/test_launcher_process_ownership.py`, cùng context/progress này. Không đổi `START_BLISTER_SYSTEM.ps1` invocation vì nó đã dùng đúng executable; không đổi Vision/model/ROI/Camera/PLC/Gateway/Motion.
- Validation: ownership10 PASS. Launcher/Python GUI/atomic/canonical31 PASS +1 expected OpenCV skip. Standalone24 PASS bằng approved Vision env. Một invocation Standalone bằng project env ERROR do thiếu `cv2`, đúng ranh giới environment và không phải regression. Không chạy launcher/camera/PLC.
- Trạng thái: `FIXED OFFLINE`, `HARDWARE PASS PENDING`. Bước tiếp theo duy nhất là operator chạy LOCAL_REAL_READ_ONLY, xác nhận session chuyển qua handshake vào RUNNING rồi STOP; giữ PLC write/motion/dispatch false.

## 2026-11-03 — Final post-hotfix hardware signoff audit

- Audit read-only không tìm thấy session launcher hardware mới có identity v2. `active.json` và newest real system_launcher directory vẫn thuộc failure `5e4dec92-...`; identity v2 chỉ có trong offline ownership tests. Ba system_gui log mới nhất 0 byte là artifacts do tests tạo.
- Không sửa source. Không thể xác nhận post-hotfix actual/wrapper PID ancestry, Camera/YOLO/Canonical/PLC/Web, STOP cleanup hoặc restart từ artifact; tất cả giữ NOT VERIFIED.
- Q4 pre-hotfix evidence vẫn hợp lệ trong phạm vi cũ: launcher `00676249-...`, Canonical `08adbc43-...`, Vision `a854d0ad-...`, 1270frames,1056 valid MC responses, overflow0, STOPPED, safety flags false. Không nâng evidence cũ thành post-hotfix PASS.
- Mailbox Sequence1 ledger vẫn terminal `UNCERTAIN_PLC_EPOCH_CHANGED`, ACK invalid/unknown và no-auto-resend. Không replay hoặc sửa ledger.
- Tạo `Documentation/WEB_SCADA_DEMO_FINAL_SIGNOFF.md` với explicit staging inventory và evidence/non-Git split. Kết luận PARTIAL; cần capture post-hotfix START→STOP→START đầy đủ trước acceptance handoff/commit.

## 2026-11-04 — Vision Track ID fragmentation

- Lỗi trước: parent dropout 7–9 processed frames tại mép ảnh làm bbox height đổi 1.427×/1.679×/.664×; strict generic grace từ chối hoặc retention1.20s hết, tạo 7 ID và 7 invalid Candidate trong session thật. CAL ROI chỉ tương quan vị trí, không gây reset.
- Hành vi sau: confirmed track bị cắt cùng image edge được recovery tối đa1.35s chỉ khi có robust velocity, chuyển động đúng hướng, predicted distance<=60px, IoU>=.50, size ratio.5–2 và existing ambiguity/one-to-one gates PASS. Successful recovery có diagnostic evidence; mặc định tracker chung vẫn tắt, Standalone bật rõ cấu hình.
- Replay detection metadata 507 frames: 7→4 IDs, 6→3 expiries, ba bounded recoveries tại frames144/355/427; Candidate one-per-UID 7→4, dedup274, released0, PLC write/motion/dispatch false. Không gọi đây là physical accuracy vì thiếu saved images/ground truth.
- Tests: edge7 + tracking17 + V1.5.2 12 + V1.5.3 8 + V1.4 14 + model profiles11 + Standalone24 + pocket UI11 = Vision104 PASS trên approved Vision environment; Candidate12 + Gateway16 = 28 PASS project env; tổng132 PASS. Project env broad Vision discovery có expected dependency errors (`cv2`/PIL); targeted approved-env rerun sạch.
- Files: `vision/tracking.py`, `vision/standalone_session.py`, `tests/test_vision_edge_recovery.py`, report `Documentation/VISION_TRACK_ID_FRAGMENTATION_20261104.md`, context/progress. Chưa chạy Camera/PLC/Launcher; hardware validation read-only còn PENDING.

## 2026-11-04 — Final inspection quality decision

- Lỗi sửa: Quality Engine từng loại pocket evidence theo CAL ROI dù CAL ROI chỉ thuộc phép chiếu BOARD; live pocket counts theo frame cũng chưa được tách rõ khỏi kết quả cuối.
- Trước/sau: engine nay dùng Detection ROI + parent image clipping, lưu temporal slot evidence/rejection reason và commit một immutable final result theo gate/expiry/session end. Canonical/Web hiển thị live evidence và final result riêng.
- Decision Gate là cấu hình explicit, mặc định DISABLED vì chưa có geometry/direction đo thật. Không chọn production coordinate, không approve recipe, không mở write/motion/dispatch.
- Real replay 3650 frames/335 observations/5 UIDs: 5 final UNKNOWN,0 quality-valid,0 eligible. Partial T00005 giữ một UID; một tentative one-frame track không phát Candidate. Ground truth và accuracy vẫn NOT AVAILABLE/NOT MEASURED.
- Kiểm thử: core focused82 PASS/1 expected OpenCV skip; Vision tracking17 PASS; Dashboard97 PASS. Báo cáo `Documentation/VISION_FINAL_INSPECTION_DECISION.md`.
- Chưa hoàn thành: recipe approval, marked ground truth, measured gate geometry/direction, representative image persistence, calibration/timebase/TCP/motion executor acceptance.

## 2026-11-04 — Final inspection hardware readiness guards

- Audit thật:335 observations nhưng chỉ76 fully-visible và0 frame đủ10 slot/policy; draft slot layout không đăng ký tốt với pose của session5-vỉ. Partial UID có13 fully-visible/high-confidence parent frames.
- Trước/sau: partial parent trước đây bị buộc qua10 slot nguyên vỉ; nay có temporal parent evidence riêng. `pocket_wrong` trước ánh xạ cứng WRONG_MODEL; nay draft chỉ giữ evidence, production mapping cần explicit `WRONG_MODEL_OPERATOR_VALIDATED` semantics. Gate trước chỉ kiểm tra timestamp numeric; nay timing unknown/stale hoặc clock đổi không thể crossing.
- Gate proposal chỉ là band Y520..560, direction -Y. Exact coordinate/hysteresis/max-gap null, runtime disabled; metadata overlay/proposal nằm trong `.runtime/final_inspection_readiness/run-20261104T052153127213Z/`.
- Replay: official5 UNKNOWN, diagnostic4 UNKNOWN+1 BROKEN, quality-valid0/motion0/write0. Tests: core99 PASS/1 skip, Vision44 PASS, Dashboard97 PASS.
- Còn thiếu: operator gate review, new-pose slot registration, real UID ground truth, recipe/class semantics approval, exact-frame image persistence, calibration/encoder/TCP/PLC executor acceptance.

## 2026-11-04 — REAL 2×5 slot registration correction

- Lỗi trước: matcher dùng tâm slot cố định trong parent-local space; pose/perspective làm grid bị affine deformation. Trong 76 fully-visible frames có 44 frame đúng 10 detections nhưng fixed matcher khớp hoàn chỉnh 0. Exact inspection-frame images không được persist, nên chỉ dùng numerical diagnostics và ghi `IMAGE NOT AVAILABLE`.
- Sửa tối thiểu: `PARENT_LOCAL_AFFINE_2X5` chỉ nhận đúng 10 assigned pockets của một parent, topology hai hàng 5+5, determinant dương và residual ≤ tolerance 0.015 hiện hữu. Thiếu/thừa/ambiguous/low confidence vẫn fail-closed; partial parent vẫn được xét BROKEN độc lập. Old recipe giữ nguyên.
- Revision mới `blister_live_2x5_affine_proposed_20261104.json` vẫn PROPOSED và `pocket_wrong=EVIDENCE_ONLY`. Same-session replay: engine geometry 0→22, accepted 0→17; diagnostic 4 UNKNOWN+1 BROKEN → 2 OK+2 UNKNOWN+1 BROKEN; official vẫn 5 UNKNOWN, valid/motion/write đều 0/false.
- T3 còn 9/11 detections và ambiguity; T6 có geometry nhưng low pocket confidence/extra detections. Accuracy/false merge NOT VERIFIED vì chưa có ground truth/exact images. Gate Y540/band520..560 vẫn proposal, runtime DISABLED.
- Offline regression: project 101 PASS/1 expected skip; approved Vision env 44 PASS. Không mở hardware/PLC/Launcher, không dispatch/motion/write.

## 2026-11-04 — Track ID 500/1000 REAL video forensic

- Đã đọc screen video 1000: 1920×992,30.7555FPS,46.528s; frame/UID GUI khớp chắc chắn Vision run `112224...`. Video chứng minh5 vỉ,5 confirmed IDs/Candidates; T00005 là tentative continuation của partial T00004 do edge IoU .49052<.50, T00007 là one-frame nested false parent; cả hai không Candidate.
- Session ứng viên500 `111323...`:5 confirmed Candidates +2 tentative IDs. Strongest event T1→T2 có same-TOP geometry, distance36.48, IoU.62564 nhưng next sample1.352635s vượt retention1.35s chỉ2.635ms; physical sameness và speed label vẫn PARTIAL vì không có synchronized500 video.
- So sánh: product window58.98s vs37.12s, LOST18 vs12, dropout episodes11 vs5; slower residence hỗ trợ hypothesis nhiều cơ hội dropout nhưng cả hai vẫn7 allocated/5 confirmed IDs, nên “500 phân mảnh tổng nhiều hơn” chưa được chứng minh trên cặp này.
- CAL ROI/Direct H không reset/filter identity; Detection ROI rejection thực tế cao hơn ở1000. Edge recovery active và giảm deterministic replay từ8new/6confirmed xuống7/5 ở cả hai. Affine/Final Inspection downstream, không regression. Không sửa source/test/hardware; report `Documentation/VISION_TRACK_ID_500_1000_FORENSIC_20261104.md`.
## 2026-11-04 — Web SCADA / PLC AUTO Executor v3 MOCK integration

- Phát hiện numeric conflict: Quality/Mailbox dùng BROKEN3/WRONG_MODEL4 nhưng Executor v3 dùng WRONG3/BROKEN4. Thêm mapping canonical riêng; giữ nguyên Quality và Mailbox contracts. UNKNOWN, unapproved recipe và raw pocket_wrong đều blocked; Class1 là PASS_THROUGH/no pick.
- Motion Job shadow giữ full identity, executor route/build/revision và wire CRC `CONTRACT_PENDING`; lifecycle bổ sung HOLD, BLOCKED_NOT_READY, NEEDS_RECONCILIATION và explicit TEST events. Boot HOLD310 không resend/clear/DONE.
- Dashboard hiển thị read-only v3/build/state/HOLD/restart/queue/production/class-route; thiếu live v3 telemetry hiển thị UNAVAILABLE/BLOCKED. Không thêm control.
- Mock class2→BOX1 tạo8 hash-chain events trong `.runtime/auto_executor_v3_mock/run-20261104T132352173094Z`; Sequence1 không dùng, historical ledger không sửa, write/motion/dispatchfalse.
- Validation:94 Python PASS/1 expected OpenCV skip;97 Dashboard PASS. No Camera/PLC/Launcher/GX/commit. Report `Documentation/WEB_SCADA_PLC_AUTO_EXECUTOR_V3.md`.
- Chưa hoàn thành: approved v3 read map/wire CRC/atomic identity states, timeout units, hardware AUTO DONE, recipe/calibration/TCP/encoder acceptance. Next: PLC specialist bàn giao identity-bound v3 read/status contract và commissioning trace trước production integration.
## 2026-11-05 — Web SCADA → real PLC one-job preparation

- [x] Build 20261105 word-order decoder and wrong/stale/invalid build block.
- [x] Independent READ / WRITE_AUTHORIZED / MOTION_PERMITTED gates, default false.
- [x] Local Manager+CSRF one-job grant/revoke with machine identity and audit chain.
- [x] Existing launcher capability mode kept local-only; remote production denied.
- [x] Coherent read-only HOLD310 snapshot and durable EMPTY reconciliation checks.
- [x] ACK/State125 separated from PHYSICAL_DONE telemetry.
- [x] Focused offline tests PASS (11 authority/backend + 15 auth + 11 MC transport
  + 97 dashboard); syntax PASS.
- [ ] BLOCKED: PLC production source 2 receiver contract is not native-approved;
  current Ladder candidate explicitly accepts TEST/source 1 only.
- [ ] BLOCKED: no APPROVED real recipe, valid MACHINE/TCP calibration, eligible
  canonical Vision Job, or live readback proving Build 20261105.
- [ ] NOT RUN: PLC write, recovery M892/M897, Camera, Launcher, QD75/servo, live Job.

## 2026-11-05 — ONE_JOB launcher + Source2 offline fix

- Lỗi trước: GUI ONE_JOB không chuyển Machine ID; PowerShell fail trước session commit và để lại `active.json` READ_ONLY cũ. Sau sửa: GUI có Machine ID, chuyển đúng `-Mode/-MachineId/-EnableProductionAuthority`, persist start request và startup diagnostics.
- Lỗi trước: Mailbox encoder chỉ có TEST `(1,1)`. Sau sửa: pure production encoder `(2,2)` có 64 word/identity/epoch/lease/class/CRC/commit; transport LIVE vẫn từ chối.
- Authority bổ sung launcher-session, Web-session, exact Job và 10-minute expiry gates; stale/cross-session grant không thể authorize write.
- Test: 85 Python focused + 15 auth + 97 Dashboard PASS; syntax PASS. Không Camera/PLC/Launcher/hardware write/motion.
- Chưa hoàn thành: Online Compare/readback Source2, HOLD310 recovery evidence, APPROVED recipe, validated MACHINE/TCP target, synchronized encoder và eligible REAL_LIVE Job. Verdict BLOCKED.
## 2026-11-05 — Fix existing ONE_JOB Web binding and Source2 sender path

- Before: Dashboard header reused the old database collection (`SIMULATION/ENDED`) even while Canonical ONE_JOB was live; Executor Build shown by Web was configuration fallback; Source2 stopped at a pure encoder and had no existing-owner sender.
- After: Dashboard requires fresh launcher/runtime/vision session correlation before showing `REAL / CANONICAL LIVE`; recorded collection remains labeled separately. The same PLC poll owner can read coherent Executor/HOLD blocks and publish actual Build/state. Source2 now reaches one-shot sender via the existing writer owner/exchange, fresh authority callback, durable PREPARED evidence, exact full-frame readback and no resend.
- Safety: no live sender invocation, PLC write, recovery bit, motion, fake Job, calibration/recipe approval or validation bypass. Current hardware evidence remains BLOCKED: zero epoch/lease, no new-range readback, invalid Vision gates and unresolved durable Sequence 1.
- Verification: 120 focused Python PASS/1 SKIP; 99 Dashboard PASS; 28 Quality PASS; 18 Pick/Conveyor/Motion PASS; compile PASS. Session `aad9b646-...` later ended on Canonical queue overflow, tracked separately from this integration fix.

## 2026-11-05 — Canonical overflow fix and PLC bootstrap audit

- Fixed the proven ONE_JOB consumer bottleneck: bounded routine global/session status publication and preview-only backpressure. No second queue/owner, queue-size increase, silent snapshot drop, freshness bypass or safety relaxation.
- Validation: 100 focused PASS/1 expected OpenCV skip. Slow fsync accepted and processed 15/15 snapshots with overflow 0; explicit 2.5 s consumer stall still rejects newest and remains fail-closed.
- PLC audit found no SET/OUT owner for M899/M699 and no positive writer for D3195/D3196. New M1336 cannot bootstrap because it requires D3703 already active, but the first D3703 transition requires M640 from the M540 path.
- Status: `BLOCKED_PLC_BRIDGE_BOOTSTRAP`. No PLC source/GXW, ledger, hardware runtime, write or motion was changed. Next action is PLC-specialist correction and native verification of a production-only Source2 bootstrap plus approved timeout ownership.

## 2026-11-05 — Source2 Bridge bootstrap working-copy correction (partial)

- Before: production `M1336` required post-start `D3703/D3719` identity, creating a circular dependency on `M640`.
- Current offline working copy: Source2/active/AUTO/READY/IDLE/fault/positive-timeout gates replace that circular dependency; no `M899/M699`. Generator checks PASS with one bootstrap pulse and fail-closed negative cases.
- Still blocked: `M1336` does not stage `D210-D213`; downstream `M511` requires `D210>0`. Automatic approval review rejected this internal staging change pending explicit authorization due older no-direct-D210 constraints.
- `D3195/D3196` have no positive approved owner; first-scan zero remains fail-closed. Timer base, native GX import/rebuild/cross-reference and hardware deployment are NOT VERIFIED/NOT RUN.
## 2026-11-06 — Safe curated Git checkpoint (không sửa hành vi runtime)

- Mục tiêu: đóng gói development snapshot đủ để review Web SCADA, Vision và Gateway qua GitHub Private; không phải sửa lỗi runtime hay production release.
- Trước/sau: trước đây 11 tracked changes + 276 untracked chưa có checkpoint; sau tác vụ chỉ source/tests/scripts đã review và tài liệu trạng thái cốt lõi được đưa vào một local commit chọn lọc. Không sửa Python/JS/Ladder trong tác vụ G1; chỉ bổ sung `.gitignore` và ghi nhận context/progress.
- Kiểm chứng: preflight khớp audit; secret scan không thấy key/token/credential thật; 201 Python AST + 6 JSON + 6 JavaScript + 3 PowerShell syntax PASS; staged diff/secret/large-file review được thực hiện trước commit. Không chạy Camera, Gateway, PLC, Motion hoặc database-writing test.
- Loại trừ: video/model/dataset/runtime DB/backup, PLC GXW/PDF/ZIP/binary, DATN duplicated handoff, approval template chưa duyệt, source backup và tài liệu chưa chọn lọc. Không push/tag/configure remote/rewrite history.
- Chưa hoàn thành: publish GitHub Private vẫn do người dùng thực hiện; hardware/PLC/production acceptance và các blocker kỹ thuật trước đó không thay đổi.
