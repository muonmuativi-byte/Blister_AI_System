# DATN Source Index

Mốc2026-10-23; paths relative to D:/Blister_AI_System. Hash và kích thước trong SOURCE_MANIFEST.json; tài liệu checkpoint cũ không phải trạng thái nghiệm thu hiện tại. Source code không đóng gói toàn bộ.

| File | Vai trò/nội dung | Tình trạng | Chương |
|---|---|---|---|
| `AGENTS.md` | Quy tắc và safety boundaries | Read from current working tree; no new hardware acceptance | Toàn bộ |
| `PROJECT_CONTEXT.md` | Trạng thái mới nhất, operator reports | Read from current working tree; no new hardware acceptance | Toàn bộ |
| `Documentation/FIX_PROGRESS.md` | Lịch sử sửa/kiểm chứng | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/SYSTEM_ARCHITECTURE.md` | Kiến trúc/HW-R02; có nội dung legacy cần đọc có chọn lọc | Read from current working tree; no new hardware acceptance | 2–3 |
| `Documentation/ELECTRICAL_ARCHITECTURE.md` | Thiết kế điện lịch sử; QD77MS4 legacy không dùng hiện tại | HISTORICAL_DESIGN / partly superseded | 3 |
| `vision/model_profiles.py` | Class schema và pocket association | Read from current working tree; no new hardware acceptance | 4 |
| `vision/tracking.py` | Gate/velocity/lost/expiry | Read from current working tree; no new hardware acceptance | 4 |
| `vision/object_contract.py` | UID và UNKNOWN quality | Read from current working tree; no new hardware acceptance | 4 |
| `vision/encoder_sync.py` | Clock association guards | Read from current working tree; no new hardware acceptance | 4 |
| `vision/standalone_session.py` | Engine/source/session | Read from current working tree; no new hardware acceptance | 4 |
| `vision/basler_bridge.py` | Normalize detection, camera worker interface | Read from current working tree; no new hardware acceptance | 4 |
| `vision/calibration/core.py` | Object points/H/validation | Read from current working tree; no new hardware acceptance | 2,4 |
| `backend/main.py` | API/auth/status endpoints | Read from current working tree; no new hardware acceptance | 4 |
| `backend/realtime.py` | WebSocket transport | Read from current working tree; no new hardware acceptance | 4 |
| `backend/vision_preview.py` | Preview endpoint | Read from current working tree; no new hardware acceptance | 4 |
| `dashboard/index.html` | UI và DigitalTwin placeholder | Read from current working tree; no new hardware acceptance | 4 |
| `dashboard/dashboard.js` | Frontend normalized data | Read from current working tree; no new hardware acceptance | 4 |
| `gateway/main.py` | Simulation business collection | Read from current working tree; no new hardware acceptance | 4 |
| `gateway/plc/factory.py` | REAL guard | Read from current working tree; no new hardware acceptance | 4 |
| `vision/factory.py` | Gateway Vision REAL guard | Read from current working tree; no new hardware acceptance | 4 |
| `gateway/plc/mc_udp.py` | MC codec/read-only path | Read from current working tree; no new hardware acceptance | 4 |
| `gateway/plc/result_mailbox.py` | Wire contract/sender | Read from current working tree; no new hardware acceptance | 4 |
| `gateway/plc/result_mailbox_sim.py` | Offline PLC behavior model | Read from current working tree; no new hardware acceptance | 4–5 |
| `scripts/plc_integration_preflight.py` | Preflight local gates | Read from current working tree; no new hardware acceptance | 5 |
| `scripts/result_handoff_demo.py` | Simulated fixtures101–104 | Read from current working tree; no new hardware acceptance | 5 |
| `tests/test_result_mailbox.py` | Negative regression | Read from current working tree; no new hardware acceptance | 5 |
| `PLC_HANDOFF/b_n_b_n_giao_h_th_ng_plc.md` | PLC programmer claims/IL text, not GXW verification | Read from current working tree; no new hardware acceptance | 3–4 |
| `PLC_HANDOFF/pr_22_10_TEST_GXWtoPC.gxw` | Binary metadata only, network unverified | GXW_LADDER_NOT_VERIFIED | 3–4 |
| `Documentation/VISION_GATE_P1.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_P2_OFFLINE_DEMO.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_P3_ROI.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_STANDALONE_V1.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_STANDALONE_V1_3.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_4_ROI_CLASSIFICATION_CONTRACT.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_5_OFFLINE_SYNC.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_5_DUAL_RECORDING.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_5_TWO_REAL_RECORDINGS.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_5_1_REAL_REPLAY_TIMEBASE.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_5_2_STABLE_TRACKING.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_5_3_MULTI_OBJECT.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_6_RESULT_HANDOFF.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_6_FINAL_MAILBOX_LADDER.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/VISION_V1_6_REAL_INTEGRATION_REVIEW.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/AXIS4_READONLY_DIAGNOSTIC.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/AXIS4_DYNAMIC_OBSERVER.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/AXIS4_BATCH_V15_PREPARATION.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/CAM_CAL_PIXEL_TO_BOARD.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/CAM_CAL_REPRINT_20261015.md` | Báo cáo checkpoint theo tên; giới hạn/ngày trong file | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/V1_6_PLC_PATCH_PACKAGE/DATA_TEST_SYMBOLIC_IL.txt` | Patch/readiness thiết kế chưadownloadready | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/V1_6_PLC_PATCH_PACKAGE/mailbox-word-audit.csv` | Patch/readiness thiết kế chưadownloadready | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/V1_6_PLC_PATCH_PACKAGE/PATCH_PLAN.md` | Patch/readiness thiết kế chưadownloadready | Read from current working tree; no new hardware acceptance | 4–6 |
| `Documentation/V1_6_PLC_PATCH_PACKAGE/REAL_PLC_TEST_READINESS.md` | Patch/readiness thiết kế chưadownloadready | Read from current working tree; no new hardware acceptance | 4–6 |
| `.runtime/vision_v151_real_replay/run-20261022T054103274187Z/real_replay_summary.json` | Benchmark inferenceS1/S2 | Read from current working tree; no new hardware acceptance | 5 |
| `.runtime/vision_v152_stable_tracking/run-20261022T105530035719Z/verified-metrics.json` | Verified single-object metrics | Read from current working tree; no new hardware acceptance | 5 |
| `.runtime/camera_calibration/reprint/P1-A-20261016-132546/controls-20261016-134217/physical-validation-DIAGNOSTIC-20261016-151552.json` | Physical diagnostic rawresult | Read from current working tree; no new hardware acceptance | 5 |
| `.runtime/plc_integration_preflight/run-20261023T093816952244Z/result.json` | Preflight result | Read from current working tree; no new hardware acceptance | 5 |
| `.runtime/vision_v153_multi_object/run-20261023T040901932067Z/capture-audit.json` | Audit capture2vỉ | Read from current working tree; no new hardware acceptance | 5 |
| `.runtime/vision_v153_multi_object/run-20261023T040901932067Z/full-final-stats.json` | Final2UID stats | Read from current working tree; no new hardware acceptance | 5 |
