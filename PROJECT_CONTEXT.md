## 2026-10-30 — Status publisher + unified Web fix prepared

- Actual runtime `9b408636-...` evidence shows REAL_LIVE+PLC READ+Gateway remained active but fixed `active_status.json.tmp` replace hit WinError5; Windows concurrent-reader test reproduced same sharing failure. Exact external handle owner remains unknown.
- Added one locked authoritative AtomicJSONPublisher: unique same-dir temp, flush/fsync/close, bounded WinError5/32/33 retry, bounded reader retry, nontransient errors exposed, recovery without sticky runtime ERROR. No inference wait or ledger deletion.
- Canonical overlay now supplies immutable <=2FPS preview from same camera owner. Web canonical/Vision compatibility/Overview share REAL_LIVE camera/model/FPS/UID/detection; machine/servo stay UNKNOWN, history stays recorded, stale clears LIVE image. PLC remains exact Phase09D READ-only allowlist.
- 181 Python +46 Vision +96 JS PASS. Hardware 60s rerun after fix not performed by Codex: `OPERATOR_ACCEPTANCE_PENDING`. Report `Documentation/REAL_INTEGRATION_STATUS_FIX_ACCEPTANCE.md`; no PLC write/motion/GX/model/ROI/tracker/mailbox/commit.

## 2026-10-30 — Real Camera/PC/PLC/Web canonical integration prepared

- CanonicalRuntime giờ sở hữu đúng một `ReadOnlyPLCWorker` dùng lại Phase09E/Phase09D reader+allowlist; PLC thread tách inference, latest-slot/status writer duy nhất, 3s stale, disconnect clears values. `run_vision.py`/one VisionSession/camera lock không đổi.
- Status cùng runtime có runtime/vision/generation identity, camera model/class/confidence/quality, Candidate ledger, D200/D270/ACK/epoch/lease/RTT/read counts; atomic latest + per-session status/plc logs + integration summary. RevC new ranges vẫn mock/unverified.
- Real canonical PLC smoke runtime `72c8aee4-...`:2poll/10of10 valid/endcode0000; last RTT3.4296/4.7141/4.7426ms; all allowed words0; CONNECTED nhưng NOT_READY_ZERO_EPOCH_LEASE, ACK ALL_ZERO_UNVERIFIED; write/motionfalse.
- Regression114Python+46Vision+96JS PASS; diff check PASS. Basler LIVE/Web screenshot/disconnect-reconnect chưa operator run, nên combined status `OPERATOR_LIVE_ACCEPTANCE_PENDING`, không claim E2E PASS.
- Report/lệnh/evidence: `Documentation/REAL_CAMERA_PC_PLC_WEB_ACCEPTANCE.md`. Next duy nhất: operator chạy backend + approved run_vision command, chọn BASLER LIVE30s/one blister và gửi canonical run folder+screenshot. Physical AUTO vẫn gated; no GX/model/ROI/tracker/mailbox edit or commit.

## 2026-10-30 — Canonical run_vision integration + RevC mock contract

- Audit xác nhận `run_vision.py` chỉ launch `vision.standalone`; camera/model/tracker/UID nằm trong một `VisionSession`. Phase09E tạo session riêng nên giữ là diagnostic, không dùng như production pipeline thứ hai.
- Nối sink nonblocking sau durable `frames.jsonl`: queue8/reject-newest+ERROR; worker Observation→draft Quality diagnostic→one Candidate/UID→BlockedVisionGateway/hash ledger→atomic Web status. Backend ưu tiên canonical status, Phase09E chỉ fallback. PROPOSED recipe vẫn official UNKNOWN; queue0, no sender/write/motion.
- Thêm RevC mock decoder D3461..3466/D3472..3535/D3540..3603+D1470/D3184; luôn non-atomic/non-retained/not-terminal. Thêm SQLite mock terminal consumer: 64-word identity+CRC, double commit, generation/sequence, idempotent duplicate, gap/restart/durable local ACK; không PLC address/MC/ACK writer.
- RevC handoff 19/19 manifest hashes; PDF Ladder174p/Xref70p đọc trực tiếp; source ZIP15/15 tests PASS. GXW/native compile log/parameters/GOT writer list/GXSim still missing; production NO-GO.
- Replay stored REAL_LIVE 307frames/305obs/1UID→1Candidate/304dedup; Quality official UNKNOWN (diagnostic proposes OK), overflow0, PLC MOCK_ONLY, write/motionfalse. 112 Python integration +46 Vision +95 JS +15 RevC PASS. Report `Documentation/PC_PLC_REVC_INTERFACE_AUDIT.md`.
- Next: operator run backend + canonical `run_vision.py` REPLAY REAL and return `active_status.json`; physical AUTO remains gated. No PLC/camera hardware run, GXW/model/calibration edit, commit/tag/push.

## 2026-10-30 — Phase09E observability runnable; combined LIVE pending operator

- Audit: existing Vision V0 Web stream is old detection-only/no UID/PLC/Gateway; DB snapshot is not Phase30 MC telemetry; mc_udp is one-shot. Added one Phase09E process using existing VisionSession/camera lock, JobCandidateAdapter/LifecycleLedger and Phase09D allowlisted reader. PLC poll is one READ-only thread so timeout does not block camera. No Sender/MailboxWriter/dispatch/write/motion path.
- Added authenticated `/integration/status` and Vision-page panel for camera/FPS/latency/UID/quality, PLC/D200/epoch readiness, Gateway Candidate/queue. Atomic local snapshot has 3s freshness; missing/invalid/stale hides live values. Zero epoch/lease => NOT_READY_ZERO_EPOCH_LEASE; nonzero still UNVERIFIED. Recipe must remain PROPOSED; queue0/source2blocked/writefalse/motionfalse.
- New poller hardware smoke 2026-10-30 04:25:53Z: 5/5 replies from 192.168.0.10:5040, endcode0000; D200=0,D270=0,D1100..1115/D1480..1483/D3080..3082 all0; RTT4.6874..6.8985ms; CONNECTED but NOT_READY_ZERO_EPOCH_LEASE; no write.
- 305 stored REAL_LIVE observations =>1UID/1Candidate/dedup/queue0. 82 relevant Python +22 official handoff +94 JS PASS; syntax/diff PASS. Vision Python DRY_RUN PASS. Combined Basler+PLC+browser LIVE was not started by Codex and is PENDING operator command in `Documentation/PHASE09E_REAL_OBSERVABILITY.md`.
- Phase30 hashes unchanged; Online Compare NOT VERIFIED; reviewed bridge still only to M838..M841. Physical AUTO gated. Next action: operator run the 60s Phase09E command and return health_report/status_history.

## 2026-10-29 — Phase09D REAL PC→PLC MC READ PASS

- Phase30 GXW/Ladder/Xref hashes match `REVIEW_READ_FIRST.md`; Ladder pages165/167/169 and review confirm Direct AUTO D200/D210/D220, motion state D270, snapshot D3000, sequence D3080/81, counter D3082 and validation ending at M838–M841. No bridge to D210–D213/M510/M540 or identity-bound DONE channel was found.
- Added fixed-allowlist `scripts/phase09d_readonly_acceptance.py`, reusing `gateway/plc/mc_udp.py`. Default DRY_RUN; LIVE requires separate confirmation and sends exactly five one-shot `0401/0000` reads, no retry/write/candidate/camera/motion path.
- Hardware run `.runtime/phase09d_readonly_acceptance/run-20261029T132342541618Z`: 5/5 valid responses from `192.168.0.10:5040`, end code0000, D200=0, D270=0, D1100..1115 all0, D1480..1483 all0, D3080..3082 all0. RTT min/median/mean/max=0.9857/1.2137/1.62856/3.3439ms; no timeout/error; write=false.
- Post-read LAN: Ethernet2 Up1Gbps, PC192.168.0.20/24, direct route, PLC ARP present. No active Python sender/camera process; singleton writer/camera locks remain enforced by existing source. MC READ PASS does not prove running CPU revision, AUTO staging, ACK/DONE or motion readiness.
- Targeted regression 91/91 project + 22/22 official handoff = 113 PASS/0FAIL using repo venv. Initial broad run with system Python was invalid due missing deps and is not counted. Report `Documentation/PHASE09D_REAL_MC_READ_ACCEPTANCE.md`. Physical AUTO and all PLC writes remain blocked; next PLC action is GX Works2 online compare before an isolated source1 TEST WRITE review.

## 2026-10-29 — Product Recipe V1 draft ready for operator review

- Đo lại đúng LIVE UID `2885404e-...`:305/305 observations đều10 assigned pocket, layout cluster5+5; parent conf0.964918–0.968525, pocket conf0.964530–0.975088, max normalized slot radius0.007292. Đây là MEASURED trong một run tĩnh, không phải product/accuracy acceptance.
- Tạo PROPOSED recipe `vision/config/product_recipes/blister_live_2x5_draft_20261029.json`:10slot median centers; diagnostic proposals confidence0.96/tolerance0.015/3frames; product code null; calibration/ROI chưa accepted. Numbered preview và CSV `.runtime/product_recipe_v1/live-draft-20261029`.
- Thêm `vision/product_recipe.py` hard gate: version/provenance validate, draft/approved save mới không overwrite, production load cần APPROVED+operator record. Quality CLI thêm explicit `--diagnostic-draft`: chạy305/305accepted, diagnostic proposesOK/conf0.96453 nhưng official vẫn UNKNOWN/code0/validfalse/motionfalse; draft production load bị từ chối.
- Thêm REAL-only per-UID ground-truth contract/tool; synthetic/test source bị từ chối, occluded/ambiguous dùng EXCLUDE không ép label. Không tạo ground truth hoặc accuracy giả. 199relevant project+22handoff=221PASS. Report `Documentation/PRODUCT_RECIPE_V1_DRAFT.md`.
- Không PLC/camera/model/ROI/tracker/mailbox/GXW/motion/commit. Bước operator duy nhất: review preview+recipe, cung cấp product code và approval record chấp nhận/chỉnh count/layout/numbering/threshold/temporal/policy.

## 2026-10-29 — Quality Decision Engine offline validated; real data remains UNKNOWN

- Audit V1.4–V1.5.3 xác nhận đã có Object UID, parent/pocket ownership và temporal evidence nhưng recipe/count/registered slots/class mapping/temporal policy vẫn cố ý khóa. Không có approved product recipe; model metadata expected_pocketsnull/recipeTBD/mappingUNVERIFIED.
- Thêm `vision/quality_decision.py`, `scripts/quality_decisions.py`, Candidate quality view và Gateway quality ingest. Recipe v1 bắt buộc approved revision+normalized slots+count+confidence/tolerance+>=2frames; one-to-one slot matching; absence/occlusion không suy MISSING; blister_full không suy OK; ambiguity/conflict failclosed; one final result/UID.
- Chạy 1265 real frames/1116observations tạo đúng5QualityResult UID thật:5UNKNOWN/code0/validfalse vì recipe thiếu; LIVE305obs có3050 pocket_ok occurrences vẫn UNKNOWN. Artifacts `.runtime/quality_decision/final`; no ground truth, accuracy NOT_MEASURED.
- Gateway ghi QualityResult nhưng motion vẫn false/INELIGIBLE do MACHINE/TCP, encoder sync và V2 source2 chưa duyệt; không Mailbox/PLC/camera/GX/motion/model/calibration/ROI/tracker edits. 195project relevant+22handoff=217PASS. Report `Documentation/QUALITY_DECISION_ENGINE.md`.
- Bước operator duy nhất: cung cấp package recipe đã duyệt cho một product/model, gồm revision, expected count, normalized slot centers, thresholds/temporal/occlusion/conflict policy và Object-UID ground-truth sequences để đo confusion matrix trước acceptance. Không commit/tag/push.

## 2026-10-29 — Phase09B.3 verified; Phase09C offline Job Gateway runnable

- Phase09A handoff `Documentation/PLC_PHASE09_HANDOFF/20261029_bridge`: 12/12 SHA256 khớp; source legacy giữ nguyên; 22/22 handoff tests PASS. Candidate adapter09B.3 pin source hash, tạo5Candidate thật từ LIVE+3replay:1+1+1+2;1116observations/1265frames,1UID=1Candidate, same-UID dedup; REAL_LIVE/REAL_REPLAY giữ nguyên. Quality NOT_EVALUATED, MACHINE/encoder null, timing failclosed, motionfalse; V2 source2 BLOCKED.
- Thêm `gateway/job_gateway.py`, `scripts/phase09c_gateway.py`,16tests: hash-chain lifecycle JSONL, full identity riêng seq/epoch, PC bounded queue riêng receiver cache, OS single writer, restart recovery QUEUED/SENT-unknown, explicit same-sequence reconcile, no auto replay sau epoch reset. ACK chỉ MAILBOX_ACKED; bridge active/motion/job done UNKNOWN và API bị khóa.
- Offline artifacts `.runtime/phase09c/verified-cache4-final`:5real recorded/0queued;6TEST độc lập,4ACK+2pending do receiver cache4. `.runtime/phase09c/ten-test-receipts`:10/10TEST ACK với simulator capacity10 chỉ để test PC queue.141relevant tests PASS=119project+22handoff. Không camera/PLC/GX/hardware/motion/DB.
- PLC handoff mới chỉ có trong prompt: `pr_29_PhaseMAIN.gxw`, M306 OR M812→PLS M810, BMOV D1328→D3000 K64, DMOV D1332→D3080, INC D3082; file GXW/PDF/Xref chưa có dưới project nên chưa independently verify. Offset audit: D1332/33=sequence32, D3080/81 sequence shadow; D3000..3063 full TX snapshot; buffer1slot chưa queue/consume handshake. M812 diagnostic cấm production.
- Reports: `Documentation/PHASE09B_3_REAL_JOB_CANDIDATES.md`, `PHASE09B_3_SOURCE2_BRIDGE_REVIEW.md`, `PHASE09C_OFFLINE_JOB_GATEWAY.md`, `PHASE09C_PLC_BRIDGE_CONTRACT.md`. Physical AUTO locked; next single action: add exact PhaseMAIN GXW+matching PDF+Xref/Device List, send contract to PLC specialist. Không commit/tag/push.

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

