# Phase 09B — source audit, 2026-10-28

**BLOCKED_MISSING_PHASE09A_SOURCE / LIVE_CAPTURE_PENDING.** Chưa triển khai Job adapter, migration, Object Job Queue hoặc công cụ LIVE xuất Job. Không tuyên bố hoàn thành Phase09B. Người dùng xác nhận Phase08/09A PASS trong phạm vi bàn giao; không chạy lại PLC và không phủ nhận kết quả đó.

## Blocker cụ thể

Checkout hiện tại HEAD `705ecff` (`feat: integrate basler vision live preview into scada`) có nhiều thay đổi chưa commit từ trước. Không tìm thấy các file sau trong repository kể cả ignored/runtime (bảy thư mục TEMP test encoder bị Access denied, không xâm nhập hay đổi quyền):

- `BLISTER_PHASE08_TO_SCADA_HANDOFF_2026-10-28.md`
- `scripts/phase09a_build_jobs.py`
- `phase09a_detections_demo.json`
- `phase09a_jobs.json`
- `MAILBOX_PROTOCOL.md`
- `MAILBOX_V1_6.csv`

Cũng chưa tìm thấy tên tương ứng tại `D:/KhoaHocDoAn/Main!!!`, thư mục attachments của Codex, `C:/Users/TnTT PC/Desktop/ĐỒ ÁN` và `D:/Target_Plan`. Người dùng xác nhận các file ở chatbox PLC riêng, chưa đưa đầy đủ vào repository và sẽ tập hợp tại `Documentation/PLC_PHASE09_HANDOFF`. Hiện chưa thấy thư mục/bộ file này. Không tự tạo schema mới rồi gọi đó là migration Phase09A.

File `PLC_HANDOFF/DEVICE_MAP_V1_6.csv` hiện có là bảng cấp phát PLC, **không phải** `MAILBOX_V1_6.csv` hoặc schema Job. `gateway/plc/result_mailbox.py` hiện có codec V2, `QUALITY` và Sender/Writer chỉ DRY_RUN/SIMULATED; `encode_record` từ chối source thật. `gateway/main.py` đang là ingestion snapshot/product simulation có ghi DB, không phải Object Job Gateway Phase09A. Đây là khác biệt giữa checkout hiện có và bàn giao được nhắc tới; không sửa codec để vượt guard hoặc tự mở transport LIVE.

## Source output đã đối chiếu

| Nội dung yêu cầu | Field/source hiện có | Trạng thái / mapping dự kiến, chưa phải schema Job đã duyệt |
| --- | --- | --- |
| Object UID đầy đủ | `vision/object_contract.py::ObjectLedger.update`, `snapshot.objects[].object_uid` | UUID5 từ JSON `[vision_session_id, tracking_generation, track_id]`; tracker xuất track_id, ledger bọc thành UID đầy đủ. Không dùng frame:index |
| Session/generation | `VisionSession.vision_session_id`, generation mới mỗi Start/Reset; snapshot và object đều chứa hai field | Dedup phải giữ cả ba session/generation/UID, không chỉ T00001 |
| Tracking event | `objects[].event_id`, `event_sequence_id`, `event_reason`, `observed`, `track_state` | Event lặp theo observation là bình thường; không biến mỗi event/frame thành Job mới |
| Frame/BlockID | `snapshot.frame_id`, `acquisition.frame_id`, `acquisition.camera_block_id` | Hai định danh khác nhau; BlockID có thể null, không tự thay bằng frame_id |
| Camera time | `acquisition.raw_camera_ticks`, `tick_frequency_hz`, `timestamp_s`, `clock_id` | Ticks gốc và thời gian tương đối camera; không phải UTC |
| Host arrival | `acquisition.host_acquisition_monotonic_ns` trong LIVE | `live_frames` lấy ngay sau RetrieveResult; không phải exposure hay encoder time. Một số replay cũ không lưu đủ host field, phải giữ null |
| Processing time | `processing_timestamp_utc`, `inference_ms`, `host_acquisition_age_ms` | Tuổi từ arrival tới sau inference, không phải độ trễ từ exposure; cần đo thêm latency tổng adapter/disk |
| Five-class detection | `snapshot.raw_detections[]` và `detections[].detection` | class_name/id, confidence, bbox_xyxy_px, center_px; `model_profiles.py` xác nhận schema V1 năm lớp |
| Parent/track | `snapshot.detections[].track_id` ghép `objects[].track_id` trong cùng frame/session | Phải kiểm tra observed/confirmed và quan hệ một-một; không lấy parent đầu tiên cho mọi UID |
| Pockets | `snapshot.pockets[]`, track pockets/counts, object evidence.latest_pockets/latest_counts | `group_pockets` full bbox nằm trong đúng một parent; AMBIGUOUS/UNASSIGNED giữ riêng. Counts theo frame, không cộng thành số thuốc duy nhất |
| Calibration revision | `calibration_id`, hash file H trong session summary.input_sha256 | ROI PASS không tự nâng calibration PROVISIONAL thành VALID |
| BOARD | `objects[].position.board_mm`, `board_position_valid=false` | Có thể có phép chiếu tạm thời; giữ semantics BOARD, không dùng làm world MACHINE |
| MACHINE/world | `position.machine_mm=null`, `machine_ready=false` | Chưa có MACHINE transform đã nghiệm thu; world_mm cần null nếu định nghĩa MACHINE |
| Encoder sync | object `encoder_at_capture=null`; `vision/encoder_sync.py::associate_capture` là helper offline có guard mapping/epoch/coherence | Không có luồng encoder-at-capture trong VisionSession; không đọc D400 hiện tại để lấp field |
| Quality | raw `quality_status=NOT_EVALUATED`; object `quality_final=null`, `result_code=null`, `quality_status=UNKNOWN`, `decision_status=BLOCKED` | Sau khi có Job contract sẽ giữ class_code null/UNKNOWN, quality_valid=false, reason NOT_EVALUATED |

