# Phase09B → Phase12 — runnable observation, Job mapping blocked

2026-10-29. **VISION OBSERVATION RUNNABLE / JOB_GATEWAY_MAPPING_BLOCKED / LIVE_CAPTURE_PENDING / PHYSICAL AUTO MOTION GATED.** Không gọi toàn chuỗi Job→Phase12 là hoàn thành.

## Baseline đã đối chiếu

Bộ đúng: `PLC_PHASE12_HANDOFF/PHASE12_INTEGRATION_INPUT_2026-10-29/`, gồm bản giao `BLISTER_PHASE12_TO_WEB_SCADA_HANDOFF_2026-10-29.md`, `pr_29_Phase12.gxw`, `pr_29_Phase12.pdf` và `README_FIRST.md`. Đã đọc Markdown, trích167trang PDF, xem ảnh p165–167 và truy tìm reference D210/M510/M540, receipt slots, M520/M522/M601. Không chỉnh GXW hoặc chạy GX Works2/Simulator2. Hash source lưu tại `.runtime/phase12_integration_audit/protected-hashes.json`.

Đã tìm trong project/source/handoff, không thấy:

- `phase09a_build_jobs.py`
- `phase09a_detections_demo.json`
- `phase09a_jobs.json`
- `MAILBOX_PROTOCOL.md`
- `MAILBOX_V1_6.csv`

README của chính bộ Phase12 xác nhận thiếu năm file này. Vì vậy chưa thể xác minh Job schema/migration/ID/class/units/finalize semantics. Không tạo schema thay thế, không xuất Job JSON giả, không remap REAL observation thành TEST fixture. `objects_summary.json` là tổng hợp observation theo UID, **không phải Job Queue**. Job tạo=0. Source Gateway hiện tại `gateway/main.py` còn là simulation ingestion/DB; `gateway/plc/result_mailbox.py` TEST-only và V2 codec giữ nguyên.

## Công cụ mới chạy được

`scripts/phase09b_observations.py` tái sử dụng nguyên `VisionSession`, model loader, MultiObjectTracker V1.5.3, ObjectLedger và `VisionObservationAdapter`. Không sửa model/H/ROI/calibration/tracker/session/mailbox. Thêm test `tests/test_phase09b_observations.py`.

Trước: có adapter thuần trên snapshot, chưa có CLI điều phối camera/replay và đóng gói output. Sau: CLI có DRY_RUN mặc định, fresh replay, export log đã lưu, LIVE do operator xác nhận. Khóa cùng `.runtime/vision_standalone/owner.lock` trước khi load model/camera; SDK `select_camera` từ chối Pylon/owner khác và không force-open. Không có import/call PLC writer trong utility.

LIVE chạy một worker, mặc định30giây tính từ trạng thái RUNNING đầu tiên; nếu chưa có frame sau120giây thì yêu cầu dừng. Stop/Ctrl+C chờ worker đóng camera trước khi nhả khóa. Frame timeout/cleanup/source error không trở thành COMPLETE. Export có CANCELLED/ERROR/NO_FRAMES; không bỏ qua partial JSONL hoặc summary-capacity overflow (giới hạn diagnostic10000UID, không phải queue PLC). Hard kill có thể thiếu summary; raw VisionSession log đã ghi vẫn còn, không tự tuyên bố hoàn tất.

**Export observation chạy sau khi session đóng**, từ toàn bộ frames.jsonl đã flush; không lấy dữ liệu từ slot preview có thể mất frame. Vì vậy đây là capture/export batch, chưa phải online job dispatcher có deadline. Không thêm consumer/camera/YOLO thứ hai. Preview cuối chỉ là lịch sử, không dùng để đếm.

Output `.runtime/phase09b_live_observations/run-<UTC>/`:

| File | Nội dung |
| --- | --- |
| `observations.jsonl` | Một envelope/frame, observations confirmed và reference dòng evidence; đầy đủ UID/session/generation/track/frame, capture/host timestamps, parent/class/confidence/bbox/center, pockets và validity |
| `detections.jsonl` | Snapshot đầy đủ mỗi frame, raw năm lớp, unassigned/ambiguous, association, camera clock/BlockID, model hash/processing diagnostics |
| `objects_summary.json` | Một entry mỗi UID, số observation và latest confirmed **HISTORICAL_NOT_CURRENT**, `is_job=false` |
| `session_summary.json` | Frames/UID/events, duplicate frames, skipped BlockID/unknown, inference total/max, host-arrival age max, source status, export time, Job=0 |
| `validity_report.json` | quality/coordinates/encoder/motion=false, nguyên nhân, Job mapping blocked, GX/PLC integration pending |
| `vision_status.json`, `vision/run-*/` | Trạng thái worker, frames/object-events/summary nguồn của VisionSession |
| `preview_last_historical.png` | Overlay cuối nếu có; lịch sử, không camera stream hiện tại |
| `run_error.json` | Lỗi trước khi có log hoặc lỗi orchestration; không giả tạo artifact thành công |

Camera `raw_camera_ticks`/frequency/clock_id và host `host_acquisition_monotonic_ns` được giữ riêng. BlockID null giữ null. Skipped BlockIDs là frame không xử lý, không tự kết luận network packet loss. Tuổi host arrival→inference end không phải exposure latency. Không đọc D400 hiện tại.

Quality: `class_code=null`, `quality_valid=false`, NOT_EVALUATED. BOARD projection có thể giữ chẩn đoán PROVISIONAL, board_position_valid=false; `world_mm=null` nghĩa MACHINE, machine_coordinates_valid=false. Encoder-at-capture=null, encoder_snapshot_valid=false, UNSYNCHRONIZED. Không lấy blister_full=OK hoặc pocket_wrong của một frame thành final quality.

UID thật do ObjectLedger bọc track thành UUID5 từ session/generation/track, nằm ở snapshot.objects[].object_uid. Fresh replay có session/generation mới nên UID khác log cũ là đúng; không gọi đó là identity switch. Logical Job finalize/dedup/restart persistence và PC queue vẫn chưa triển khai vì schema thiếu. Adapter hiện dedup retry frame cuối, reject stale/conflicting event; không thay thế transaction dedup của Gateway.

## Lệnh PowerShell

Chạy từ `D:\Blister_AI_System`, dùng Python của môi trường Vision hiện có. Default kiểm tra chế độ, không mở camera/model/network:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m scripts.phase09b_observations
```

**Một hành động operator tiếp theo:** sau khi đóng/release Standalone và Pylon, giữ nguyên setup camera và không bật chuyển động chỉ để thử, chạy capture observation30giây:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m scripts.phase09b_observations --live --confirm-camera-free --seconds 30
```

Lệnh này tạo **observation thật, chưa tạo Job**. Sau Stop/capture hết thời gian sẽ xuất JSONL/summary. Kết quả mong đợi state COMPLETE, source REAL_LIVE; số UID có thể0 nếu không có parent đủ điều kiện, không tự bịa vật. Cờ calibration/quality/sync/motion vẫn false. Nếu busy/setup lệch/hash lệch, utility báo ERROR và không đổi settings. Không yêu cầu kiểm lại PLC PASS. LIVE_CAPTURE_PENDING tới khi operator chạy và có log thật.

Fresh replay cùng pipeline đã chạy bằng `--replay --reference-summary <summary.json>`; export log đã lưu dùng `--frames <frames.jsonl>` (không chạy YOLO/camera). Reference mặc định là summary replay hai vỉ23/10; config đối chiếu hash model/H/ROI/manifest và camera settings từ bản này. Không tự sửa file khi mismatch.

## Kết quả kiểm chứng task này