# Blister AI System — Ngữ cảnh bàn giao

Cập nhật: 2026-10-24 (Asia/Saigon).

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
## 2026-10-22 — V1.5.2 stable tracking real replay

- Reused VisionSession on638 real BMP; rawYOLO detections identical V1.5.1, model/conf0.40/H/ROI unchanged. S1 UID3→1, LOST7→7, expired2→0; S2 UID1→1, LOST25→3, expired0;69 temporal full/partial duplicates resolved with evidence retained. Median8-observation velocity removes jitter, gate100px unchanged; Standalone expiry0.9s recovers measured0.661s dropout. Generic tracker default0.6s. No guarantee multi-object/occlusion identity.
- DiagnosticCrossing optional/GUI default disabled; offline proposal y650/up/hysteresis8px yieldsS1=0,S2=1(frame222,t6.98336964). Calibration/quality/machine/pick gates unchanged. Simulated11FPS latest cadence112processed/207skipped each session still1UID each; not LIVE acceptance. Existing SDK LatestImageOnly/one-preview-slot retained, skipped-block telemetry clarified.
-247focusedPASS (168Vision/calibration/sync/recorder +79MC/mailbox/Axis4), no hardware. Output .runtime/vision_v152_stable_tracking/run-20261022T105530035719Z includes2verified319frameMP4, comparison, perframecauseCSV, confidence audit and real histories. Initial broad discovery had8 missing Backend dependency imports in Visionenv; narrowed proper suites passed. Report Documentation/VISION_V1_5_2_STABLE_TRACKING.md. Next operator provides identifiable two-blister sequence for real false-merge/ID-switch evaluation. MailboxV1.6/MC/encoder/H/ROI protected hashes unchanged; no commit.

## 2026-10-22 — V1.6 mailbox v2 / Ladder review

- Operator reports Ethernet project Binary/IP192.168.0.10/online-change checked, FTP Use; CPU readback still missing. Four endpoints D1000/D1063/D1100/D1115 have zero direct references only. Full80word allocation NOT APPROVED; GX/GOT source absent locally, GOT_AUDIT_PENDING; no actual project COPY/download.
- Protocol v2 preserves existing offsets, consumes reserved46..59 for counts/geometry/status; unknown counts=65535, coordinates/validity remain blocked in TEST. Existing sender/simulator synchronized; local simulator isolation guard and copied queue snapshot tested. No LIVE transport, no device map/motion/Vision/encoder edits.
-108 focused PASS (32MC+21Axis4+15sync+26mailbox+14V1.4),4/4 TEST sequences101..104 DELIVERED. Latest artifacts .runtime/result_handoff/SIMULATED-20261022T075817717728Z; word-vectors include exact80word values/diffs. DRY_RUN verified. Report Documentation/VISION_V1_6_FINAL_MAILBOX_LADDER.md includes complete map, migration and symbolic rungs. LADDER_NOT_DOWNLOAD_READY: CRC routine, scratch allocation, retention/epoch and isolation need actual GX review. Next single operator action: review full map/Ladder on GX COPY with GOT audit package. No hardware/commit.

## 2026-10-22 — V1.6 RESULT mailbox offline runnable

- Added TEST-only mailbox contract/sender+journal+in-memory MC/Ladder simulator; existing mc_udp gets pure0401/1401 block codecs, reader/network unchanged. DRY_RUN default, SIMULATED execution only, LIVE mode/CLI absent. PROPOSED D1000..1063 / D1100..1115 are fixture ranges, NOT verified free or approved write map. GX/GOT cross-reference/AutoRefresh/actualAUTO still missing; D400/D30/D570 untouched.
- COMMIT word last after invalidation+63wordpayload, CRC/stable snapshots, seq/session/generation/UUIDjournal, epoch/PLClease, duplicate/stale/UNKNOWN/queue guards. DELIVERED only matchingacceptedACK; uncertainty/reset blocks newtransaction/replay. AlldataTEST; Vision quality/calibration/sync/machine/pick gates unchanged. No actual Ladder/sourceproject or livewriter created.
-104focusedPASS (32MC+21Axis4+15sync+22mailbox+14V1.4), actualOFFLINEdemo4/4DELIVERED, acceptedTESTcount4, output .runtime/result_handoff/SIMULATED-20261022T061910685926Z. Report Documentation/VISION_V1_6_RESULT_HANDOFF.md includes layout/symbolicLadder/HMI/reviewconditions. NoPLC/camera/motion/commit. Nextoperator suppliesGX/GOTcross-reference and approves mailbox/layout before separate liveintegration/download/write approval.

## 2026-10-22 — V1.5.1 real replay + high-res clock

- Existing VisionSession/V1 model CPU replay638/638realBMP, independentS1/S2UID. S1 has3tracks/7lost/2expired; frame187distance106.377>100gate, latergap>expiry. S2oneUID/25lost/noexpiry;69frames defer overlappingfull/partial parents. All177/207eligible bbox CALROIreject, noBOARD; rawqualityNOT_EVALUATED/objectUNKNOWN. No tracker/model/H/ROI changes.
- Host-arrival diagnostic proxies only: PearsonY/encoder−0.9945/−0.9881; no capture mapping/slip/MACHINE claim. Inference11.40/12.13FPS (warm13.11/12.22)<31.79sourceFPS. Output .runtime/vision_v151_real_replay/run-20261022T054103274187Z includes2verified319frameMP4, fullframe/object timelines/CSV/plots/uncertainty and hash preservation.
- Future dual recordings use perf_counter_ns/QPC revisionhost-perf-counter-ns/v1.5.1 via optional clock injection in existing MCread_sample/live_frames; recorder scheduler/markers same clock. Defaults outside dual recorder unchanged. Actual runtime resolution100ns vs legacy15.625ms, not syncaccuracy. Real sync helper adds failclosed ROI/CPU/servo status evidence.139focusedPASS, dryrunPASS; no hardware/commit. Report Documentation/VISION_V1_5_1_REAL_REPLAY_TIMEBASE.md. Next optional operator stationary10s joint capture verifies newclock only; timestamps oldlogs unchanged, physicalsyncBLOCKED.

## 2026-10-22 — Hai dual session thật audited / R/S UX

- Sessions051637-27771d89 và051834-2c0fa546:319BMP mỗi phiên, BlockID1..319, camera31.789811FPS/10.00320516s; MC19/19 và20/20endcode0, delta+20.7526/+22.1689mm. All files/hash/CSV/JSONL/MC decoded/source metadata verified, originals unchanged. Vỉ hiện rõ và chuyển động trong contact sheets. Acquisition PASS, synchronization PARTIAL.
- Cả hai log CÓ R/S (S1+3.719/+9.531s; S2+4.922/+8.828s), khác mô tả chỉ nhấn sau COMPLETE. Không giả định marker là thời điểm HMI; R trễ so với encoder tăng. Host GetTickCount64 resolution15.625ms làm RTT0/16ms, intervalS2min484ms; chưa đủ timingprecision/sourceclock/epoch/coherence. UNSYNCHRONIZED, flagsfalse.
- Minimal recorder UX countdown/ack/end banner + missing-marker status; no duration/rate/clock change.134 focusedPASS, diff-checkPASS, no hardware/commit. Report Documentation/VISION_V1_5_TWO_REAL_RECORDINGS.md, artifacts .runtime/dual_recording/audit-20261022. No recapture needed now; operator only clarify R/S versus HMI (UNKNOWN allowed). Future high-resolution common timebase needs separate reviewed change; not claim syncPASS.

## 2026-10-22 — V1.5 dual recorder offline ready

- Added scripts/dual_recorder.py, reusing existing Basler live_frames/Standalone OS owner lock and MC diagnostic reader/parser/lock. Default dry run; explicit operator flags only for real acquisition. One session, camera ticks + host arrivals, D400/401 timing, original BMP/hash/CSV/JSONL; bounded 10s/2Hz/max20 requests/0.5s timeout, no motor control. Normal budget yields about19 samples. R/S are human annotations, not PLC actions.
- live_frames only adds tick_frequency_hz metadata. encoder_sync adds guarded same-UID motor delta; no belt/blister/pick inference. Real records remain UNSYNCHRONIZED/null encoder_at_capture, source age/epoch/coherence unknown, machine/calibration false. No GUI/model/ROI/H/Ladder/map changes.
- 132 focused PASS/0FAIL/0SKIP incl7 simulated recorder tests and2 additional sync tests; real-input dry-run CLI PASS. No hardware opened. Report/operator command: Documentation/VISION_V1_5_DUAL_RECORDING.md. Baseline Pr.21/readback/Pr.12–15 evidence still required; next operator runs joint10s session only when safe and sends entire folder. No commit/tag/push.

## 2026-10-21 — Pr.21=1 new RUN verified / V1.5 offline helper

- USER changedAxis4Pr.21 from0to1. New Run_conveyor_auto session114953-54ad294e4logs consistent/redecoded20/20MCpass,raw675983→992963,67.5983→99.2963mm,delta+31.698mm/9.5069609s,19positiveintervals,observedspeed200.0513mmmin. RTTmedian3.4642/max8.814ms; no gaps/errors. ContinuouspositionupdatingPASS,notaccuracy/highspeedacceptance. Old Conveyor_run_auto source folder now absent; compare from preserved priorauditJSON−0.0469mm,notnewdata.
- OfficialQD75MHmanual Pr.21 affectsMd.20 and Md.101dependscurrentfeed; limit/switchmode implications need reviewedbaseline. Backup/revision/activeparametercompare stillmissing. Report `Documentation/VISION_V1_5_OFFLINE_SYNC.md`; runtime batchrun-20261021T115417559505Z charts/stats/hash/simexample/realrejection.
- Added pure vision/encoder_sync.py+12tests: normalizedexistingencoderrows preserveunknown, associationwithObjectLedgerUID/capture requires explicitclockmap/epoch/coherence/age/gap/uncertainty; noI/O/noGUI/noenginefork. SimulatedinterpolationPASS; realindependentsessionsUNSYNCHRONIZED.95focusedPASS/0FAIL/0SKIP. Allmachine/handofffalse, noqualitymappingchange. Next operatorprovidesAxis4backup/export/readbackbaseline before separatejointclockcaptureapproval; nohardware/PLCwrite/commit.

## 2026-10-21 — Axis4 A/B/C batch audit / V1.5 draft

- Found3officialsessions/12files: JOG+111645-a151ef60,JOG−111828-13a212c8,Conveyor_run_auto111930-1f7969f5 (actual underscore folder).60/60MCresponsePASS,JSON/CSV/JSONL/decodedpackets match; sourcehashes unchanged. A+11.0637mm/B−9.8133mm directionPASS with static plateaus; central slopes+3.3341/−3.3314mm/s diagnostic. C−0.0469mm,small alternating variations,no continuousmotion evidence: C pending,notMCfailure. Do not rerunA/B.
- Artifacts `.runtime/axis4_encoder/batch_verification/run-20261021T112533735964Z/` analysisJSON+position/speedPNG/SVG+report.52focusedPASS/0FAIL/0SKIP; no production source/test changes, no hardware/commit. Report `Documentation/AXIS4_BATCH_V15_PREPARATION.md` contains exactstats/clockidentities and V1.5 association contract/design only; implementation held pendingC. USER qualityrules BROKEN=blister_partial/WRONG_MODEL=pocket_wrong retained as business intent; actualObjectLedger stillUNKNOWN/BLOCKED,notimplementedfinalmapping. Next single operator action: C-only observation with synchronizedHMI RUN/STOP/setpoint/status/Md101/D400 evidence and logs; do not infer cause or changeLadder.

## 2026-10-21 — P4.6 official110348log verified / Forward ready

- Actual `.runtime/axis4_encoder/read-20261021T110348757102Z-8b2417cd` fourfiles consistent,20/20COMPLETE/endcode0000,raw29360constant=2.936mm. Reparsed all packets; CSV/JSONL match. RTTmedian3.643650/max8.983300ms; intervalmean500.313474ms/stddev0.154519ms,no gap>1s. LIVE read stationary-value PASS; no observedmotion despite dynamicmode. Previous105348folder still absent; never substitute103428failedsession.
- No source edits needed.52regressionPASS/0FAIL/0SKIP,dynamicdryrunPASS. Report update `Documentation/AXIS4_DYNAMIC_OBSERVER.md` with hashes/A2sstatic→3sJOG+→stop/Breverseafterreview/C200mmminafterapproval. Operator controls motor; no Codexhardware. PendingPhaseAlogs; noVision/Ladder/map/model/calibration/commit changes.

## 2026-10-21 — Axis4 dynamic observer offline prepared

- Follow-up operator points to read-20261021T103428919236Z-dc4b57f7: actual JSON/CSV1sample READ_FAILED/SOCKET_ERROR WinError10054,raw/endcode null,RTT3.264ms. Cannot verify20/20 success from this folder; exact105348session still required. Logs untouched, hashes in dynamic report.