`VisionSession` chỉ load một model mỗi worker, dùng `analyze_result` → cùng `BaslerBridge.extract_detections` → resolve parent → Detection ROI → MultiObjectTracker → ObjectLedger. Không cần tạo BaslerBridge publisher, YOLO engine hoặc camera thứ hai. Method `BaslerBridge.completed` riêng còn dùng preview V0; không phải đường xuất năm lớp của VisionSession.

Một consumer chỉ gọi `take_latest()` có thể mất frame vì đây là slot preview một phần tử. Adapter tương lai phải lấy mọi snapshot từ worker/persisted history, giữ raw evidence và tham chiếu event, không dựa polling preview để bảo đảm đủ detection.

## IMPLEMENTED / TESTED / ACCEPTED

- Detection năm lớp và parent/pocket association: IMPLEMENTED, có test/source và replay thật lịch sử. Checkpoint trong hồ sơ V1.3 ghi base yolo26n.pt; không nâng dependency hoặc thay weights trong task này.
- Tracker V1.5.3: IMPLEMENTED; 8/8 regression mock hiện tại PASS. Bàn giao multi-object trước đây là PARTIAL, không đồng nghĩa mọi tình huống che khuất/crossing đã ACCEPTED.
- Recipe/registered pocket slots/temporal final quality: chưa triển khai/nghiệm thu final decision. Không suy blister_full=OK hoặc một pocket_wrong=WRONG_MODEL cuối cùng.
- Calibration: PROVISIONAL, MACHINE transform chưa được chấp nhận; encoder sync chưa có mapping hợp lệ để xuất snapshot. Các cờ motion/quality/coordinate/encoder phải tiếp tục false; không có LIVE VALID mới được xác nhận trong task này.
- Mailbox Phase08/09A: PASS theo người dùng, thiếu bộ source/bàn giao tương ứng để đối chiếu; không test lại PLC.

## Artifacts thật còn đủ

Audit `.runtime/phase09b_source_audit/artifact-audit.json` kiểm tra 958/958 hash BMP từ ba manifest, cùng model/H/ROI/manifest hashes. Đây là kiểm tra dữ liệu và log replay đã có, **không phải** chạy mới YOLO hoặc regression adapter.

| Replay lịch sử | BMP / frame log | Confirmed UID riêng biệt | Job Phase09B |
| --- | --- | --- | --- |
| S1 22/10 | 319/319 | 1 | 0 |
| S2 22/10 | 319/319 | 1 | 0 |
| Hai vỉ 23/10, after-replay V1.5.3 | 320/320 | 2 | 0 |

Một object thật từ replay đã được chép nguyên evidence, acquisition và parent detection vào `.runtime/phase09b_source_audit/existing-replay-object-example.json`; UID `edcaecbe-4c3f-585d-98bd-0e80bb422d83` thuộc phiên hai vỉ. Không gán nhãn REAL_LIVE, không giả đây là Job JSON. Track/UID count không phải accepted product count.

Chưa có Job/latency/dropped frames của phiên LIVE Phase09B. Adapter độc lập được kiểm tra bên dưới; số replay không thay kết quả LIVE.

## Hướng triển khai sau khi nhận source (chưa thực hiện)

