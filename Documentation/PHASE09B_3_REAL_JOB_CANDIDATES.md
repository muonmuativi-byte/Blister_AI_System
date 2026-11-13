# Phase09B.3 — Real Vision Job Candidates

2026-10-29. **REAL LIVE VISION JOB CANDIDATES GENERATED FROM VERIFIED PHASE09A CONTRACT.** Chưa PHYSICAL AUTO READY. Candidate là bản ghi chờ kiểm định; không phải Job đã phát hành hoặc lệnh PLC.

## Source và baseline đã xác minh

- Thư mục thật: `D:\Blister_AI_System\Documentation\PLC_PHASE09_HANDOFF\20261029_bridge`.
- 12/12 SHA256 khớp SHA256SUMS; đọc toàn bộ 12 file. Source `phase09a_build_jobs.py` SHA256 `16c86c51f33ee5e382ff27d6105bd51adb80b93e276c14f5423c130b30d01e82`. Loader pin hash này và chỉ execute đúng bytes đã kiểm tra. Không sửa source/package.
- 22/22 tests bàn giao chạy lại PASS: 5 Phase09A, 17 bridge reference. `phase09a_jobs.json` là output tái tạo; DERIVED.schema.json là schema suy ra, không phải schema LIVE đã nghiệm thu.
- Đọc source Observation/CLI/timing guard, result_mailbox.py, protocol/CSV và kết quả09B.2. PDF Phase12 167 trang khớp hash baseline `886680791a0461d4bd16c24f0b582733e65c83159c5c39ca5c7908c88bc7aa60`; đối chiếu text p140–141/165–167 và ảnh p165–167. Không đọc GXW như thể đã compile, không xác nhận cùng revision với CPU.

## Source triển khai

- `gateway/job_candidates.py`: `JobCandidateAdapter.consume(snapshot)` gọi VisionObservationAdapter hiện có, sau đó gọi source legacy thật để tạo projection và tạo Candidate version `blister-job-candidate/09B.3-v1`. Không transport hoặc địa chỉ PLC.
- `scripts/phase09b_candidates.py`: CLI offline đọc log nguyên vẹn, xuất JSONL Candidate, example, trace và validation/latency. Không camera owner hoặc cờ LIVE. Thư mục output phải mới; lỗi giữa phiên tạo report ERROR, partial artifacts không được phát hành.
- `tests/test_job_candidates.py`:12 tests, gồm multiframe/LOST/recovery, tentative, multi-object/pockets, stable ID qua re-export/generation, malformed evidence, atomic capacity failure, source hash, stale/unknown, V2 rejection và exporter lỗi/đầy đủ.
- Observation/CLI chỉ cập nhật thông báo cũ “missing Phase09A” thành dùng adapter versioned và V2 TEST-only. Không thay normalized detection/tracking behavior.

## Mapping đầy đủ với legacy

Candidate chứa đủ 13 tên field của legacy Job, nhưng **không được đưa toàn bộ Candidate qua schema legacy additionalProperties=false**. `legacy_projection` là đúng object13fields trả về từ source gốc. Candidate có version riêng cho thay đổi ID/status/precision và provenance bổ sung.

| Field legacy | Kiểu/ý nghĩa source gốc | Candidate09B.3 |
|---|---|---|
| job_id | string `frame:index`, index0-based | UUIDv5 từ version + JSON(session,generation,Object UID); không dùng frame. ID legacy chỉ nằm trong projection |
| camera_id | string, mặc định camera_1 nếu thiếu | Dùng nguyên camera clock_id đã ghi; `camera_id_semantics=RECORDED_CAMERA_CLOCK_ID_NOT_SERIAL`. Không bịa serial/camera name |
| frame_id | string | Frame của **first confirmed evidence**; không phải identity vỉ |
| class_name | string không rỗng, không hạn chế enum | Nhãn YOLO thật, cùng `raw_yolo_class`; KHÔNG final quality |
| class_code | null | null; quality_status NOT_EVALUATED, quality_valid=false |
| confidence | số hữu hạn [0,1], round6 | Candidate giữ nguyên float evidence; projection round6 theo source |
| center_px | hai số, tâm bbox round3 | Candidate giữ nguyên evidence; xác minh khớp tâm bbox; projection round3 |
| bbox_xyxy | bốn số hữu hạn, x2>x1/y2>y1 | Nguyên bbox pixel evidence; không đổi thành mm |
| world_mm | null | null, coordinate frame MACHINE; BOARD projection tách riêng và provisional/invalid |
| encoder_count_at_capture | null | null, encoder_snapshot_valid=false; không nhầm với scaled encoder position của mailbox |
| protocol_seq | null | null; Candidate ID không cấp sequence/epoch/lease |
| status | WAITING_FOR_CALIBRATION_AND_PROTOCOL_MAPPER | CANDIDATE_WAIT_VALIDATION; legacy status giữ trong projection |