- USER reports stationary session read-20261021T105348644940Z-5943861a20/20endcode0,raw43755–43756,RTT2.612/3.313median/3.370mean/4.652maxms. Folder absent locally; requested path/copy. NOT independently recomputed; do not substitute older failed session.
- Existing diagnostic adds separate dynamic mode/safety confirmation; same D400pair/2Hz/20samples/10s/0.5stimeout/cleanup. Arithmetic delta+observed direction explicitly unvalidated, epoch/source freshness unknown; no change to guarded encoder parser or Vision.52focused PASS/0FAIL/0SKIP and dynamic dryrun; noPLC/camera/motion/commit. Report `Documentation/AXIS4_DYNAMIC_OBSERVER.md` includes operator command, consistency audit and future clock/stream design. Next operator supplies correct stationary logs and separately runs approved JOG observation; Ctrl+C observer does NOT stop motor.

## 2026-10-21 — Axis4 D400/D401 operator diagnostic runnable

- USER mới xác nhận SM403 DMOV U8\\G1150 D400, low56406/high0; D400–D401 selected mirror, competing writers/HMI cross-reference chưa xác minh. Không đổi Device Map. Đây bổ sung evidence cho audit mirrorTBD cũ.
- `scripts/axis4_readonly_diagnostic.py` reuse nguyên MC reader+encoder parser; default dry-run, LIVE cần2cờ operator. FixedD400/401,int32,0.0001mm,2Hz/10s/max20,timeout0.5s,stop-on-error,local lock,JSON/CSV incremental. Host timing không PLC timestamp; epoch/source age null, consistency unverified/validityfalse/cameraUNSYNCHRONIZED.
-49PASS (32MC+10encoder+7diagnostic), dry-run verified; không PLC request hoặc camera/motion/Vision changes/commit. Mẫu runtime sample-SIMULATED-20261021 không phải LIVE. Report `Documentation/AXIS4_READONLY_DIAGNOSTIC.md`; next operator stationary test và gửi logs/GX, chưa test motion hay integrateVision.

## 2026-10-21 — 4.4.6 Axis4 MC audit, offline only

- Latest task: `Documentation/AXIS4_MC_ENCODER_AUDIT.md`. USER confirms Md.101 U8\\G1150–G1151 signed32,0.0001mm/raw; belt raw3839→1004906/1300728 means100.1067/129.6889mm. T+ increases; blister slip unverified. Supersedes older Axis4 TBD evidence only for these USER-confirmed facts.
- SH-080811ENG-Y §5.1.2/5.1.3: builtin CPU MC0401 D supported, no0601/direct U\\G access. Proposed CPU mirror address/sequence/epoch/status all TBD; no GX project/Ladder/AutoRefresh export found to verify D30/D570 or select free registers. No map/rung change.
- Added pure `gateway/plc/axis4_encoder.py`, reuses existing MC response parser; no transport/polling. Host timing is not PLC/camera capture time; proposed coherence/epoch/stale guards, UNSYNCHRONIZED, validity/machine_ready false.32MC+10encoder tests42PASS/0FAIL/0SKIP, socket mocks only. No PLC request/camera/Vision edits/commit. Next operator supplies offline GX evidence and approves mirror design before integration.

Last context reconciliation: 2026-10-21, V1.4 EXTENDED DETECTION ROI + OBJECT CLASSIFICATION/HANDOFF CONTRACT OFFLINE RUNNABLE. Operator confirms V1.3.1 LIVE works. 137focused testsPASS/0FAIL/0SKIP; V0/V1 replay60realBMP each. Detection ROI proposal[95,110,1210,958] needs operator overlay approval (red screenshot not available locally). Object quality UNKNOWN/BLOCKED, raw detector NOT_EVALUATED; calibration PROVISIONAL, flagsfalse. No camera/PLC/motion/commit in task.

Latest real evidence: operator capture `.runtime/p4_tracking/input/capture-20261016T103044647005Z`, serial22452240,60unique Mono8 1280×960 BMP/hash/CSV/H hash matching, camera125MHz ticks monotonic, BlockID1..60, span1.855940576s/FPS31.789810925. Existing runner replayed unchanged:1Blister/frame, singleT00001,0IDchanges/lost/expired; bbox moves410.737681px upward,14ROI PASS frames29..42 and46REJECT. Frame30 center(592.161499,508.643372)px→BOARD(46.279941,24.524180)mm PROVISIONAL. Rejected tracks export noBOARD. Output60PNG+JSON/CSV+MP4 `.runtime/p4_tracking/real_verification/run-20261016T104803534323Z/`; audit/report `audit-20261016-01/`, documentation `VISION_P4_REAL_VERIFICATION.md`. Resume verified746protected hashes unchanged and60decodedMP4frames. No new camera capture/PLC/motion/commit. Full-exit/multi-object and hardware synchronization remain separate evidence gaps.

Context reconciled from source baseline: `af36758d2399398687a3be8f6d8e09f0ba9c183d`, plus S-V0.3 changes described below. Git/source must be re-verified before treating status statements as current.

## Project state authority

- Git và source hiện tại là nguồn sự thật cho trạng thái implementation; `PROJECT_CONTEXT.md` và `Documentation/FIX_PROGRESS.md` là tài liệu handoff và có thể bị stale.
- Trước khi dùng một trạng thái trong context như trạng thái hiện tại, kiểm tra `git status`, `git log` gần nhất và source/file thực tế khi cần.
- Nếu Git/source mâu thuẫn với context, xác minh implementation rồi cập nhật tài liệu; không revert code chỉ để khớp context cũ.

## 2026-10-21 — V1.4 observation ROI / offline object contract

- Audit: calibration ROI already allowed pixel tracking outside; only track BOARD was guarded. New independent center-gated Detection ROI config with setup/version/original1280×960; full-bbox visibility separate. Keep calibration polygon/H/guards, tracker and association unchanged. Outside detection → raw excluded/unlinked evidence, no fresh track; retained track LOST/expiry/re-entry through original gates. Reject projections masked in V1.4 export, board_position_valid=false even when provisional projection is available.
- Setup/files adds4bounds/Load/Save revision (unique JSON under runtime/roi-configs, no overwrite); BLISTER_DETECTION_ROI or Browse selects saved revision next launch. White detection ROI vs purple calibration ROI. Screenshot red reference missing; bounds are user proposal, not validated from preview. Existing Reset/SIMPLE/FULL retained.
- ObjectLedger consumes same session snapshots: UUID from session/generation/track, sequenced observation events, timestamped per-object evidence min/max/latest, no pocket summation/product count. Duplicate/stale/clock mismatch protected; LOST/expiry/close/reset clear current evidence. raw NOT_EVALUATED vs object UNKNOWN; no recipe, registered slots, quality mapping, committed decision, result codes or encoder values invented. EVIDENCE_READY/COMMITTED/HANDOFF/ACKED states reserved/blocked, not implemented routing.
- 137testsPASS (14new) + real60BMP V0/V1 replay. V1 one UID/track,37DETpass/CALreject observations withoutBOARD,16cal geometryPASS stillPROVISIONAL,7LOSTframes/5lost-events,61object events incl end expiry; positions/IDs/raw detections unchanged. No real exit/newROI or two-blister scenario in this sequence; tested SIMULATED only. Actual Tk screenshots and native60overlays in `.runtime/vision_standalone/v14-review-20261021-01/final/`.
- Report `Documentation/VISION_V1_4_ROI_CLASSIFICATION_CONTRACT.md` includes runnable event fields and future dedup/deadline/ack design, all Axis4 addresses/scaling/clock and MACHINE/TCP TBD. Next operator approves ROI overlay + recipe/slot registration/class mapping/temporal/UNKNOWN policies; no PLC integration or final classification routing authorized. All prior artifacts/source preserved; no model/H/Backend/Web/Ladder changes or commit.
- Final hash audit verifies1048prior runtime files + model/H unchanged; no baseline hash available for open session `run-20261021T054903686809Z/frames.jsonl` and owner.lock, so no hash-preservation claim for those2files. Did not write to them or stop existing owner. Reload requires operator Stop→Exit. HEAD705ecff/indexempty/diff-checkPASS.

## 2026-10-20 — Standalone V1.3.1 pocket UI

- Explicit colored class counts per selected track/current displayed frame; frame-wide unassigned/ambiguous clearly separate. LOST/no track/Reset clear stale counts, V0 N/A; sparse observed counters show zero. SIMPLE/FULL keep session/model/tracker, Setup/files and Reset retained.
- UI/overlay presentation only: opaque green/yellow/red pocket boxes, short labels with dark backing, cyan full/orange partial and thin purple ROI. Pockets drawn after preview resize with ≥2px stroke; model_profiles/association/gates/BaslerBridge/YOLO/calibration untouched.
- 123testsPASS including11new UI cases; V0/V1 real60BMP replay and actual Tk SIMPLE/FULL screenshots. Realframe30 has10ok/0empty/0wrong; 0/7/3 is explicitly separate SIMULATED layout evidence. Rendering microbenchmark preview35.69→1.29ms, worker1.78→1.54ms; not a LIVE FPS claim.
- Report `Documentation/VISION_STANDALONE_V1_3_1.md`; backups/hash/tests/screenshots in `.runtime/vision_standalone/v131-review-20261020-01/`. Next operator reload app, verify V1.3.1 LIVE colors/selected counts and performance. No PLC/encoder/new phase/commit.

## 2026-10-20 — Standalone V1.3 profiles / parent-pocket observations

- Verified local V1 best.pt `D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt`, SHA46449a5a…ea6da321, taskdetect/names0blister_full,1blister_partial,2pocket_empty,3pocket_ok,4pocket_wrong. Neighbor ZIP YAML agrees; checkpoint references /content/data.yaml without dataset hash, provenance/quality mapping unverified. V3 product taxonomy is not automatically mapped from these raw labels.
- Added pure model_profiles helper; reused shared bridge normalization, P3 ROI/calibration and same tracker/session/GUI. Only blister parents get IDs; pocket full bbox must belong to exactly one parent, otherwise UNASSIGNED/AMBIGUOUS. Near-duplicate parents IoU≥0.85 defer both instead of duplicate IDs; raw evidence preserved. Pocket counts per frame/track, expected_pockets=null; no finalquality/route/PICK/Product_ID.
- Setup/files+Reset retained; background metadata inspection uses same worker slot; Stop before model change, new generation at Start, old histories preserved. No hardcoded V0 model path: BLISTER_VISION_MODEL or Browse. V1 imgsz960 per checkpoint, V0640; no backend/Web payload/schema change. PLC LIVE locked, calibration guards unchanged.
- Baseline101PASS; final112PASS includes11profile/geometry/lifecycle tests. Actual60BMP replay V0 matches old semantic results. V1 raw60full+7partial+600pocket_ok;53eligible parent frames,7ambiguous parent frames,530assigned/70ambiguous pockets,1track/5lost/0expired,16ROIpass/37reject. No independent faulty-pocket/multi-blister real evidence. CPU V1 median70.52ms vsV039.81ms; no LIVE throughput claim.
- Report `Documentation/VISION_STANDALONE_V1_3.md`; runtime `.runtime/vision_standalone/v13-review-20261020-01/` contains backups, tests, real-sessionJSONL/summary, overlays and actual Tk saved-real-result screenshots. No camera/PLC/model/dataset/calibration modification or commit. Next operator V1 LIVE static test + provide real faulty-pocket BMP/recipe/quality definitions; machine readiness remains false.

## 2026-10-17 — Axis4 encoder evidence review (offline only)

- User xác nhận Vision V1.2 hoàn thành và hardware Q04UDEHCPU/QD75MH4, Axis1–3XYZ/4conveyor, continuous sorting/future flying NG pick, sensor deferred. Không có evidence mới để nâng calibration_valid/machine_ready hoặc nghiệm thu static60s; giữ nguyên guards.
- Chưa tìm thấy GX Works2 project/Ladder/parameter export trong repo kể cả ignored/.runtime. Device Map chỉ có StartXY0080H theo bàn giao cũ; không xác nhận active slot/map. D100/D104 là tương quan Axis1/2, không suy ra Axis4. BOM cũ còn QD77MS4/Y cũ, không dùng làm nguồn cấu hình hiện tại.
- Hồ sơ mới `Documentation/PLC_AXIS4_ENCODER_EVIDENCE.md`: bảng source/address/type/unit/cycle/VERIFIED–USER vs TBD, danh sách ảnh GX và mốc XYZ cần cung cấp. Manual QD75MH phân biệt current feed/real current value và ảnh hưởng Pr.21 khi speed control; chưa chọn buffer hay scale runtime.
- Chỉ sửa tài liệu/context/progress; không PLC/camera/servo, không map/Ladder/source/commit. Next: operator gửi I/O Assignment + module tree + Axis4 Basic/Detailed parameters từ bản sao offline, rồi truy rung conveyor/readback. Axis4 telemetry, timing/scaling/geometry đều chưa VERIFIED–MACHINE.

## 2026-10-17 — V1.2 LIVE audit / stopped-only RESET TRACK ID