1. Đọc schema/builder/demo Phase09A và bàn giao; bổ sung version/migration có test giữ compatibility.
2. Dùng event từ ObjectLedger; một Job logic/session/generation/UID, update cùng identity, finalize khi expiry hoặc session close; LOST tạm thời không tạo Job mới. Chốt eligibility và policy cùng schema thật, không nâng thành quality acceptance.
3. Queue PC độc lập receipt cache, capacity/policy rõ ràng, xử lý đầy không âm thầm mất evidence; dedup event và UID; chỉ chuẩn bị boundary vào Gateway, NO PLC WRITE.
4. Công cụ LIVE giữ cùng `single_owner(.runtime/vision_standalone/owner.lock)` trước load model/camera. `select_camera` kiểm tra quyền Control, từ chối Pylon/owner khác, không force-open. Chỉ một VisionSession; cleanup và lỗi log phải được kiểm thử.
5. Chạy mới ba replay đủ artifact, test adapter/migration/dedup/timestamps/validity/error cleanup; xuất jobs/detections/summary/validity và preview. Sau đó bàn giao lệnh PowerShell LIVE có thật để operator chạy; LIVE_CAPTURE_PENDING cho tới khi có session thật.

Không cung cấp lệnh LIVE Job không tồn tại. Lệnh hiện có `run_vision.py` chỉ là Standalone, không được quảng bá là công cụ Phase09B.

## Thay đổi, kiểm chứng, phạm vi giữ nguyên

- Thêm `vision/job_observation.py`, `tests/test_job_observation.py`, báo cáo và artifacts audit; cập nhật context/progress. Không sửa pipeline/session/tracker hiện có hoặc các file bảo vệ.
- 11/11 unit test adapter độc lập + 8/8 regression V1.5.3 PASS (19 tổng). Chưa có test migration/Job Gateway hoặc LIVE để tuyên bố Phase09B PASS. Không chạy PLC/service/DB/camera, không sửa GXW/Ladder/QD75, weights/H/ROI/mailbox, không commit/tag/push.
- Working tree nhiều M/?? từ trước; không quy tất cả cho task. Git status đầu task đã đọc qua tool, status cuối task được lưu trong thư mục audit; diff --check dùng để kiểm tra whitespace, không phải bằng chứng runtime.
- Cần đường dẫn/bộ file Phase09A và bàn giao đã liệt kê để tiếp tục phần triển khai phụ thuộc schema.

## Adapter độc lập đã chuẩn bị sau phản hồi người dùng

`vision/job_observation.py::VisionObservationAdapter.consume(snapshot)` trả `vision-observation-envelope/v1` hoặc None khi retry nguyên vẹn frame gần nhất. Đây là contract observation nội bộ mới, **không phải schema Phase09A/Job** và chưa gắn vào Gateway. Không có job_id, queue, writer, model/camera owner hay I/O. Không sửa VisionSession để chốt integration trước khi có source gốc.

- Chỉ xuất observation parent hiện đang observed + CONFIRMED; tentative/lost/ambiguous/unassigned vẫn được giữ trong raw_snapshot đầy đủ.
- Kiểm tra UID với đúng quy tắc ObjectLedger, session/generation/model/calibration, frame/capture, event sequence/id, parent association và pocket ownership. Reject dữ liệu cũ/xung đột/đổi clock/source/model/calibration/tick frequency; commit state sau khi toàn frame hợp lệ. Đổi generation phải tạo adapter mới.
- Camera ticks và host arrival riêng; LIVE thiếu ticks/frequency/arrival bị từ chối. REPLAY thiếu arrival giữ null. Source REAL_LIVE chỉ khi input từ BASLER LIVE; input replay luôn REAL_REPLAY. Adapter không tự chứng minh provenance bên ngoài bằng nhãn source.
- `class_code=null`, quality_valid=false/NOT_EVALUATED; BOARD projection giữ riêng với validity=false; MACHINE world_mm=null, encoder-at-capture=null, sync UNSYNCHRONIZED và eligible_for_motion=false. Không có đường nâng validity trong adapter này.
- Giới hạn dedup: retry frame cuối giống hệt được bỏ qua; retry frame cũ hơn bị reject, chưa persistent queue/restart dedup hoặc policy Job finalize. Những phần đó chờ schema gốc.
- Đã chạy bản adapter cuối trên 319+319+320 snapshot lưu từ replay thật (không chạy mới model): 175+274+362=811 confirmed observation events, UID riêng theo phiên 1/1/2; 958 retry frame giống hệt được bỏ qua. Không tạo Job, không đếm 811 là số vỉ. File `adapter-replay-report.json` và `replay-1/2/3-observations.jsonl` nằm trong `.runtime/phase09b_source_audit`.
- Test synthetic 11/11 PASS bao gồm identity/association, clock separation, invalid flags, duplicates/stale/generation, missing times, lost/tentative, replay unknown, tick reset/source change. Fixture giả chỉ ở unit test; output replay dùng UID/source gốc.

Bộ Phase09A cần đặt ở `D:/Blister_AI_System/Documentation/PLC_PHASE09_HANDOFF`. Sau khi có file, đọc builder/protocol trước khi migration; tiếp tục Job Queue/CLI LIVE/replay fresh và các kiểm thử còn lại. LIVE_CAPTURE_PENDING, JOB_GATEWAY_MAPPING_PENDING.