Root legacy generated_utc/origin/frame_id/queue_capacity_current/job_count/queue_overflow/jobs/plc_write_performed/motion_command_performed chỉ thuộc output batch demo. CLI mới dùng JSONL + validation_report với version và source riêng: generated_utc là export time; source REAL_LIVE/REAL_REPLAY; candidates là số Candidate, released_jobs=0; capacity10000 là giới hạn bộ nhớ exporter fail-closed, **không phải queue PLC**. Không mang cờ demo queue_capacity4 sang motion queue. plc_write_performed/motion_command_performed luôn false.

Field bổ sung: Object UID, session, generation, raw class, final-quality validity riêng, exact Observation, parent/pocket ownership/counts, capture time/ticks/frequency/camera block, host clock provenance, calibration/model provenance, diagnostic timing, evidence file+line, admission BLOCKED. Raw source hash ở validation_report buộc toàn bộ source_lines của trace/example vào đúng input.

## Lifecycle và dedup

Chỉ current CONFIRMED có parent/pocket hợp lệ mới tạo một Candidate. Candidate first-confirmed bất biến; 1UID chỉ có1Candidate, mọi observation tiếp theo được trace `SAME_UID_NO_NEW_CANDIDATE`. LOST/tentative không cấp Candidate; LOST không xóa dedup nên recovery cùng UID không tạo thêm. New session/generation cần adapter mới và có ID khác. Khi hết capacity, toàn frame bị từ chối, không silently evict. Nếu object thứ2 lỗi thì object thứ1 trong frame cũng không được cấp.

`finalize()` chỉ đóng **historical export**, không final quality decision hoặc Job release. Re-export cùng session cho cùng Candidate ID; đây chưa phải durable exactly-once delivery qua nhiều Gateway process. Downstream tương lai cần UNIQUE(session,generation,uid), transaction/journal và payload-conflict policy. Không đồng nhất hai UID khác nhau thành một vỉ vật lý khi tracker đã hết hạn; LIVE này có1UID tentative cũ và1UID confirmed mới.

Các Candidate hiện giữ nguyên `eligible_for_motion=false`. Timing tính lại qua guard09B.2 bằng clock domain khớp; mọi phiên cũ đều TIMING_UNKNOWN vì thiếu metadata/nguồn replay. Diagnostic threshold250ms chưa được nghiệm thu. First-confirmed evidence là lịch sử; future dispatcher phải chọn evidence/quality revision đã finalize, kiểm tra tuổi hiện tại bằng cùng host clock, không dùng freshness Boolean lưu trước đó. Không có đường phát hành motion trong adapter này.

## Kết quả dữ liệu thật

Không chạy lại YOLO/camera. Đọc raw frames và đối chiếu trường Observation đã lưu trong các phiên trước. Không tạo confidence/tọa độ mới.

| Phiên | Frames | Observation confirmed | Ledger UIDs | Candidate UIDs/Jobs | Same-UID suppressed | Nonconfirmed events | Rejected frames |
|---|---:|---:|---:|---:|---:|---:|---:|
| LIVE055358 |307|305|2|1|304|2|0|
| Replay1 |319|175|1|1|174|57|0|
| Replay2 |319|274|1|1|273|21|0|
| Replay3 |320|362|2|2|360|27|0|

Tổng1265frames,1116observations,5Candidates,1111same-UID suppressed,107nonconfirmed events; duplicate-frame retries0, released jobs0. Nonconfirmed là số object-event, không phải số frame hay object bị reject. Source LIVE vẫn REAL_LIVE dù export offline; replay giữ REAL_REPLAY, không đổi thành SIMULATED_TEST.

Candidate LIVE: Job ID `388ec629-4b28-5df0-8181-b4e15a927d27`, Object UID `2885404e-5836-5543-a0a5-6941908293f3`, frame2. Confidence `0.9678547382354736`; center_px `[659.3123168945312,476.6144485473633]`; bbox `[267.9072265625,185.9278106689453,1050.7174072265625,767.3010864257812]`. Capture ticks41967306617 /125000000Hz, relative capture2.988378904s. Các số này trích nguyên evidence thật, chưa là pick TCP.