- Real sessions `run-20261017T045619939364Z` (1790frames/147.815s) and `run-20261017T045850695436Z` (108frames/9.5s) prove LIVE frame processing. First session LOST77:60 without gated candidate,13 no detections,4 ambiguous; operator brought blister in/out repeatedly. Short session one ID, center range0.741/0.255px, no lost/expiry. Camera31.79FPS differs inferenceFPS and12.10processed updates/s; median capture delta94ms/max2.454s. Skipped BlockIDs are not proof of network loss. No threshold change justified from counters alone.
- Added diagnostics only to tracker; historical detection replay reproduces old fields on1790+108+7532frames. Third session copied as incomplete snapshot only, no original mutation or claim of clean exit. No camera opened in task.
- GUI shared SIMPLE/FULL RESET TRACK ID requires stopped/idle/completed, worker finished. Lifecycle lock serializes Start/Stop/Reset; clears preview/table/counters, new UUID generation, next Start uses fresh tracker/T00001. Reset event saved first, previous session files unchanged. Old blister still in FOV may receive new session ID; not Product_ID. Setup/files, matching gates, P1 guards unchanged.
-101PASS/0FAIL/0SKIP (20Standalone+17tracker+9P2/ROI+39calibration+8capture+8bridge). Actual Tk before/after/restart screenshots are SYNTHETIC/mock, not hardware evidence. Runtime backup/audit/tests/screenshots `.runtime/vision_standalone/v12-review-20261017T092310905932Z/`; report `Documentation/VISION_STANDALONE_V1_2.md`.
- New `Documentation/VISION_PLC_ENCODER_HANDOFF_DRAFT.md`: observation/quality/control distinction, nullable clock/encoder semantics and TBD map/scaling/latency/BOARD→MACHINE/TCP. User confirms design Axis1X/2Y/3Z/4conveyor, future flying NG pick, sensor deferred; no implementation/connection/addresses. Existing generic PLC snapshot insufficient for actual Axis4 feedback.
- Next operator: relaunch updated code, static LIVE60s, Stop→Reset→Start→Stop→Exit, provide logs/reset event/screenshots. LIVE streaming observed, V1.2 hardware/reset/static60s remains PENDING OPERATOR TEST. No Web transport/PLC/encoder/quality classifier/model/calibration artifact change; no commit/tag/push.

## 2026-10-17 — V1.1 Basler LIVE preparation, PENDING OPERATOR TEST (historical)

- Audit current source rather than rebuild: reuse select_camera + YOLO/map_result/BaslerBridge/calibration/P4 tracker; one worker, SDK LatestImageOnly, bounded latest display, original1280×960/hardware capture clock. No hardware opened in this task, no Web transport/encoder/PLC scope.
- Minimal change `vision/standalone_session.py`: pending Stop/Exit cancels only SDK timeout cleanly; regular timeout/disconnect/inference/cleanup errors remain errors. LIVE stays STARTING before first processed frame. Added5tests to existing Standalone test file: reproduced timeout cancellation error before fix, then96testsPASS/0FAIL/0SKIP including16Standalone. Mock cleanup/restart PASS; real camera Stop/Exit/reacquisition still unverified.
- Existing operator session `run-20261017T043325454107Z` is BASLER LIVE/STOPPED/0frames; other found populated histories are REPLAY REAL. No successful live screenshot/frame evidence. Preserve all sessions; review backup/log/hash ledger `.runtime/vision_standalone/v11-review-20261017T044029222097Z/`.
- Operator must relaunch, explicitly select BASLER LIVE (default is REPLAY REAL), release Viewer/worker, confirm unchanged setup, Start with a static blister and machinery safe; then Stop/restart/Exit and supply new frames.jsonl/summary+screenshot. Exact PowerShell and procedure `Documentation/VISION_STANDALONE_V1_1_LIVE.md`. Stop for operator; no commit/tag/push or physical commands.

## 2026-10-17 — Standalone V1 AI TEST runnable

- One `run_vision.py` launcher, `vision/standalone.py` SIMPLE/FULL presentation and `vision/standalone_session.py` worker/source orchestration. Reuses unchanged YOLO V0/map_result/BaslerBridge/calibration/P4 tracker+overlay+camera selection. No second algorithm engine, Backend/SCADA transport unchanged; Web attach/publishing not implemented. One Windows launcher lock, one worker/model/camera per session; bounded latest preview/log/timing buffers, streamed history. Idle startup, no automatic camera/model acquisition.
- REAL replay checks manifest/H/BMP hashes, CSV/camera ticks/BlockID/setup; real original pixels and capture timestamps retained. Live requires operator Start+setup confirmation, rejects busy/mismatched camera, LatestImageOnly, SDK finally cleanup.11new mocked tests; LIVE HARDWARE NOT VERIFIED, no physical camera access in this task.
-91focused testsPASS/0FAIL/0SKIP (previous72 +8capture +11Standalone). Actual launcher GUI60frame replay compared every detection/track/time/guard with P4 reference: exact match,1track/14ROIPASS/46REJECT. FULL/SIMPLE no worker reset; Stop and Exit during replay finish cleanly. QualityNOT_EVALUATED, calPROVISIONAL/flagsfalse, no Product_ID/PICK/PLC commands. CPU inference about10FPS in captured GUI versus capture31.79FPS; not proof of live high-speed performance.
- Latest reviewed GUI screenshots/verification: `.runtime/vision_standalone/verification/verify-20261016T175605923058Z/`; full replay `.runtime/vision_standalone/sessions/run-20261016T175610623852Z/` frames.jsonl/summary.json. All output new; earlier screenshot/automation attempts retained with failure/nonacceptance records. Report and one-line PowerShell: `Documentation/VISION_STANDALONE_V1.md`. Final hashes/Git/launcher check in `.runtime/vision_standalone/verification/final-verification.json`.
- Next: operator inspect SIMPLE/FULL and review a later LIVE hardware test/shared Web transport scope. No P5/P6/encoder/routing/quality model/flying pick or PLC LIVE implemented. Stop before commit; calibration/BOARD→MACHINE/TCP/tolerance acceptance still missing.

## 2026-10-16 — P4 offline tracking: REAL TRACKING PENDING DATA (historical)

- Added pure `vision/tracking.py` and thin `vision/tracking_offline.py`; reused unchanged P2/P3 map_result/BaslerBridge/calibration.predict and existing V0 YOLO for saved-sequence replay. No camera/model/engine owner duplication; no Backend/SCADA/worker changes. V3 remains design only, roadmap file absent; scope follows explicit P4 request.
- Session-local IDs, tentative/confirmed/lost/expired states, one-to-one mutual nearest association with pixel/size gates and ambiguity deferral; confirmation counts once per track, not verified products. Short loss retains ID until expiry; re-entry after expiry may receive a new ID. No appearance/ReID or guaranteed identities through crossings. LOST/EXPIRED/ROI REJECT track BOARD=null; no PICK/Product_ID/quality classes fabricated. NOT_EVALUATED, PROVISIONAL, calibration_valid=false/machine_ready=false unchanged.
- Strict capture-vs-simulated timestamp/clock/frame/setup/calibration guards. Current PLC interface has no encoder-at-capture and device map conveyor position TBD; no PLC access/encoder integration. Missing scale/direction/reset/rollover/clock/slip/BOARD→MACHINE/TCP/limits evidence.
- No verified Basler temporal clip found in repo/runtime/operator image folder. Executed36-frame SIMULATED_DETECTIONS/SIMULATED_TIME demo,3session tracks, short loss recovered, all expired once; output `.runtime/p4_tracking/demo/run-20261016T094741017617Z/` has36PNG +JSON/CSV history. Do not report real tracking PASS. Capture instructions with optional operator-run timestamp example (NOT hardware-tested/executed) in `Documentation/VISION_P4_TRACKING.md`.
- 16new tracking +9P2/ROI +39calibration +8bridge =72PASS/0FAIL/0SKIP. Saved-file runner test uses generated BMPs/mock inference, not physical data. Logs and preservation ledger in `.runtime/p4_tracking/`. Next: operator20–60consecutive BMPs with camera timestamps/setup provenance; review IDs/fragmentation/association gates on real sequence, then approve shared Standalone SIMPLE/FULL integration separately. No commit/tag/push or physical commands.

## 2026-10-16 — P3 ROI offline demo PASS (geometry only)

- Phiên tiếp tục sau gián đoạn: review source/diff, không sửa code/tests; chạy lại 9 P2+ROI +39 calibration +8 bridge =56 PASS/0 FAIL/0 SKIP. Demo mới `.runtime/p3_roi/demo/run-20261016T091309870632Z/`, cùng center/BOARD/confidence/ROI PASS; overlay đã xem. 521 protected hashes giữ nguyên, git diff check PASS; logs/verification riêng `resume-20261016-01/`. Kết luận P3 ROI OFFLINE DEMO — PASS; chưa P4, chưa commit.
- Extended existing `vision/offline_board_demo.py` using unchanged BaslerBridge bounds checks and calibration.core.inside/predict. Separate center/full-bbox convex calibration ROI; <=1px image-edge contact rejects conservatively as possible clipping, image_clipped=null. Center inside/bbox outside keeps diagnostic BOARD but ROI REJECT; center outside gets null. Future PICK ROI NOT_DEFINED, not full FOV or machine limits.
- Same real63×45 BMP: one Blister/conf0.6721848249, center(614.454834,483.981995)px→BOARD(44.561504,26.438453)mm; center/full bbox inside, no edge contact, ROI PASS. PROVISIONAL, NOT_EVALUATED, calibration_valid=false/machine_ready=false. New overlay/JSON(v2) `.runtime/p3_roi/demo/run-20261016T085506818955Z/`; P1/P2 artifacts unchanged. Missing real edge/clipped cases covered only by clearly synthetic tests.
- 9/9 P2+ROI tests and 39/39 calibration tests PASS; overlay final layout rerun with real inference. Protected 521 file hashes and git diff check PASS; HEAD 705ecff/index empty, no commit/device/worker/model/backend/SCADA changes. Roadmap 4.4.2–4.4.8 file not found; P3 follows user's explicit 4.4.5 scope. Report `Documentation/VISION_P3_ROI.md`; P4 still needs encoder/capture time/clock/correlation/camera→pick/machine/TCP/slip evidence, no implementation authorized here.

## 2026-10-16 — P1 diagnostic complete; P2 offline demo runnable

- Operator authorized P2 despite P1 not machine-accepted. New setup `P1-A-20261016-132546`, H ID `9b9d6c46-b2a3-426b-b618-c633b9e94244`; six measured controls verified by hashes: RMS0.6405849804/max0.8864869098/mean0.6129189801mm, coverage0.7135872881, bias(-0.25556089,-0.29622053)mm. VALIDATION_FAILED uses intentional diagnostic thresholds1e-6mm, not approved tolerance. No H/K/d/calibration-source changes; checkerboard development frozen.
- User correction:155mm is lens-to-blister measurement plane distance, not checkerboard-to-blister height difference. Original measurement-record kept byte-identical; correction recorded separately. User confirms saved BMP keeps P1 setup; object-plane equivalence/metric accuracy on blister remains unverified.
- New minimal `vision/offline_board_demo.py` reuses YOLO V0 best.pt, BaslerBridge with memory-only destination, and calibration.predict. Original1280×960 BMP `D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Image__2026-10-16__15-25-22.bmp`: one Blister/conf0.6721848249, center(614.45483398,483.98199463)px→PROVISIONAL BOARD(44.56150421,26.43845291)mm inside ROI. No second scaling after Ultralytics scale_boxes. Quality NOT_EVALUATED; no PICK/TCP/Product_ID; calibration_valid/machine_ready=false.
- Results `.runtime/p2_offline/demo/run-20261016T083149130060Z/`; verified seven-file P1 backup+manifest `.runtime/p2_offline/p1-backup-20261016/`. Report `Documentation/VISION_P2_OFFLINE_DEMO.md` includes standalone tested PowerShell command and backup instructions.5/5 new adapter tests +39/39 calibration tests PASS, git diff check PASS. Worker/model/bridge/calibration source hashes unchanged; no Backend/SCADA/device/network publishing/commit/tag/push. HEAD705ecff, index empty; existing uncommitted work preserved. Stop after offline demo; machine acceptance/BOARD→MACHINE/TCP remains missing.

## 2026-10-15 — Vision Gate P1: READY FOR PHYSICAL VALIDATION, NOT ACCEPTED (historical)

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

## 2026-10-14 — CAM-CAL RECAPTURE: PROVISIONAL (UNCOMMITTED)

- HEAD705ecff/index empty; no source/test/runtime changes. User replaced the earlier wait-for15–25 rule with compute-and-diagnose, then supplied new B9×5/A15×9 printed rigid boards. Read all calibration reports; preserved previous numerical artifacts and pending docs. Operator confirms inner spans B48×28/A84×56mm and unchanged camera/lens/focus/ROI; derived pitches6×7mm. Measurement uncertainty and A height/origin record still absent.
- Found24 native1280×960 B BMPs in `.runtime/camera_calibration/intrinsics_board_B_9x5/`,4 A BMPs in `plane_board_A_15x9/`. B22 full grids;18-25-39/18-26-00 failed detection, visibly blurred.18-26-33 full but severe blur/localization ambiguity20.785px between detectors → quality reject. Final candidate21 B views, no screen/A/old15×9 mixture, no point editing. All4 A detect135.
- Existing CLI supports9×5/6×7; no implementation change. Main evidence `output-recapture-01/intrinsics-reviewed.json`:fx2376.013636,fy2373.261317,cx713.826653,cy549.493128;d=[−0.0979148005,2.3007099287,0.0143317539,0.0210902687,−17.1613645683];RMS1.800200px. Candidate22/RMS1.862866 retained separately.5px CLI gate is diagnostic only, not approved tolerance.
- Pose diversity improved (candidate normals max55.30°), but K/d still NOT_STABLE: LOO fx2270.226…2424.853; temporal groups fx2831.375/2284.729. Corrected coordinates at same A corners differ up to31.651px between groups; not independent error. No H/predict run because user requires stable K/d first. PROVISIONAL optical; mapping operationally INVALID, no machine/PICK. Need image-quality/flatness/edge coverage investigation, approved limits and >=6 independent controls.
- Report `Documentation/CAM_CAL_RECAPTURE.md` includes per-image RMS, exact commands, exclusions and control-measurement guide; artifacts ignored in `output-recapture-01/`.28/28 focused tests ran earlier in this continuous task; unchanged source, no duplicate rerun. Additional9×5/span/persistence/flags/AST checks PASS. No camera/PLC/motion/tracking/Product Sensor/Digital Twin/YOLO/model/backend/SCADA/commit/tag/push.

