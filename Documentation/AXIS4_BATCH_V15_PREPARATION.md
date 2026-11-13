# Axis4 A/B/C batch verification và V1.5 design draft

2026-10-21. Read-only offline analysis; không PLC/camera/motor access.

## Evidence thực

Tìm thấy3sessions, mỗi phase đúng1session,12files; không trộn session:

| Phase / thư mục thực | Session identity từ clock_id |
|---|---|
|A / JOG+|20261021T111645512535Z-a151ef60|
|B / JOG-|20261021T111828404531Z-13a212c8|
|C / Conveyor_run_auto|20261021T111930899039Z-1f7969f5|

Tên C thực tế dùng underscore, không phải `Conveyor run auto`. session.json
không có session_id độc lập: đối chiếu HOST_SESSION trong các rows, timestamp,
mode dynamic, request/config và toàn bộ nội dung giữa các file. Không suy ra
identity chỉ từ tên folder. Mỗi result COMPLETE/20rows, JSONL bằng JSON, mọi field
CSV khớp; decode60rawresponse bằng MC parser có sẵn khớp raw/mm; request0401
D400+2words khớp config; indices0..19, clock mỗi session duy nhất, timestamps tăng.
Không dùng phiên SOCKET_ERROR cũ. Hash12sourcefiles được lưu và đối chiếu sau phân tích.

Artifact: `.runtime/axis4_encoder/batch_verification/run-20261021T112533735964Z/`
gồm analysis.json (full rows/statistics/source hashes), position-speed.png/svg,
source-preservation.txt và bản báo cáo này. Script phân tích một lần nằm tại
`batch_verification/analyze_batch.py`, không phải transport/observer mới.

## Bảng kết quả

|PHASE|SAMPLE|MC PASS|START mm|END mm|DELTA mm|DIRECTION|SPEED sơ bộ|CONCLUSION|
|---|---:|---:|---:|---:|---:|---|---|---|
|A JOG+|20|20/20|14.4026|25.4663|+11.0637|T+ chủ đạo|~+3.334mm/s (~200mm/min)|DYNAMIC_DIRECTION_PASS|
|B JOG−|20|20/20|25.4663|15.6530|−9.8133|T−|~−3.331mm/s (~−200mm/min)|DYNAMIC_DIRECTION_PASS|
|C RUN|20|20/20|15.6530|15.6061|−0.0469|không chuyển động liên tục một chiều|không xác định tốc độ chạy đều|CONTINUOUS_RUN_NOT_VERIFIED|

MC_TRANSPORT_PASS cả3,endcode0000,0reportederrors/timeouts,0missingindices,
0interval>1s. Không tuyên bố network không bao giờ drop; chỉ không thấy trong
60requests. validity=false/machine_ready=false không phải lỗi MC.

| Thống kê | A | B | C |
|---|---:|---:|---:|
|Raw initial/final|144026/254663|254663/156530|156530/156061|
|Raw min/max|144026/254664|156530/254663|156059/156530|
|Position min/max mm|14.4026/25.4664|15.6530/25.4663|15.6059/15.6530|
|Tổng abs(delta sampled),mm|11.0639|9.8133|0.0511|
|Delta positive/negative/zero|7/1/11|0/7/12|6/8/5|
|Interval min/median/max,ms|500.102/500.415/500.651|500.057/500.327/500.505|500.097/500.434/500.646|
|RTT median/mean/max/p95,ms|3.248/3.862/8.817/6.392|3.605/4.392/9.415/8.973|3.777/3.843/6.845/5.239|
|Host monotonic first/last start,s|23089.7885814/23099.2959841|23192.6796482/23202.1855613|23255.1727408/23264.6800621|

p95 linear interpolation rank(n−1)*.95; population stddev trong JSON. Tổng
abs(delta) là biến thiên giữa mẫu, KHÔNG chứng minh tổng hành trình liên tục:
chuyển động đảo chiều giữa samples có thể bị bỏ lỡ ở2Hz.

### Diễn giải A/B