| Dữ liệu | Fresh inference frames | Confirmed observation events | UID | Event trùng | Job |
| --- | ---: | ---: | ---: | ---: | ---: |
| S1 319BMP |319|175|1|0|0|
| S2 319BMP |319|274|1|0|0|
| Hai vỉ320BMP |320|362|2|0|0|

958frame thật được chạy lại YOLO→tracker→ledger→adapter→artifacts; raw detections giống hệt baseline lưu trước, source REAL_REPLAY. Tổng811events không phải811vỉ. Frame skips0 trong replay tuần tự không phải LIVE throughput. Inference total S1≈32.06s/S2≈28.43s/2vỉ≈24.20s, có cold inference S1 max≈4.34s; đây là PC replay timing, không camera-to-motion latency. Không có source host-arrival age hợp lệ cho replay để tuyên bố sync.

Artifacts dưới `.runtime/phase12_integration_audit/fresh-1/`, `fresh-2/`, `fresh-3/`; `verification.json` xác nhận raw detection/invalid flags/duplicates/hashes. Mẫu observation thật: `.runtime/phase12_integration_audit/real-replay-observation-example.json`, UID `d781ba28-5be8-5179-a857-7b2e30b95624`, kèm đường dẫn source. Không xuất Job JSON do chưa xác minh schema/lifecycle.

53tests PASS:11runner/export/ownership/duration/cancellation +11adapter +31mailbox simulator. Không PLC/socket thật; mailbox tests dùng guard mock. Các test timeout trước/sau accept, same/conflicting duplicate, READY false, queue full, reset/reconnect, unknown/invalid geometry đều PASS trong **simulator hiện có**; chưa có simulator execution-BUSY của Phase12 hay mapping REAL Job để nghiệm thu phần đó.

Demo TEST hiện có `scripts.result_handoff_demo --simulate`:4/4 DELIVERED, accepted_count4 tại `.runtime/result_handoff/SIMULATED-20261029T053735720346Z`. Các UID/quality ở đây là **SIMULATED_TEST fixture**, không bắt nguồn camera, không giả thành Job REAL. PYTHON_SIMULATOR_PASS áp dụng Mailbox TEST riêng; không tự đổi source REAL thành SIMULATED_TEST để encode_record chấp nhận.

- **GX_SIMULATOR_PENDING cho tích hợp này**. Ghi nhận operator báo vòng một Job108/class2 PASS trước đó; Codex chưa chạy GX Simulator2 và không nâng thành multi-job acceptance.
- **PLC_HARDWARE_PENDING / LIVE_CAPTURE_PENDING**. Không kết nối PLC, không force M510/M540/M699/M670, không fake QD75 DONE.

## Đường nối Phase12 và phần chưa hoàn thành

Xem `Documentation/PHASE12_BRIDGE_PATCH_SPEC.md`: bảng tương thích, evidence theo trang và specification bridge cho nhóm PLC. Không thấy mailbox accepted→Direct staging/trigger trong PDF; receipt capacity4 không chứng minh execution queue/PC queue capacity4. D27020 completion giả lập chưa có rung tự chuyển D20040; M520 vẫn riêng. ACK data acceptance, Job DONE và Motion DONE phải tách.

Chưa hoàn thành: schema/migration Job Phase09A; một logical Job/UID finalize/dedup; PC queue/backpressure; bridge staging/trigger/done; multi-job/BUSY execution tests; REAL LIVE capture và camera→encoder/MACHINE/TCP/quality acceptance. Không coi values100/50 trong Direct Demo là mm thật. Auto motion bị chặn bởi các điều kiện này và commissioning/safety/real axis feedback còn thiếu trong bàn giao.

Git: giữ nguyên dirty/untracked thay đổi từ trước; chỉ task này thêm CLI, tests và hai báo cáo, cập nhật context/progress. `git-status-before.txt`, `git-status-after.txt`, `git-diff-check.txt` trong thư mục audit để đối chiếu; hash source/model/calibration/ROI/mailbox/GXW/PDF bảo vệ không đổi. Không commit/tag/push.