## 2026-10-14 — CAM-CAL-03 numerical print10 checkpoint (UNCOMMITTED, before recapture)

- Per explicit user decision, fitted10 old printed6×7mm images with existingCLI, no minimum15 gate/source change. Kfx1446.990871/fy1492.712026/cx576.702387/cy467.769176;d=[−0.07347604,−0.06157662,0.00400861,0.00056901,0.37365594];RMS1.613912px. LOO fx324.785…1963.573 proves strong instability; PROVISIONAL, not machine ready. All outputs retained in `output-cam-cal-03-numerical-01/`; report `Documentation/CAM_CAL_03_NUMERICAL_FIT.md`.
- Corner35 on old13-05-01 reproduced10.35px detector displacement when combinedEXHAUSTIVE+ACCURACY differs from either alone; diagnostic only, no points/source changed, no proven physical root cause. Plane placement not documented so no corrected H.28/28 regression PASS; static annotated/undistorted review generated. New recapture report above supersedes this candidate for current analysis, not deleting it.

## 2026-10-14 — CAM-CAL-03 continuation: NEEDS MORE EVIDENCE (historical, UNCOMMITTED)

- HEAD `705ecff`, index empty; existing calibration source/tests preserved. Operator supplied `.runtime/cam-cal-02/`:11 new1280×960 BMPs,7 full135-corner detections/4 rejects; with prior10, total21 unique originals and17 full grids. Current evidence: `.runtime/camera_calibration/output-cam-cal-03-followup-01/` (quality/order audit, overlays/contact sheet, groups/status/hash records).
- Crucial operator clarification: new target is **screen-displayed, cells4×4mm**, expected15×9 inner-corner span56×32mm. 42×65mm is image size, not corner span. Old printed target remains6×7mm/span84×56mm. Camera/lens/focus/ROI unchanged per operator; screen zoom consistency/measurement uncertainty pending. **Do not run intrinsics wildcard over mixed parent folder with one geometry.** Existing CLI shares one object grid per fit. Screen11 byte-identical grouped copies: `intrinsics/screen_4mm/`; originals and21 parent copies retained.
- Stop fit: print10 and screen7 detected views separately below15–25 task requirement, perspective/tilt diversity insufficiently demonstrated. No K/d, reprojection error or stability result fabricated. New views largely rotate in image; image-based indicators are not calibrated tilt. Four rejects have no full grid from either detector; cause unconfirmed, not automatically crop/blur. Corner35 remains localization-sensitive, not verified root cause or repaired by a different screen target.
- Plane/validation still empty; no independent controls/approved limits. Previous raw H PROVISIONAL, operational mapping INVALID, no gantry/PICK. Next: add8–10 successful screen4mm views with tilt around both axes to reach15–17, verify constant zoom/spans/flatness, then fit existing CLI and subset review. Need reference-plane image plus >=6 independent measured controls/uncertainty/tolerances.
- Documentation updated; no calibration source/test/runtime changes. 28/28 remains earlier checkpoint, no unchanged-suite rerun claim. Offline saved-image diagnostics only; no devices, PLC, camera startup, motion, tracking, Product Sensor/Digital Twin, backend/SCADA/worker/model changes, stage/commit/tag/push.

## 2026-10-14 — CAM-CAL-03 AWAITING REAL IMAGES (historical preflight, UNCOMMITTED)

- HEAD `705ecff` verified; CAM-CAL-01/02 source/tests/docs preserved, no stage/commit. Existing rectangular grid remains 15×9, physical column pitch 6/row pitch 7 mm, spans 84×56 per user. Rotation in image must not silently swap physical pitches. Source checks duplicates/RMS but does not automatically certify pose diversity/K-d stability.
- Dataset changed externally during review. Initial 15 BMPs 14-23-26…14-24-31 had 1 full grid; superseded by latest 10 BMPs 14-42-02…14-43-18, all 1280×960 and all 135 corners. Copied latest files byte-for-byte from `.runtime/cam-cal-02/` into requested ignored `.runtime/camera_calibration/intrinsics/`; plane/validation folders empty. Latest evidence is `output-cam-cal-03/dataset-inventory-v3.json`, not first inventory.
- Stop physical calibration: 10 views below requested 15–25; true tilt diversity/settings provenance not confirmed, no plane image/independent controls/approved tolerances. No K/d/calibrated H/undistorted preview/new validated prediction fabricated. Previous CAM-CAL-02 remains provisional raw map, operational INVALID; cannot infer gantry/PICK.
- Corner 35 diagnostic on old BMP: larger subpixel windows move estimate ~9.76–10.17 px from saved detector location; indicates localization sensitivity, not independent physical truth. Saved crop/JSON; did not replace corner, refit old H, or change detector. Pose geometry metrics are 2D coverage only, not calibrated tilt/stability evidence.
- New guide `Documentation/CAM_CAL_03.md`: capture 15–25 full-grid varied views, >=6 real independent controls, frame/plane/uncertainty/approved RMS+max; exact existing CLI commands and conditional undistorted-preview helper. Only help/preflight/diagnostics run. 28/28 tests remains CAM-CAL-02 checkpoint; no unchanged-suite rerun claim. No source/tests/hardware/service/DB/worker/model changes.
- Final preservation hashes PASS for 157 unchanged existing files including calibration source/tests/worker/model; 10 BMP copies match hashes, original 10 present. Final folder counts 10/0/0 (intrinsics/plane/validation), Git ignore/diff/whitespace PASS, index empty, HEAD `705ecff`.

## 2026-10-14 — CAM-CAL-02 READY FOR REVIEW (UNCOMMITTED)

- HEAD verified `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`: S-V0.3 committed separately. Preserved all pending CAM-CAL-01 source/tests/docs and shared-doc hunks; index empty, no commit. Tool review found single square size only; minimally extended existing grid/CLI with mutually exclusive square size OR both `--cell-width-mm`/`--cell-height-mm`, separate metadata. User confirms 6 mm horizontal/7 mm vertical, 15×9 corners → expected 84×56 mm span; not an independently measured span.
- Found original-size BMPs in Downloads: `Image__2026-10-14__13-04-37.bmp` is empty conveyor (reject); `Image__2026-10-14__13-05-01.bmp` detects 135 corners. Both 1280×960; byte-identical copies and provenance/commands/results under Git-ignored `.runtime/cam-cal-02/`. No resized preview/calibration image generation. Camera acquisition settings/serial/plane physical provenance remain unverified.
- REAL raw homography PROVISIONAL, no lens correction. Fit RMS 0.111725 mm / max 0.822872 mm at index 35, bias approximately (2.46e-8,-2.01e-8) mm; these are TRAINING POINT residuals, not independent accuracy. Origin index 0 lower-right; +X left, +Y up. Pixel (640,480) predicts (42.107188,28.068199) BOARD mm with CLI INVALID, calibration_valid=false, machine_ready=false.
- Intrinsics K/d and independent validation metrics null/NOT_AVAILABLE: only one usable checkerboard image, no controls/acceptance thresholds. No fake `intrinsics`/`validate` run; cannot map to PICK/gantry. Need diverse real views, physical frame/plane confirmation, >=6 measured independent controls and tolerance, camera setup provenance, then BOARD→MACHINE/TCP/Z registration in a separate scope.
- 28/28 offline tests PASS (24 preserved +4 rectangular); saved JSON reload reproduces prediction, 84×56 span verified. See `Documentation/CAM_CAL_02.md` and root handoff. No dependency install, worker/model/SCADA/DB edits, PLC access, camera startup, servo/vacuum, tracking execution, Product Sensor or Digital Twin. Stop before commit/machine operations.
- Final AST/whitespace/diff PASS; baseline hashes confirm 152 files outside scope unchanged including worker/model, original BMPs unchanged and copies identical. All image/output artifacts Git ignored, index empty, HEAD `705ecff`.

## 2026-10-14 — S-V0.3 OPERATOR ACCEPTED / FINAL REVIEW PASS

- Operator confirms Basler acA1300-30gm + YOLO26n, REAL annotated Overview images, Vision observations and restored preview after freeze/STALE fix. Accepts approximately 2–5 displayed FPS; no further speed optimization. This is operator evidence, not an agent-run camera test. Earlier pending-retest/uncommitted notes below are historical checkpoint records.
- Commit checkpoint: `feat: integrate basler vision live preview into scada`. Scope is S-V0.3 only; existing separate calibration work and its shared-document sections remain uncommitted. No camera/PLC access or runtime edits during final review.
- Re-run: focused Vision 77 PASS; full discovery 297 = 273 PASS + 24 unrelated calibration SKIP (backend venv lacks OpenCV), 0 FAIL/ERROR; JS 92 PASS; worker offline doubles 5/5 PASS; AST 96 S-V0.3 Python files (+4 pending calibration files), syntax/pip/diff checks PASS.
- External `basler_yolo.py` and its `.s-v0.3-before.bak` are outside Git; verified hashes and reproducible unified diff are recorded in `Documentation/VISION_V0_LIVE_PREVIEW.md`. Neither worker nor best.pt is included as a repository artifact. Preview remains local, one backend worker, bounded 5 FPS, original TTL and latest-only frames; DETECTED is not QUALITY_OK.
- Next checkpoint CAM-CAL-01: fixed camera at conveyor entrance; operator reports original 1280×960 checkerboard image and OpenCV detection of 15×9 inner corners; cells reported 6×7 mm. Confirm which dimension maps to each axis and actual printed measurements; do not assume square cells. No absolute gantry coordinates or camera→machine transform verified. PLC Device Map FROZEN; Digital Twin remains end-of-project work. No calibration implementation in this commit.

## 2026-10-14 — CAM-CAL-01 READY FOR REVIEW (UNCOMMITTED)

- Git verified before edits: HEAD `af36758` (S-V0.2); S-V0.3 remains 15 modified + 8 untracked, no staged diff. Preserved all existing Vision work; calibration uses separate new files, only adds this phase to context/FIX_PROGRESS. No stage/commit/tag/push; review/commit S-V0.3 separately, avoid bulk staging shared docs.
- Latest operator evidence: S-V0.3 REAL works; preview latency optimization deferred. This supersedes old pending operator status below, not an agent-run hardware test. Camera is FIXED at conveyor entrance, not on XYZ. Product Sensor DEFERRED; PLC Device Map FROZEN while Ladder is rewritten.
- Added isolated `vision.calibration` CLI: saved-image intrinsics / plane / validate / predict, explicit measured square-mm, inner cols/rows, original image size/source/setup. Lens correction before H; numbered-corner overlay; BOARD mm only, no guessed machine origin/directions/TCP offset. JSON schema/version/provenance, independent residuals and bounded ROI/validity; SIMULATION cannot become real calibration valid, machine_ready always false.
- No real checkerboard dimensions/images or pick tolerance supplied. Verified 24/24 offline tests using synthetic images/analytic controls with existing external Vision Python 3.10, OpenCV 5.0.0 / NumPy 2.2.6. Repo backend Python lacks cv2; no dependency install/change. Full backend/JS regressions not rerun because runtime unchanged. OpenCV 4 compatibility branch not executed here.
- Docs: `Documentation/CAM_CAL_01.md` has measurement/commands/error methodology; root `VISION_PICK_HANDOFF.md` has camera→PICK encoder displacement, timestamp/clock/latency/slip, single-target correlation proposal and logical PLC contract only. Existing bridge observed_at is post-inference; captured_at/frame_id still null. No Product_ID per YOLO frame; no actual tracking/handoff runtime/flying pick.
- Not verified: real calibration accuracy, independent measurements, BOARD→gantry, TCP/Z, capture/encoder synchronization, slip/correlation/PLC AUTO. Next: review changes, settle S-V0.3 separately, measure board and collect original saved images/independent controls. No camera execution, PLC access, SCADA/DB/model/worker modification or machine commands.
- Final checks: 24/24 calibration tests PASS, AST 4 new Python files/whitespace/diff PASS. SHA-256 confirms 21 existing S-V0.3 files outside shared context/progress plus external worker/model unchanged; index empty, HEAD still `af36758`.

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
## 2026-10-30 — Launcher complete; one real Mailbox V2 TEST prepared but BLOCKED

- Launcher hiện tại syntax/`-ValidateOnly` PASS; giữ exact Vision Python/model/ROI, one owner/read poller, owned-PID stop, không start gateway.main/write/motion.
- Thêm one-shot runner dùng official V2 codec: source1 TEST, D1063=0 → D1000..1062 → D1063 commit cuối; stable CRC ACK D1100..1115 và full correlation/count. Timeout/mất write response => UNCERTAIN, journal durable, không resend; Web status tách ACK khỏi Job/Motion DONE.
- Exact live-monitor ZIP không có; RevC evidence hiện ghi live-write NO-GO, GXSim GS01–GS16 NOT_RUN, retentivity/terminal blocked; operator state M896/900/310, epoch/lease0, Battery1600 chưa clear. LIVE request đã BLOCK trước socket, no PLC packet/write.
- 38 focused Python +97 dashboard PASS; compile/JS syntax/diff check/launcher validation PASS. DRY_RUN artifacts `.runtime/mailbox_v2_test`; report `Documentation/PHASE09F_REAL_MAILBOX_V2_TEST.md`.
- Next duy nhất: PLC specialist cung cấp hash-bound live-monitor ZIP + approval record xác nhận recovery, nonzero epoch/lease, GS01–GS16, battery clear và physical motion isolation; sau review operator mới chạy exact one-shot command. No commit/tag/push.
## 2026-10-31 — One-click Python GUI + RevD integration prepared

