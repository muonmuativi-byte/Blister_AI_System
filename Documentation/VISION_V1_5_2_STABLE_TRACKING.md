# V1.5.2 — Stable Object UID: kiểm chứng replay thật

2026-10-22. Chỉ offline; không camera/PLC connection, không motion, không thay mailbox V1.6.

## Kết quả chính

Đã chạy lại YOLO thật qua **VisionSession hiện có** trên 319 + 319 BMP. Raw detections
trùng hoàn toàn baseline V1.5.1 ở cả 638 frame; không đổi model, conf0.40, imgsz960,
CPU, H hoặc Detection ROI. Mỗi session giữ **1 track / 1 Object UID / 1 confirmed track**.

| Chỉ tiêu | S1 trước → sau | S2 trước → sau |
|---|---:|---:|
| BMP thật | 319 → 319 | 319 → 319 |
| Track/UID | 3 → 1 | 1 → 1 |
| LOST transitions (không phải ID switch) | 7 → 7 | 25 → 3 |
| Expired trong phiên | 2 → 0 | 0 → 0 |
| Parent observations dùng được | 177 → 177 | 207 → 276 |
| Full/partial pairs xử lý temporal | 0 | 69 |
| BOARD observations hợp lệ theo guard | 0 | 0 |
| Crossing diagnostic y650 hướng lên | 0 | 1 |

Ảnh contact tại các đoạn mất detection và trajectory cho thấy một vỉ trong mỗi phiên,
chuyển động pixelY giảm. Ở S1 frame236–257 vỉ vẫn hiện trong ảnh, không có bằng chứng
rời FOV rồi quay lại. Đây là kiểm tra hình ảnh tại các mốc/gap, chưa phải annotation
physical-ID đầy đủ từng frame. Hai session có UID riêng; không kết luận có phải cùng
một vỉ được operator dùng lại giữa hai phiên. Track không phải Product ID toàn cục.

S1 có 2 fragmentation trong baseline phù hợp với quan sát vỉ liên tục; sau thay đổi
không còn fragmentation trên trajectory này. Không gọi 2 fragmentation là 2 ID switches
giữa hai vật thật. False merges/multi-object ID switches chưa có ground truth thật để
đo; không công bố tỷ lệ 0% chỉ vì dữ liệu hiện tại có một vỉ.

## Nguyên nhân và ablation

S1 T1 trước đây frame87–179, T2 frame187–236, T3 frame257–318.

- Frame187: dt từ last detection 0.25165296s; vận tốc hai bbox trước đó là
  (+408.902,+40.178) px/s, không phù hợp trajectory nhìn thấy hướng lên. Predicted
  distance106.377px vượt gate100. Size ratios1.035/1.143 vẫn đạt; predicted IoU0.631.
  Đây là jitter tâm bbox làm extrapolation sai, không phải size gate hoặc ROI.
- Frame236→257: mất detection0.660589016s vượt expiry0.6s. Ảnh ở240/245/250/255
  vẫn thấy vỉ. Capture dt liên tục31.456616–31.456624ms, không có source frame gap.
- S2:69 frame có hai parent full/partial gần trùng cùng vị trí; guard cũ defer cả hai.
  Không phải69 vỉ mới hoặc69 ID switches.
- Detection ROI loại0 parent cả hai session. Calibration ROI reject vẫn giữ nguyên;
  đây không phải lý do pixel tracker mất ID. Bbox nhiều frame chạm mép ảnh: tâm bbox
  là tâm phần nhìn thấy, không phải landmark/TCP cố định.

| Candidate cùng cached detections thật | S1 UID/LOST/expired | S2 UID/LOST/expired |
|---|---|---|
| Baseline velocity2points, expiry0.6 | 3/7/2 | 1/25/0 |
| Robust velocity, expiry0.6 | 2/7/1 | 1/25/0 |
| Robust velocity, expiry0.9 | 1/7/0 | 1/25/0 |
| Thêm temporal parent resolution | 1/7/0 | 1/3/0 |

Không tăng gate100px. Dùng median các pairwise slopes từ tối đa8 observations, dt
tối thiểu0.05s để giảm jitter một frame; timestamp thực của processed frame được dùng.
Standalone dùng expiry0.9s, đủ cho dropout quan sát0.661s và khoảng lấy mẫu ~0.094s
ở cadence11FPS. Đây là diagnostic policy cho dữ liệu này, chưa là operating envelope
high-speed. Generic TrackingConfig vẫn mặc định0.6s; Standalone cấu hình rõ0.9s.
Timeout dài hơn có thể tăng nguy cơ nhận nhầm vật thay thế; cần test nhiều vỉ thật.