Artifacts chính tại `.runtime/phase09b3/final/{live,replay-1,replay-2,replay-3}/`: `job_example.json`, `job_candidates.jsonl`, `observation_job_trace.jsonl`, `validation_report.json`. Dùng **final/**; các thư mục export ban đầu bên ngoài final là kiểm tra stable-ID trước khi hoàn tất metadata.

Latency (ms, percentile nội suy rank(n−1)*p):

| Nguồn | Inference P50/P95/P99/max đã ghi | Conversion mới P50/P95/P99/max |
|---|---|---|
| LIVE |83.943 /110.692 /149.081 /2787.662|1.159 /1.283 /1.862 /2.227|
| Replay1 |84.232 /106.175 /146.581 /4341.543|0.732 /0.914 /1.078 /1.281|
| Replay2 |84.378 /120.465 /175.116 /195.599|1.172 /1.311 /1.536 /2.045|
| Replay3 |73.276 /90.718 /113.752 /213.211|1.233 /2.062 /2.178 /2.570|

Conversion là normalize/validate/build/dedup mỗi frame, không gồm JSON đọc/ghi, không đo vòng PLC hoặc realtime deadline. LIVE host-age P50/P95/P99/max94/125/171.04/2843ms;09B.2 đã kết luận outlier trong predict đầu, chưa quy riêng warmup. Không dùng hiệu năng export offline làm motion acceptance.

## Validation và giới hạn

- 22handoff +103project tests = **125 PASS**,0FAIL ở lượt cuối.103 gồm12Candidate+91regression09B.2 (Observation/export/timing/standalone/V153/mailbox).
- 5/5Candidates khớp từng field Observation gốc; stable ID qua hai lần export; encoder V2 thực từ chối cả5. Legacy projection khớp tuyệt đối output source gốc; không chạy generic JSON Schema validator vì runtime không có jsonschema, không cài thêm dependency.
-4/4 TX TEST Seq101–104 từ codec hiện có khớp CSV nguyên64words;4/4 simulator DELIVERED, accepted_count4, source SIMULATED_TEST riêng. Không chuyển real Candidate thành fixture.
- Check bổ sung reference model cho thấy thiếu epoch key và thiếu reserved-word validation; xem proposal bên cạnh. Những trường hợp này **không được tính là acceptance PASS**.
- Hash protected baseline70entries: chỉ Observation status/docstring thay đổi có chủ đích; nguồn handoff, model/H/ROI/tracker/standalone/mailbox/MC/GXW/PDF và session LIVE giữ nguyên. CLI đổi thông báo, không đổi acquisition.
- Test lượt đầu có1fixture retry không byte-identical do timestamp tạo mới và2lỗi Windows temp permissions; đã sửa test dùng lại cùng snapshot và thư mục UUID trong workspace. Lượt cuối125PASS. Không hardware camera/PLC/GX Simulator2, DB, force bit, parameters, commit/tag/push.
- PYTHON_SIMULATOR_PASS chỉ phần TEST transport; GX_SIMULATOR_PENDING, PLC_HARDWARE_PENDING. Candidate creation runnable không có nghĩa real Job được Gateway nhận hoặc AUTO sẵn sàng.

Evidence: `.runtime/phase09b3/{handoff_hashes.json,handoff-tests.txt,regression-tests.txt,validation_all.json,candidate-verification.json,legacy_projection_validation.json,protocol-compatibility-evidence.json,integrity.json,git-status-after.txt,task-source.diff}`. Repo có nhiều dirty/untracked từ trước; diff riêng ghi các source mới và sửa trong task này.

## Chạy công cụ offline

PowerShell tại root; chọn output chưa tồn tại:

```powershell
Set-Location D:\Blister_AI_System
& 'D:/KhoaHocDoAn/Tailieu_Khoahoc/YOLOV11/Folder_TakePic_ToTrain/yolo_basler_env/Scripts/python.exe' -m scripts.phase09b_candidates --frames '.runtime/phase09b_live_observations/run-20261029T055358685286Z/vision/run-20261029T055403741626Z/frames.jsonl' --output '.runtime/phase09b3/operator-review' --max-observation-age-ms 250
```

Mong đợi COMPLETE,307frames,305observations,1Candidate,304suppressed,source REAL_LIVE, released_jobs0, eligible_for_motionfalse, plc_writefalse. Có thể dùng cùng CLI với frames.jsonl của phiên Basler LIVE mới sau khi camera CLI hiện tại đóng phiên; đây là batch export, chưa online dispatcher.

## Một bước operator tiếp theo

Chuyển `Documentation/PHASE09B_3_SOURCE2_BRIDGE_REVIEW.md` cùng Job example LIVE trong final/live cho chat PLC specialist để review migration source2 và các mismatch. Không thử gửi Candidate này vào V2 hoặc Direct Demo.