- `RUN_BLISTER_SYSTEM.py` là GUI chính thức START/STOP/status/Web/logs; chỉ làm client của `START_BLISTER_SYSTEM.ps1`, nên vẫn một lifecycle owner. LOCAL default; REMOTE opt-in lấy current Quick Tunnel URL rồi pin backend Origin, giữ TrustedHost/CSRF/auth/proxy boundary.
- PowerShell reuse/start exact `blister-postgres` khi DB cần, không create/migrate; auto-start existing VisionSession headless bằng approved Vision Python/model/ROI sau camera-release confirmation. One camera/canonical/PLC read owner; no gateway.main/FakePLC/write/source2/motion. Missing route/tunnel/readiness => DEGRADED; backend restart tối đa1.
- RevD CLEAN read directly: GXW SHA256 0812EB...56819; export B201B7...D084; native1488/1488. Runtime trace latest PASS_GXSIM only for GS02/06/07/08/16. No physical CPU RevD MATCH/receiver READY/motion isolation proof, so live write blocked.
- Phase09F approval now binds exact RevD GXW/hash, five proven GS fields and physical gates; `writer.lock` enforced for full attempt. Launcher never calls it.
- Offline validation: LOCAL/REMOTE ValidateOnly PASS incl two changing tunnel origins; 52 focused Python PASS/1 expected skip (OpenCV belongs Vision env), 21 Vision-env PASS, 97 dashboard PASS; syntax/diff PASS. Hardware `OPERATOR_ONE_CLICK_ACCEPTANCE_PENDING`; no hardware/network startup, PLC write, GXW/model/ROI/recipe change, commit/tag/push.
- GUI close waits for owned-only STOP; failed/timed-out STOP remains visible instead of closing as if successful. Final direct rerun: 10 launcher + 7 Mailbox gate tests PASS; live request without RevD approval stayed BLOCKED before socket with 0 datagrams.

## 2026-11-02 — Real launcher failure recovered; hardware rerun pending

- Session `0bee6560-...` proved publisher failure, not Vision/model failure: PowerShell 5.1 rejects `File.Replace(temp,dest,$null)` because backup path is empty/illegal (independent repro HResult0x80131501). Initial active publish failed, outer catch then stopped Vision/backend, leaving stale STARTING.
- Publisher now full-path/same-dir/flush-close + atomic MoveFileEx write-through, bounded sharing retry and structured failure log. Coordinator is sole active.json writer; STOP uses exact session request, graceful Vision stop and lock-protected dead-coordinator recovery. GUI shows COORDINATOR_EXITED/STALE and clears current device data.
- RUNNING requires fresh canonical RUNNING, advancing frame/inference, advancing recent PLC reads, backend and canonical Gateway. Stale clears camera/PLC/UID. Existing VisionSession/model/ROI/tracker/Gateway/PLC read remain unchanged; no FakePLC/write/motion.
- 15 launcher +22 Vision mock focused tests PASS; parser/compile/LOCAL+REMOTE ValidateOnly and 100 atomic publishes with concurrent production reader PASS. Old session recovered STOPPED/RECOVERED_AFTER_COORDINATOR_EXIT with no live owned PID. Hardware START→60s→STOP→START remains `OPERATOR_ONE_CLICK_ACCEPTANCE_PENDING`; RevD/Mailbox LIVE gates unchanged.

## 2026-11-02 — LOCAL one-click Vision GUI auto-live

- Operator báo baseline real headless đã RUNNING: Basler STREAMING, YOLO/canonical RUNNING, PLC MC READ CONNECTED, Web nhận annotated image/UID; write/motion false. Yêu cầu mới chỉ là UX tích hợp GUI.
- LOCAL launcher nay dùng approved environment `pythonw.exe` để mở `VisionApp` hiện hữu và auto-start BASLER LIVE trên cùng một injected `VisionSession` + canonical runtime. REMOTE vẫn headless; manual `run_vision.py` không cờ vẫn Idle như trước. Không thêm camera/inference owner.
- GUI close/launcher stop/callback error đi qua session stop và process lifecycle; coordinator nhận process exit hoặc canonical ERROR và cleanup owned processes. State thêm `vision_preview`; stdout/stderr vẫn lưu theo session, không console trống.
- Web semantics đã audit: header SIMULATION/ENDED là collection/run lịch sử, REAL VISION là live canonical, machine no-active và latest recorded product là các scope khác nhau. Không sửa DB, không gắn history thành REAL/OK.
- Offline: compile + LOCAL ValidateOnly PASS, 15 launcher và 24 Vision mocked tests PASS. Chưa chạy camera/PLC từ Codex; GUI hardware acceptance chờ operator LOCAL START→STOP→START. PLC WRITE, AUTO, RevD/Mailbox gates giữ khóa.

## 2026-11-02 — Hardware GUI acceptance audit: checkpoint not accepted

- Clean cycle evidence: launcher `3038980e-...`, Vision session `c0460861-...`, 609 frames/81.752 s canonical history, UID sets Vision=canonical (3), PLC 83/83 successful poll records with max gap1.016s, no stale/error/write/motion, operator STOP and owned cleanup PASS.
- Restart opened camera but canonical later raised `SNAPSHOT_QUEUE_OVERFLOW_NEWEST_REJECTED`; another run reached2524 frames/327.912s then Basler incomplete-grab error and six PLC poll failures. Latest retry could not find exact serial; final retry ran ~9.4s/0 frames and PLC five-range reads all timed out over Wi-Fi.
- Active state cuối STOPPED/OPERATOR_STOP_REQUESTED, active_owned_pids empty and checked PIDs dead. PID saved from Start-Process differs actual Python PID printed by runtime, so hung-child escalation ownership remains unverified despite graceful stop working.
- Overall One-Click checkpoint FAIL/NOT ACCEPTED. No source was changed in audit; no PLC write/motion. Minimum next work is launcher/canonical error+actual-child identity hardening, then repeat two clean >=60s runs on Ethernet before checkpoint/commit.

## 2026-11-02 — Q1 canonical bottleneck instrumentation offline validated

- Canonical critical path now measures monotonic queue wait, Quality, candidate ledger fsync path, preview JPEG, atomic status, JSONL and total consumer time with bounded p95/average/max samples, status gaps, queue depth and slow events. Final sessions persist `timing_diagnostics.json`.
- Overflow policy remains capacity8/reject-newest/fail-closed. Structured error evidence records runtime/Vision/frame identity, depth/count, active stage and latest successful frame; integration summary retains it after STOP. No dispatch/write/motion change.
- Launcher forwards canonical code/message and isolates the new runtime UUID from stale prior `active_status.json`; unexpected UUID switch fails closed. PID/process cleanup was explicitly not changed.
- Offline injected 2.5s consumer reproduces overflow and records Total>=2500ms; fast path and focused Canonical/Launcher/Vision/Job/Quality tests pass. Old hardware artifact cannot reveal exact slow stage retroactively; new >=60s operator run is required before optimization.
## 2026-11-03 — Q2A atomic status sub-stage diagnostics offline validated

- Latest local hardware evidence remains Canonical `dc5a2b73-...` / Vision `6e60c064-...` / Launcher `06059b18-...`; no newer canonical artifact verifies the later stable observation. Launcher is STOPPED and its recorded PIDs are not running.
- Instrumented existing synchronous global `active_status.json` and per-session `latest_status.json` independently: serialize/create/write/flush/fsync/replace/retry-wait/total, count/avg/p95/max, bounded slow/error evidence, sanitized WinError/retry and runtime/Vision/frame/publication-reason correlation. No payload/image/secret logging.
- Call-site reasons show frame, PLC update/heartbeat, transition, error and terminal publications. Q1's 1523 calls reconcile to 1335 frames +187 PLC updates +1 terminal; one Canonical consumer owns both paths, no competing writer found. Static candidate: replace retry repeats temp write/fsync with backoff, but Q1 lacks proof of which sub-stage/path stalled.
- Focused Atomic/Canonical ran17:16PASS/1 expected OpenCV skip; combined ran32:31PASS/1skip; Vision preview18, realtime20 and approved Vision Standalone24 PASS. Source compile/diff check PASS. Queue8/newest-rejected, durability, error ordering, PLC write/motion/dispatch false unchanged. Report `Documentation/PHASE_Q2A_ATOMIC_STATUS_DIAGNOSTICS.md`; hardware Q2A capture pending before Q2B.

## 2026-11-03 — Q2 canonical basic stability closeout

- Tách đúng hai START. START1 launcher `5b5bada9-...` có Vision zero-frame ERROR `Khong tim thay dung mot camera theo serial`; chỉ route Wi-Fi được preflight, không có MC log nên PLC unreachable NOT VERIFIED. Coordinator fail-closed và cleanup; lỗi Canonical rỗng giữ ở UX backlog.
- START2 launcher `61167f1d-...`, Canonical `845a7cd6-...`, Vision `e88426a8-...`: launcher 511.095s, live evidence 497.557s, 3887/3887 snapshots accepted, queue max1/overflow0, no Canonical error/stale/publisher failure. Operator STOP, owned PID empty và mọi PID ghi nhận đã chết.
- PLC summary 502poll/2510responses; JSONL 498poll và 2490/2490 valid/endcode0000, RTT avg/p95/max4.979/7.492/14.070ms, max poll gap1.022s. Connected/fresh nhưng readiness vẫn ZERO_EPOCH_LEASE/ACK all-zero; RevD Sequence1 acceptance giữ nguyên, cấm resend/reset.
- Atomic global4390 avg/p95/max4.304/10.233/24.025ms, session4385 5.204/11.026/17.207ms; 8 global WinError5 single retries đều recover, no failure/slow atomic event. Historical publication stall không tái hiện trong cửa sổ này. Một Total consumer spike785.504ms không gây queue/reject/stale và root cause NOT VERIFIED.
- Kết luận Q2A HARDWARE PASS và Canonical BASIC STABILITY PASS trong cửa sổ 497.557s; Q2B NOT REQUIRED FOR CURRENT BASIC ACCEPTANCE. Không runtime source/test rerun; chỉ docs. Backlog riêng: wrapper/interpreter PID mismatch, hung-child fallback, Phase09F broad helper drift, zero epoch/lease reconciliation. Report `Documentation/PHASE_Q2_CANONICAL_STABILITY_CLOSEOUT.md`.

## 2026-11-03 — Q3 read-only Pick Target foundation

- Audit xác nhận Vision đang dùng REAL board-plane `9b9d6c46-...`, 1280x960/BOARD mm nhưng UNVALIDATED, lens/distortion chưa đánh giá, independent validation thiếu; six-control diagnostic FAILED RMS0.640585/max0.886487mm và CAM-CAL-04 còn geometry conflict. Không Pixel→Conveyor/MACHINE/TCP hợp lệ.
- Q2 real session có3852 confirmed observations nhưng0 board_mm/0 calibration ROI PASS; object nằm ngoài checkerboard fitted region. Stored example frame2 UID2491... giữ pixel[530.353,545.696], BOARD/world/TCP null, target/motion/write false.
- Thêm `vision/pick_target.py` contract read-only: session/generation/UID/frame/capture/pixel/calibration/freshness/reasons; BOARD chỉ hiện khi VALIDATED_BOARD_ONLY+same resolution+ROI/workspace+fresh. World/TCP/encoder null; target_valid/eligible/write/dispatch luôn false. Vision snapshot thêm calibration metadata; Canonical/Web dùng cùng stream, không owner/client/dashboard mới.
- Tests: project PickTarget+Canonical16PASS/1 expected OpenCV skip; Vision env calibration28+physical guards11+Standalone24+PickTarget7 PASS; dashboard97 PASS direct. Node runner spawn wrapper EPERM nhưng direct file PASS. Không hardware/PLC packet/model/ROI/tracker/Q2 queue-policy/commit.
- Report/procedure/PLC handoff fields: `Documentation/WEB_SCADA_Q3_PICK_COORDINATE_FOUNDATION.md`. Next duy nhất: operator hoàn tất physical calibration dataset+independent controls để phát hành REAL VALIDATED_BOARD_ONLY trước BOARD→MACHINE/TCP registration.
## 2026-11-03 — Q3B physical calibration recovery prepared

- Recomputed calibration `9b9d6c46-...` from immutable JSON/CSV/images: all hashes match, 135-corner detector replay delta 0 px; fit RMS/max 0.051955/0.151368 mm. Six REAL controls reproduce RMS/max 0.640585/0.886487 mm, with 1 mm ruler, declared uncertainty 0.5 mm and no approved tolerances.
- Geometry metadata is consistent: A=15×9 inner corners/16×10 cells, pitch6×7 mm, span84×56. Swapped pitch and wrong interval convention yield RMS10.058/5.551 mm, so gross count/pitch/axis mistakes are excluded. Bias removal still RMS0.507 mm; distortion, metrology, fixture/plane and hardware ROI/settings causes remain NOT VERIFIED. Old record also conflicts on meaning of 155 mm and must not be edited in place.
- Added offline `scripts/q3b_calibration_forensics.py` with hash/geometry/resolution/per-point/systematic diagnostics and hard false validity/write/motion flags; 3 new tests PASS. Existing calibration28 + P1 guards11 + Pick Target7 PASS. Authoritative artifact `.runtime/q3b_calibration_forensics/calibration-9b9d6c46-20261103/forensic-report-v2.json`; no calibration candidate created.
- Decision CASE B: operator-paced physical recapture and higher-precision independent controls required; current Pylon Viewer capture workflow retained, no second camera framework. Procedure/acceptance contract in `Documentation/PHASE_Q3B_PHYSICAL_CALIBRATION_RECOVERY.md`. No camera/PLC/Launcher/motion/model/ROI/tracker/GX/commit.
## 2026-11-03 — Q4 conveyor shadow foundation offline validated