Giữ mutual-nearest và ambiguity margin8px, size ratio[0.5,2], không thêm adaptive gate
để tăng số match. IoU/dt/velocity/size được ghi vào nearest-candidate diagnostics.
IoU dùng cho temporal duplicate evidence, không tự làm hard gate cho mọi bbox bị clipping.
Chưa có covariance/uncertainty đã hiệu chuẩn; không coi gate100px là độ chính xác dự đoán.

## Phân biệt confidence và mất parent

Audit riêng các frame không có parent ở conf0.40, chạy YOLO conf0.05 **chỉ diagnostic**:

| | S1 | S2 |
|---|---:|---:|
| Không parent ở0.40 |142|43|
| Có parent proposal khi hạ xuống0.05 |45|43|
| Vẫn không parent ở0.05 |97|0|

Proposal yếu không chứng minh đó là vật thật; không dùng chúng để fit tracking hoặc
quality. Ngưỡng production vẫn0.40. Không suy diễn model hoàn toàn không có response
khi chỉ biết không trả box trên ngưỡng. CSV từng frame ghi đúng nhóm evidence;
JSON low-confidence giữ bbox/class/score để review.

## Parent evidence và pocket ownership

Chỉ coi là duplicate hypothesis khi hai box khác class full/partial, IoU≥0.90,
đã có đúng một track gần đây CONFIRMED cùng khớp cả hai (predicted IoU≥0.60),
không có competing track hoặc parent thứ ba. Chưa có track, hai parent không đủ giống,
hoặc cạnh tranh thì giữ AMBIGUOUS. Một hypothesis chỉ được association lại track đã
chứng minh temporal, không được tạo track mới tùy ý.

Representative là bbox có confidence cao hơn, không union/biến dạng bbox. Giữ nguyên
raw detections và cả hai normalized parent evidences; ObjectLedger tích lũy cả
blister_partial lẫn blister_full. PARENT_CLASS_CONFLICT và quality UNKNOWN/BLOCKED
vẫn tồn tại. Không mất evidence BROKEN, không triển khai final quality mapping.
Pocket được group lại trên parent hypotheses bằng quy tắc full bbox trong đúng một
parent; ambiguity/unassigned không được ép vào vỉ. V0 đi qua nhánh cũ, không fuse.

Hạn chế: hai vỉ thực che gần như hoàn toàn nhau có thể giống duplicate hypotheses.
Temporal geometry không thể bảo đảm physical identity trong tình huống này; cần dữ
liệu thật/annotation và không mở handoff khi còn bất định.

## Crossing event — diagnostic, không phải PICK

API `DiagnosticCrossing` trong object_contract; key=session/generation/object_uid.
Line y650, x95..1210, hướng pixelY giảm, hysteresis±8px, max observed gap0.35s.
Cấu hình nằm trong Detection ROI hiện có, không chỉnh ROI file. Chỉ nhận CONFIRMED,
observed, Detection ROI PASS, không clipping; gap quá dài bỏ trạng thái armed.
Một UID tối đa một crossing; LOST ngắn không đếm lại. Hai UID có state riêng.

Line y700 thử đầu tiên không phát event vì bbox còn clipping khi arm: không nới guard.
Chọn y650 để vỉ S2 hiện đủ trước/sau line; đây là đề xuất theo ảnh cần operator review,
không phải camera→PICK boundary. S1 tâm vỉ chưa tới650 nên0 event đúng phạm vi.
S2 một event frame222 tại capture-relative6.983369640s. Đây là observation đầu tiên
vượt hysteresis, không timestamp giao line nội suy, không đồng bộ PLC/encoder.
Default GUI chưa cấu hình line (`None`); runner offline cấu hình650 rõ ràng.
Reset generation tạo namespace mới; không bảo đảm không đếm cùng vật vật lý nếu
operator reset khi vật vẫn trong FOV. Không dùng crossing làm PLC transaction.

## Throughput / latest-frame

Adapter hiện có dùng GrabStrategy_LatestImageOnly; một worker inference, một preview
slot. Không thêm camera owner/thread hoặc queue frame vô hạn. Camera BlockID gaps
đã được ghi ở item.skipped_blocks; nay expose rõ per-frame và tổng/unknown trong summary.
Tracker nhận camera timestamp của frame thực sự đưa vào YOLO, không inference timestamp.
Host acquisition age là arrival→inference-end, **không phải exposure age**; chưa có
camera↔host mapping/encoder freshness. Không suy ra backlog camera chính xác từ age đó.

| Hiệu năng lượt replay cuối | S1 | S2 |
|---|---:|---:|
| Capture source FPS |31.7898|31.7898|
| Mean inference ms |86.179|74.052|
| p95 inference ms |103.826|82.793|
| Inference FPS |11.604|13.504|
| Warm inference FPS |12.975|13.556|
| Cached tracking+ledger mean ms |0.908|2.649|