A indices0..5 (0..2.502s) raw144026 không đổi. Main movement6..12; index13 giảm
1raw=0.0001mm rồi13..19 đứng ở254663. Không giấu delta âm nhỏ, cũng không gán
nguyên nhân noise/servo settling khi chưa có evidence. Plateau sau indices12..19
range0.0001mm;13..19 range0. Trước range0. Không áp tolerance tự đặt.

B indices0..4 không đổi;5..11 giảm,11..19raw156530không đổi. Trước/sau plateau
range0. Không có bước nhảy signed-wrap>=2^31, không bằng chứng reset lớn;
không loại trừ reset nhỏ/competing writer chỉ từ dữ liệu này.

Đo slope A giữa indices6..11 và B5..10, bỏ khoảng chuyển tiếp đầu/cuối theo
đường cong quan sát: ~3.334 và−3.331mm/s. Đây là interval-average theo host
request_start, không tốc độ servo chính xác. Không có mốc JOG/RUN/STOP trong log;
không xác định chính xác ramp/duration hay chứng nhận JOG setpoint200mm/min.

### C không đạt bằng chứng Continuous RUN

Indices0..2 raw156530; index3 giảm464raw=0.0464mm. Sau đó raw156059..156073,
range0.0014mm, đổi dấu nhiều lần. Không có đoạn tương tự3.3333mm/s chạy đều.
200mm/min chỉ là setpoint dự kiến USER, không nằm trong telemetry nên chưa xác
nhận là setpoint thực của phiên. Không dùng9.507s session để suy ra motor đã
RUN9.507s. Nếu chạy đều200mm/min trong3s thì tham khảo10mm, có ramp phải tích
phân tốc độ; không thể áp phép này vào thời lượng RUN chưa biết.

FAIL ở **mục tiêu chứng minh RUN liên tục**, không phải MC FAIL và không đủ
evidence kết luận hardware hỏng. Chưa biết HMI command có được chấp nhận, mode,
status/interlock, thời điểm RUN nằm trong capture hay source mirror có tiếp tục
đúng semantics trong mode này. Không sửa Ladder/scaling vì suy đoán.

Một bước operator tiếp theo: **chỉ kiểm chứng lại C với bằng chứng cùng thời
gian của HMI RUN/STOP, setpoint, trạng thái Axis4 và Md.101/D400/D401**, trong
phiên observer hiện có; operator tự vận hành theo điều kiện an toàn. Gửi video/
ảnh có mốc thời gian và4logs mới. Không cần chạy lại A/B; chưa mở bước điều khiển.

## Mức hoàn thành và rủi ro

- MC_TRANSPORT_PASS:3/3. DYNAMIC_DIRECTION_PASS:A/B. C continuous pending.
- BELT_SCALING_PRELIMINARY: evidence USER đánh dấu băng100/130mm từ trước;
  không phải phép đo độc lập mới của các delta A/B, không chứng minh vỉ không trượt.
- ENCODER_SOURCE_COHERENCE_UNVERIFIED: một response32bit không chứng minh nguồn
  module→DMOV→CPU coherent; cần writer crossref/HMI/AutoRefresh và source sampling.
- CAMERA_SYNC_PENDING; MACHINE_READY_FALSE. Source freshness/servoOFF/ALARM/
  CPU STOP/epoch chưa được đo, raw lặp không phải duplicate request (index/time khác)
  cũng không chứng minh fresh. RTT là host round-trip, không source sample age.
-2Hz đủ chứng minh chiều A/B và tốc độ sơ bộ, không high-speedtracking. Cần
  source update/scan/refresh budget, temporal uncertainty, maxspeed/acceleration,
  slip và tolerance để chọn sampling rate; không tự tăng polling.

## V1.5 — design draft, implementation/hardware bị giữ lại vì C

Audit source: standalone_session.live_frames đã lấy GetTimeStamp/tickfrequency,
raw_camera_ticks, sessionrelative timestamp_s, clock_id, host_acquisition_monotonic_ns
sau RetrieveResult. Đây là arrival, không exposure. LatestImageOnly có thể bỏ
frames; BlockID/skip metadata cần giữ. BaslerBridge preview hostclock không thay
camera capture clock. Tracker dùng timestamp_s/time_source/clock_id để reject
nonmonotonic, pixelvelocity chỉ association. ObjectLedger UUID dựa trên
vision_session_id/tracking_generation/track_id, encoder_at_capture đangnull.
MC reader/parser giữ nguyên. Không GUI hoặc shared-engine fork.