- Giữ calibration `9b9d6c46-...` UNVALIDATED; Pick Target thêm `diagnostic_board_xy_estimate` PROVISIONAL riêng, không nâng BOARD/WORLD/MACHINE/TCP hoặc motion validity.
- Canonical poller hiện đọc thêm D400–D401 bằng MC reader/owner hiện hữu; Phase09D allowlist gốc không đổi. Decode signed32 và scale 0.0001 chỉ là QD75 module diagnostic, chưa phải belt calibration.
- Thêm `conveyor-shadow/v1`: UID/session/generation/frame + current encoder/delta/rate diagnostic, xử lý stale/disconnect/nonmonotonic/rollover; encoder-at-capture/displacement/current object position vẫn null vì thiếu epoch/latch/clock mapping/belt scale. Mọi write/motion/dispatch false.
- REAL reuse: dual sessions 319+319+320 frames, 58/58 MC reads; D400 deltas +20.7526/+22.1689/-0.0471 module-mm. Conveyor-auto 20/20 reads, +31.6980 module-mm. Tất cả UNSYNCHRONIZED, epoch/capture null; không claim object motion accuracy.
- Web hiển thị provisional BOARD, D400/delta/QD75 diagnostic và reason. 162 unique tests PASS, 1 hardware-path SKIP; diff check PASS. Report `Documentation/WEB_SCADA_Q4_CONVEYOR_TRACKING.md`.
- Chưa hardware Q4 run. Next duy nhất: operator chạy One-Click LOCAL_REAL_READ_ONLY >=60s; chỉ vận hành conveyor nếu PLC/Motion đã cho phép độc lập, rồi giữ canonical/launcher artifacts. Không PLC write/mailbox/motion/GX/commit.

## 2026-11-03 — Web SCADA demo baseline closeout prepared

- Launcher process ownership đã tách `vision_wrapper` khỏi actual Vision interpreter. Interpreter tự ghi atomic identity gồm token, launcher session, PID, Python executable và terminal error; coordinator xác minh exact start time/path/ancestry trước cleanup. Toolhelp được dùng vì CIM/WMI trả Access Denied trên máy này. Early Vision exit không còn bị che thành Canonical error trống.
- Offline ownership coverage gồm graceful stop, early nonzero, stale/unowned PID, hung test child và restart; không forced-kill process thật. Hardware forced fallback và complete START→STOP→START sau thay đổi vẫn PENDING, nên kết luận ownership PARTIAL.
- Phase09F ba test drift đã cập nhật theo RevD contract hiện tại; sender/codec không đổi. Validation closeout: 63 focused Python PASS +1 expected OpenCV skip, 24 Vision-env PASS, 97 DOM PASS, LOCAL ValidateOnly/compile/PowerShell parser PASS. Project-env monolithic discovery dừng ở expected missing `cv2`; suite Vision chạy ở approved Vision env.
- RevD reconciliation phát hiện mâu thuẫn: operator baseline nói Sequence1 Physical PASS, nhưng durable local ledger kết thúc `UNCERTAIN_PLC_EPOCH_CHANGED`, `ack_valid=false`; Q4 later read có epoch/lease/ACK all-zero. Giữ ledger và không resend Sequence1. Readiness hiện PENDING read-only reconciliation.
- Demo acceptance/staging/checklist nằm tại `Documentation/WEB_SCADA_FINAL_DEMO_ACCEPTANCE.md`. Calibration vẫn UNVALIDATED; BOARD provisional; encoder sync/motion/write/dispatch vẫn khóa. Không hardware/PLC/Launcher run hoặc commit trong closeout.

## 2026-11-03 — Milestone 2 Motion Job shadow foundation

- Thêm `motion-job-shadow/v1` ghép immutable Candidate, QualityResult, Pick Target, Conveyor Shadow và PLC readiness. REAL baseline phát XYZ null, `REJECTED/WAITING_FOR_PLC_EXECUTOR`; provisional BOARD/current D400 không được nâng thành target.
- Thêm append-only hash-chained `MotionLifecycleLedger`: CREATED/VALIDATED/REJECTED/RECEIVED/ACCEPTED/EXECUTING/DONE/FAULT/TIMEOUT/UNCERTAIN; restart/dedup/tamper/partial record guards. ACK khác execution/DONE; ambiguous timeout không auto resend.
- Chỉ fixture `SIMULATED_TEST` explicit mới chạy lifecycle simulator. Module không import MC transport, không tạo writer/client/motion command; PLC write/motion/dispatch/source2 luôn false.
- Canonical/Web có read-only Motion Job ID, lifecycle, ACK/execution/completion và blocker; session ghi motion shadow JSONL. Existing Camera owner, PLC read poller, Mailbox V2 ledger/Sequence1, recipe/calibration/encoder states giữ nguyên.
- Contract/PLC executor handoff: `Documentation/MILESTONE2_INTEGRATION_CONTRACT.md`. Chưa có approved executor status/device map nên production path giữ WAITING/BLOCKED. Không Camera/PLC/Launcher/GX/commit.
- Offline closeout: 142 Python PASS +1 expected OpenCV skip, 97 Dashboard DOM PASS, compile/diff check PASS. Một invocation package-style ban đầu có2 helper import errors; corrected tests-path run sạch. Không dùng synthetic PASS làm hardware claim.

## 2026-11-03 — Vision identity handshake redirector hotfix (offline fixed)

- Hardware session `5e4dec92-...` chứng minh launcher gọi đúng `yolo_basler_env\Scripts\pythonw.exe`: wrapper record dùng đúng path; Vision identity/stdout cũng báo `sys.executable` đúng venv. Windows venv redirector tạo child có process image/base executable `Python310\pythonw.exe`; handshake cũ so process image với launch path nên từ chối nhầm và sau đó che rejection thành timeout.
- Identity contract nâng lên `blister-vision-process/v2`, tách `launch_executable`, `base_executable`, `prefix` và `base_prefix`. Launcher chỉ chấp nhận base process image khi mọi field khớp exact approved venv và `pyvenv.cfg home`, cùng token/session, PID/start time và wrapper/child ancestry. Wrong venv, invalid/stale/reused identity vẫn fail-closed; không allowlist đường dẫn user hoặc tên `pythonw.exe`.
- Rejection có evidence nay trả `VISION_IDENTITY_REJECTED` ngay; child exit trước identity và identity timeout được phân biệt. Cleanup vẫn yêu cầu exact owned identity; unowned/stale process không bị kill.
- Offline: ownership10/10 PASS; launcher/GUI/atomic/canonical31 PASS +1 expected OpenCV skip; Vision-env Standalone24/24 PASS. Project Python không có OpenCV nên import Standalone ở environment đó ERROR như dự kiến, rồi suite chạy sạch bằng approved Vision env. Không Launcher/Camera/PLC/hardware start.
- Kết luận `FIXED OFFLINE`; cần operator chạy lại LOCAL_REAL_READ_ONLY thật để xác nhận hardware. PLC write/motion/production dispatch vẫn false/disabled; model/ROI/tracker/Gateway/PLC không đổi.

## 2026-11-03 — Post-hotfix hardware signoff audit remains partial

- Operator báo LOCAL_REAL_READ_ONLY thành công, nhưng workspace không có hardware launcher session mới sau hotfix: `active.json` vẫn là lỗi `5e4dec92-...`; không có system_launcher run mới hoặc identity v2 ngoài `.runtime/launcher-ownership-tests`; ba system_gui log mới nhất là 0-byte test artifacts.
- Hardware artifact gần nhất vẫn là Q4 pre-hotfix launcher `00676249-...`, Canonical `08adbc43-...`, Vision `a854d0ad-...`: 1270frames,1056/1056 MC responses, queue max7/overflow0, terminal STOPPED, write/motion/dispatch false. Bằng chứng này không xác nhận hardware identity v2/cleanup/restart.
- Durable Mailbox Sequence1 giữ terminal `UNCERTAIN_PLC_EPOCH_CHANGED`, ack_valid false, automatic_resend false; không replay/reset. Q4 zero epoch/lease/ACK vẫn cần read-only reconciliation.
- Final signoff `Documentation/WEB_SCADA_DEMO_FINAL_SIGNOFF.md`: HOTFIX HARDWARE PARTIAL, START/STOP/RESTART NOT VERIFIED post-hotfix, source ownership PASS offline/PARTIAL hardware. Handoff contract review được phép; AUTO/write/motion acceptance chưa ready.

## 2026-11-04 — Vision Track ID edge-fragmentation targeted fix

- REAL metadata session `run-20261104T042333452846Z` tái tạo đúng 7 confirmed IDs. Ba suspected continuity breaks đều có 0.94–1.23 s parent dropout và bbox cùng mép ảnh đổi height mạnh; generic recovery geometry từ chối, riêng T4 hết retention1.20s trước detection 26.8ms. Physical sameness vẫn SUSPECTED vì session không lưu image ground truth.
- CAL ROI không reset tracker: cả bảy ID Detection ROI PASS/CAL REJECT và vẫn được track qua nhiều giây. Một `MultiObjectTracker`, VisionSession `dfa58bc0-...`, generation `f828b993-...`; V1.5.3 LOST/robust velocity/duplicate/nested/expiry fixes đều active.
- Thêm edge-clipped recovery bounded và mặc định tắt trong tracker; Standalone bật grace.45s, predicted distance<=60px, IoU>=.50, same edge, robust direction, size ratio.5–2 và giữ mutual-nearest/ambiguity/one-to-one gates. Không thay model, confidence, DET/CAL ROI, camera owner, canonical, PLC hoặc motion.
- Deterministic metadata replay trước/sau: confirmed/new7→4, expired6→3, explicit recoveries0→3; Object UID/Candidate7→4 với one Candidate/UID, released0/write false. Không có ground truth nên false-merge rate/physical count NOT VERIFIED.
- Focused suite 132/132 PASS: Vision104 bằng approved Vision env và Candidate/Gateway28 bằng project env. Report: `Documentation/VISION_TRACK_ID_FRAGMENTATION_20261104.md`. Hardware acceptance còn PENDING: operator chạy read-only 4 vỉ/60–90s, giữ video+session artifacts và xác minh continuity lẫn separation.

## 2026-11-04 — Final inspection decision foundation

- Audited real 5-blister session Vision `12682fa6-...` / Canonical `27380ca1-...`: 3650 frames,335 observations,5 confirmed UIDs/Candidates. The partial blister T00005 kept one UID through edge recovery; a sixth track was a one-frame tentative hypothesis and emitted no Candidate. Exact physical label association remains unverified without marked video/frames.
- Quality Engine no longer uses CAL ROI as a quality visibility gate. It uses explicit Detection ROI/parent clipping evidence, persists per-slot temporal evidence/rejection reasons, and emits one immutable traceable final result with stable dedup identity.
- Added configurable independent pixel Decision Gate and Canonical finalize-on-gate/expiry/session-end lifecycle. No gate geometry/direction is approved, so runtime default is DISABLED; no production coordinate was selected.
- Real replay kept all5 results official UNKNOWN: draft recipe PROPOSED,0 complete accepted frames, no ground truth/accuracy,0 motion eligibility. Web separates live pocket flicker from final inspection and exposes reasons/provenance.
- Offline: core focused82 PASS/1 OpenCV skip, Vision tracking17 PASS, Dashboard97 PASS. Write/motion/dispatch remain false. Report `Documentation/VISION_FINAL_INSPECTION_DECISION.md`; next is one read-only video run at a measured gate using four ground-truthed defect classes.

## 2026-11-04 — Final inspection hardware readiness kit

- Real 5-blister audit:335 confirmed observations,76 fully-visible parent frames,0 frames matching all10 draft slots/policy. Per UID fully-visible=21/18/2/19/16; parent class stays stable. Therefore UNKNOWN comes from both unapproved recipe and insufficient/misaligned slot evidence.
- Measured track motion is -Y (-73.36..-55.20 px/s median). Y520..560 is an operator-review band where all5 confirmed UIDs have nearby fully-visible observations; offline scans produce one crossing/UID. Exact coordinate/hysteresis/max-gap remain null and runtime gate DISABLED. Generated metadata overlay/proposal under `.runtime/final_inspection_readiness/run-20261104T052153127213Z/`.
- Quality guard tightened without a new subsystem: partial-parent temporal evidence no longer requires intact10-slot completeness; unapproved `pocket_wrong` no longer defaults to WRONG_MODEL; approved mapping requires explicit operator-validated class semantics. Gate refuses unknown/stale or changed capture timebase.
- Real replay stays official5 UNKNOWN/0 valid/0 motion; diagnostic is4 UNKNOWN+1 BROKEN for partial UID from13 fully-visible/high-confidence parent frames. No accuracy claim or YOLO ground truth.
- Regression: project core99 PASS/1 expected OpenCV skip, Vision44 PASS, Dashboard97 PASS. Updated acceptance checklist/report `Documentation/VISION_FINAL_INSPECTION_DECISION.md`; no Camera/PLC/Launcher/GX/commit.