Các phép đo CPU phụ thuộc warmup/load, không phải benchmark kiểm soát cho tốc độ
LIVE. Lượt replay đầu sau sửa cũng cho ~12.32/12.01FPS; không khẳng định tăng FPS do
tracking. Inference chậm hơn capture, cần bỏ frame thay vì xử lý backlog cũ.

SIMULATED LIVE CADENCE11FPS: lấy latest frame theo timestamp nguồn, service time giả
1/11s;112/319 processed,207 skipped mỗi session, max processed dt0.094369864s.
Cả hai vẫn1UID; LOST S1=5,S2=0; crossing0/1. Không coi LOST ít hơn do downsample là
detector tốt hơn. Capture timestamps vẫn thật; **schedule/CPU service time là simulated**.
Không mô phỏng mọi load spike, SDK buffer/driver hoặc exposure delay. Chưa LIVE hardware PASS.

## Files, tests và reproduce

Sửa4 module hiện có: tracking.py (+78/−4), offline_board_demo.py (+2/−1),
standalone_session.py (+22/−4), object_contract.py (+57/−1), so với snapshot đầu task.
Thêm runner offline `scripts/verify_stable_tracking.py` và12tests `tests/test_vision_v152.py`.
Không tạo tracker/Vision Engine khác. Update tài liệu này, context và FIX_PROGRESS.
Task-specific diffs ở output; `git diff --stat` không bao gồm các file còn untracked.

**247 focused PASS /0FAIL/0SKIP**:168 Vision/calibration/ROI/capture/sync/dual-recorder
với VisionPython3.10;79 MC/mailbox/Axis4 với project venv. Calibration39 tests giữ PASS.
12 tests mới: jitter, class changes, temporal duplicates, unproven overlap, close objects,
competing tracks, recovery/expiry, slow cadence, crossing dedup/multiplegeneration,
tentative/gap/wrongdirection, ROI/clock reject. Tests cũ bổ sung Reset UID, multipletracks,
ROI enter/exit, irregulartimestamp, pocketownership và Start/Stop. Hardware adapters mocked.

Lần discover rộng `test_vision*.py` ban đầu có8 import errors do env Vision thiếu
FastAPI/Pydantic/psycopg2 của Backend. Không cài thêm dependency hoặc đổi Backend;
đã chạy lại đúng focused modules trong đúng env như trên. Không công bố toàn bộ repo tests PASS.

Windows PowerShell, lệnh tự chứa đã chạy thực tế từ project:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -B -m scripts.verify_stable_tracking
```

Output chính: `.runtime/vision_v152_stable_tracking/run-20261022T105530035719Z/`.
S1-overlay.mp4/S2-overlay.mp4 đã đọc lại đủ319frame mỗi video. comparison.json,
verified-metrics.json, per-frame-cause-audit.csv, confidence audit, per-session
frames.jsonl/object-events.jsonl, crossing-events.json, SIMULATED-LIVE-11fps.jsonl
giữ evidence. Runner tái tạo core replay/benchmark/video; confidence0.05 audit bổ sung
được chạy riêng, không phải threshold của runner.

Model/H/ROI/manifest hashes đối chiếu baseline;638BMP kiểm tra manifest/hash trước
replay, frame size1280×960 và ticks/BlockID được verified_manifest kiểm tra.
Mailbox/MC/encoder/H/ROI hashes so đầu task không đổi. HEAD705ecff, không stage/commit;
giữ nguyên tất cả artifact cũ. Không truy cập PLC/camera, không thay Ladder/parameters.

## Điều kiện còn thiếu / một hành động operator

Chưa có chuỗi nhiều vỉ thật gần nhau, che khuất, đi vào/ra đồng thời, đổi hướng hoặc
vật thay thế trong dropout; chưa nghiệm thu recovery0.9s cho tốc độ sản xuất. Chưa có
physical ground truth đầy đủ để đo IDF1/ID-switch/false-merge rate. Không tự gán0.
Không có accepted MACHINE/TCP/calibration/time sync: machine_ready=false,
calibration_valid=false, encoder_at_capture=null, pick_target=null.

**Một hành động tiếp theo:** cung cấp một chuỗi Basler bằng recorder hiện có với
hai vỉ phân biệt được, cùng hiện trong FOV và có lúc gần nhau, kèm mô tả thứ tự/vỉ nào;
operator tự quản lý vận hành an toàn. Chưa cần sửa PLC hoặc chạy mailbox.

**VISION V1.5.2 STABLE OBJECT UID — REAL REPLAY VERIFIED cho hai phiên một vỉ đã kiểm tra;
MULTI-OBJECT REAL ACCEPTANCE PENDING.**