**Contract proposal (chưa implement):**

```json
{
  "schema": "encoder-camera-association/v1.5-proposed",
  "vision_session_id": null,
  "tracking_generation": null,
  "object_uid": null,
  "frame_id": null,
  "camera_capture": {"ticks": null, "frequency_hz": null, "clock_id": null},
  "host_acquisition_monotonic_ns": null,
  "encoder_samples": {"before_id": null, "after_id": null, "epoch": null},
  "clock_mapping": {"revision": null, "offset_s": null, "drift": null, "uncertainty_s": null},
  "encoder_at_capture_mm": null,
  "motor_feedback_displacement_mm": null,
  "belt_displacement_mm": null,
  "blister_position_mm": null,
  "sync_status": "UNSYNCHRONIZED",
  "predicted_pick_mm": null,
  "machine_ready": false
}
```

1. Sau C được giải thích, duyệt separately read-only capture plan và các nguồn
   PLC snapshot/status/epoch; reuse reader, không thêm transport. Không chạy
   Basler+PLC LIVE đồng thời trong lượt này. Encoder ring buffer bounded do
   session owner quản lý trong phase implement sau, không mở PLC control.
2. Map camera ticks→host clock bằng paired-clock evidence, ước lượng offset/drift
   và arrival latency; regression residual nhỏ không chứng minh bias latency bằng0.
   Cần physical timing reference hoặc bound latency và nguồn encoder age. Không
   dùng timestamp inference/preview; không coi request midpoint là PLCsampletime.
3. Chỉ interpolate samples bao quanh capture, cùng source/epoch/clock map,
   status/freshness/gap/uncertainty đạt budget đã duyệt. Không extrapolate khi thiếu
   bound; timeout/epoch reset/reconnect/stale/clock drift vượt budget→null+reason.
4. Sample IDs liên kết observation theo exact frame/UID/generation, không latest
   UIframe, không nối qua RESET. Δencoder=s(t_now)−s(t_capture) là motor feedback;
   belt cần scaling/slip proof; blister thêm slip với belt; MACHINE/TCP cần
   transform/calibration và picked point, không dùng bboxcenter mặc định.
5. Offline replay tests tương lai: aligned clocks, offset/drift, nonmonotonic,
   missing brackets, timeout/gap/stale, epoch change, reorder/duplicate, resetUID,
   uncertainty too large, machineguard. Chưa cần tạo replay tool lúc C chưa rõ.

Quality nghiệp vụ USER chốt: giữ OK/MISSING, BROKEN từblister_partial,
WRONG_MODEL từpocket_wrong. Source hiện tại ObjectLedger **vẫn UNKNOWN/BLOCKED**,
candidate_review không implement mapping final. Không tuyên bố nghiệp vụ đã
được code; không tự suy diễn OK từpocket_ok hoặc tự đặt rule MISSING/recipe/count/
ưu tiên đa lỗi. V1.5 synchronization phải bảo toàn quyết định quality gốc;
mapping+temporal acceptance cần review riêng, không sửa trong lượt này.

## Kiểm thử / phạm vi

52focused PASS/0FAIL/0SKIP (32MC+10encoder+10diagnostic). Runtime analysis assertions
60packets/CSV/JSONL passed; chart xem bằng mắt đúng3sessions, mỗi timeaxis về0
riêng. Không source/testproduction edits; chỉ runtime analysis và report/context/
progress. Không logs nguồn/model/H/ROI/Device Map/Ladder/GUI changes, không commit.

**A/B VERIFIED; C CONTINUOUS RUN PENDING EVIDENCE — V1.5 DESIGN DRAFT PREPARED,
IMPLEMENTATION NOT STARTED.** Không tuyên bố cả3dynamicPASS.