## 2026-11-04 — Final inspection slot registration fixed offline

- REAL audit proves fixed parent-normalized centers caused the zero-match result: 44/76 fully-visible frames contained exactly10 pockets, yet fixed complete=0 because pose/perspective shifted/sheared the grid. Exact frame images were not persisted; numerical evidence only, no composite-as-frame claim.
- Added constrained optional `PARENT_LOCAL_AFFINE_2X5` registration and a separate PROPOSED recipe revision. Exact10/same-parent/two-row topology/positive orientation/original residual tolerance remain mandatory; missing/extra/ambiguous/low-confidence evidence fails closed. Original recipe/model/ROI/tracker unchanged.
- Same 3650-frame/335-observation replay: geometry complete 0→22 and accepted 0→17; official remains5 UNKNOWN/quality-valid0/motion0/write0. Diagnostic becomes2 OK (T1/T2),1 BROKEN partial (T5),2 UNKNOWN (T3 detection count/ambiguity; T6 confidence/extra detections). Accuracy and physical label mapping NOT VERIFIED.
- Gate Y540 and band520..560 remain operator-review only and DISABLED. Tests: project101 PASS/1 skip + Vision44 PASS. Report/evidence in `Documentation/VISION_FINAL_INSPECTION_DECISION.md` and `.runtime/final_inspection_readiness/run-20261104T052153127213Z/`.

## 2026-11-04 — REAL video Track ID forensic, no code change

- New 46.528s screen video is conclusively correlated to 1000 run `run-20261104T112224662242Z`: five physical items, five confirmed IDs/Candidates. Two extra IDs are tentative only: partial T4→T5 misses edge IoU by .00948; T7 is a one-frame small parent hypothesis inside the fifth physical blister. No duplicate Candidate/false merge.
- Candidate500 run `run-20261104T111323547793Z` has five confirmed Candidates plus two tentative IDs. T1→T2 reaches next sample at1.352635s, 2.635ms beyond1.35s edge retention despite distance36.48/IoU.62564/sameTOP/motion passing. Same-physical identity and speed correlation remain PARTIAL without synchronized500 video.
- 500 candidate has longer product window58.98s vs37.12s, LOST18 vs12 and11 vs5 dropout episodes, but both allocate7 IDs and confirm5. Slower-residence hypothesis is supported, not proven causal. CAL ROI/Direct H/affine/final inspection do not control identity; edge recovery is active and reduces confirmed fragmentation.
- No source patch. Next evidence is one marked five-blister500 read-only screen capture; only after proof consider one-cadence, confirmed shared-edge association-before-expiry guard. Report `Documentation/VISION_TRACK_ID_500_1000_FORENSIC_20261104.md`.
## 2026-11-04 — PLC AUTO Executor v3 mock contract integrated

- Executor v3/build20261104 được nối vào Motion Job/Web ở mức MOCK/NO_WRITE. Numeric Quality code không truyền thẳng: canonical map tách OK1→PASS_THROUGH, MISSING2→BOX1, WRONG_MODEL quality4→executor3/BOX2, BROKEN quality3→executor4/BOX3.
- Boot snapshot D3180/3181=900,D3182=310,M1302=0 normalize thành PLC_BOOT_HOLD_310/AUTO_NOT_READY; durable job chuyển BLOCKED_NOT_READY hoặc NEEDS_RECONCILIATION, không auto resend/clear/DONE.
- Mock class2 full identity và8 lifecycle events nằm tại `.runtime/auto_executor_v3_mock/run-20261104T132352173094Z`; wire CRC giữ CONTRACT_PENDING, Sequence1 không dùng, write/motion/dispatchfalse.
- Dashboard chỉ hiển thị read-only executor fields; canonical không hardcode operator hardware facts thành live telemetry. 94Python PASS/1 OpenCV skip +97Dashboard PASS. Report `Documentation/WEB_SCADA_PLC_AUTO_EXECUTOR_V3.md`.
- Production vẫn khóa chờ approved device/wire/identity/status contract, timeouts, PLC AUTO Job DONE hardware acceptance và các Vision/recipe/calibration/encoder gates.
## 2026-11-05 — Existing Web SCADA production authority integration (offline)

- Executor target updated to v3 Build 20261105 with real D3701/D3702 little-word
  decoder and explicit SENT/ACKNOWLEDGED/ACCEPTED/EXECUTING/State125/FAULT/
  UNCERTAIN/PHYSICAL_DONE separation.
- Added fail-closed PC authority around the existing Mailbox owner/transport:
  READ, WRITE_AUTHORIZED and MOTION_PERMITTED are independent; manager session,
  loopback UI, launcher machine identity, one-job grant, writer lock, build,
  HOLD310, epoch/lease, journal and production eligibility are revalidated.
- Added coherent read-only reconciliation snapshot coverage and hash-chained
  authority audit. No recovery/PLC write path was executed.
- Existing dashboard gained minimal one-job authorize/revoke controls through the
  authenticated backend; browser still has no MC transport. Launcher default remains
  read-only; `LOCAL_REAL_ONE_JOB` is explicit/local-only and defaults NO_WRITE/NO_MOTION.
- Focused tests: authority/backend 11/11, auth 15/15, MC transport 11/11 and
  dashboard 97/97 PASS; Python/PowerShell syntax PASS.
  Legacy tests needing writes under repo `.runtime` were blocked by WinError 5 ACL.
- Production remains BLOCKED: deployed receiver candidate requires TEST mode/source 1,
  recipes are PROPOSED, machine/TCP calibration is invalid, and live Build 20261105
  readback has not been acquired. See
  `Documentation/WEB_SCADA_TO_REAL_PLC_PRODUCTION_HANDOFF_20261105.md`.

## 2026-11-05 — ONE_JOB launcher handoff và Source2 encoder fixed offline

- Root cause PROVEN: GUI ONE_JOB thiếu Machine ID nên PowerShell từ chối trước session commit; `active.json` READ_ONLY cũ không phải mode fallback. GUI nay chuyển Machine ID, lưu `start_request.json`, và state v3 giữ requested/effective mode cùng startup stage/error/exit evidence.
- Thêm pure Source2 Mailbox encoder 64 word `(D1002,D1003)=(2,2)`, executor class mapping, epoch/lease/sequence/full UUID identity/CRC/commit. LIVE `MailboxWriter` vẫn disabled; không sender production, PLC write hoặc motion.
- One-job grant nay buộc launcher session, Web auth session, Machine ID, Job ID và expiry tối đa 10 phút. HOLD310/recovery hiện tại NOT VERIFIED vì không đọc hardware trong lượt này.
- Evidence hiện lưu: recipe PROPOSED, calibration UNVALIDATED, target invalid, sync chưa hợp lệ; không có eligible REAL_LIVE Job. Verdict BLOCKED.
- Validation: 85 focused Python + 15 auth + 97 Dashboard PASS; PowerShell parse và Python compile PASS. Report `Documentation/FIX_ONE_JOB_SOURCE2_INTEGRATION_20261105.md`.
## 2026-11-05 — ONE_JOB Web/Source2 integration gaps fixed offline; live job blocked

- Session `aad9b646-...` was genuinely ONE_JOB and ran Camera/YOLO/PLC READ, but its terminal state is ERROR at 09:19:32Z from `SNAPSHOT_QUEUE_OVERFLOW_NEWEST_REJECTED`; write/motion/dispatch stayed false. HEADLESS is the intended ONE_JOB camera-owner mode. Canonical preview JPEG/V0 was LIVE while the session ran.
- Dashboard SIMULATION/ENDED came from the selected recorded database collection. `/integration/status` now correlates launcher/runtime/vision IDs and freshness; only a matching active REAL_LIVE session labels the header `REAL / CANONICAL LIVE`, while machine collection source remains separately historical.
- The existing single PLC READ worker now also acquires the approved coherent Executor/HOLD/journal ranges through `MCMailboxUDPExchange`; published Build/state is actual readback, never configured Build. Current stopped-session artifacts did not read those ranges, so physical Build/HOLD remains NOT VERIFIED.
- Added `OneJobProductionSender` on the existing Source2 encoder, `MailboxWriterOwner`, `MCMailboxUDPExchange`, authority callback and durable audit. It performs at most one three-datagram commit transaction, no resend, and accepts only full identity correlation from coherent Executor readback. It was tested only with fake exchange; no PLC write occurred.
- Current blockers: recipe PROPOSED, Quality not final, calibration UNVALIDATED, pick target invalid, encoder-at-capture absent, epoch/lease all zero, no fresh coherent Executor proof, and durable TEST Sequence 1 remains recorded `UNCERTAIN_PLC_EPOCH_CHANGED`. No automatic EMPTY_RECONCILED/recovery.
- Regression: 120 focused Python PASS/1 SKIP, 99 Dashboard PASS, 28 Quality PASS, 18 Q3/Q4/Motion PASS; the three stale Motion fixtures now use Executor `BUILD_ID` and pass. No Camera/PLC/Launcher was started.

## 2026-11-05 — ONE_JOB overflow fixed offline; PLC bridge bootstrap blocked

- Session `aad9b646-...` overflow was caused inside the Canonical consumer: frame 4448 spent 541 ms in preview and 602 ms in status publication (session fsync 495 ms), total 1.173 s; queue 8 then rejected frame 4467. Routine status is now bounded to 0.5 s, and only supervisory JPEG is skipped while queue depth is at least half capacity. Snapshot/UID/Quality/Candidate processing, queue capacity 8, frame freshness and `REJECT_NEWEST_FAIL_CLOSED` remain unchanged; error/terminal status stays immediate.
- Offline validation: 100 focused tests PASS/1 expected OpenCV skip. The slow-fsync fixture processed all 15 snapshots at 10 Hz with zero overflow; the 2.5 s blocked-consumer fixture still overflows and persists its root error. No Camera/PLC/Launcher/write/motion was run.
- Exact current Source2 candidate `FINAL_AUTO_MAIN_SOURCE2_OFFLINE_CANDIDATE.csv` SHA-256 is `7FB9842849DC9F33C9083FF6EB60C42F00BF387685206BB76699CD78677D0ED2`; it expands receiver mode/source validation from `(1,1)` to matching values in `1..2`, but has no native Check/Rebuild, Online Compare or hardware deployment evidence.
- Static Ladder audit proves a bootstrap loop. Legacy intake requires `M899 & M699 & D3195>0 & D3196>0`; MAIN only resets the two bits and initializes both presets to zero. The new `M1336` branch requires Executor `D3703=30..799`, while Executor can leave IDLE only after `M640`; `M640` requires `M540`, generated only from `M854 OR M1336`. Verdict: `BLOCKED_PLC_BRIDGE_BOOTSTRAP`.
- Minimum PLC-specialist correction is a production-only Source2 bootstrap from a valid active identity while Executor is IDLE (`D3703=0`), gated by mode/source 2, AUTO/HOLD/interlocks and approved positive timeout presets, then reuse `M1336 -> M540 -> M511 -> M640`. Keep `M899/M699` TEST-only. Timeout values and their PLC/HMI owner still require measured approval; none were invented.

## 2026-11-05 — Source2 Bridge bootstrap offline working copy (partial)

- Existing generator/candidate now use Source2-only active/AUTO/READY/IDLE/fault/positive-timeout gates and remove post-`M640` Executor identity plus `M899/M699` from `M1336` bootstrap.
- Offline generation/static scan checks PASS: 2379 instructions, SHA-256 `FB2FD55E8D6960A8FBDAEE7204D12851709222F4FD811E6D50A1A3AA9CA2437C`, one `PLS M1336`, one `OUT M540`; native GX, simulator and hardware NOT RUN.
- Remaining proven break: only legacy `M854` stages `D210-D213`; `M1336` does not, while `M511` requires `D210>0`. Therefore this partial candidate still cannot prove the first clean `M640`.
- `D3195/D3196` still initialize to zero and have no positive/approved owner; timer base/presets remain NOT VERIFIED and commissioning stays fail-closed.
- Automatic approval review rejected adding the internal `M1336` staging mapping (`D3185→D210`, `D3110→D211`, `K0→D212/D213`) pending explicit authorization because earlier project constraints prohibit direct D210-D213 writes. No workaround, PLC connection, download, write or motion was attempted.
## 2026-11-06 — GitHub Private curated development checkpoint

- Preflight khớp security audit: branch `master`, base HEAD `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`, 11 tracked modifications, 276 untracked, index rỗng, không có remote; không rewrite history hoặc đụng `refs/codex`.
- Curated local commit dùng message `checkpoint: blister web scada vision gateway development 20261106`: chỉ source Web SCADA/Vision/Gateway/core/database/AI/notifications, reviewed scripts, tests, launcher/root entry points, README, context/progress và `.gitignore`. Đây là development snapshot, không phải production release; không push/tag/remote.
- Sensitive review không thấy private key, service/API token hoặc credential thật. `.env.example` chỉ placeholder. Source MC/Mailbox và one-shot LIVE TEST giữ lại để private review; không chạy và không cấp thêm authority. PLC GXW/PDF/ZIP/binary, DATN handoff, video/model/dataset/database/backup, approval template chưa duyệt, source backup và bulk Documentation để ngoài commit.
- `.gitignore` bổ sung media/model/dataset/run, runtime DB/backup, DATN handoff/ZIP và `*.before_*.py`. Static verification không thực thi source: 201 Python AST, 6 JSON, 6 JavaScript và 3 PowerShell syntax PASS. Camera/Gateway/PLC/database và test có side effect không chạy.
- Hardware/production status không đổi: PLC write/motion/production dispatch không được xác nhận; các acceptance/blocker trước đây vẫn giữ nguyên.
