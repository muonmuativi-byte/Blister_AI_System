# V1.5.1 — REAL dual replay và high-resolution host clock

2026-10-22. Không camera/PLC connection, không thay model/H/ROI/Ladder/parameters.
HMI RUN/STOP chính xác UNKNOWN, không lấy R/S làm ground truth.

## Replay thật, engine hiện có

Dùng `VisionSession` trực tiếp, source REPLAY REAL, model V1 5 class
`D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt`, hash
46449a5a6dc1e55a914da3a5faecef8a2013fddc03459856409d5377ea6da321.
Profile V1_BLISTER_POCKET/imgsz960/conf0.40/deviceCPU giữ nguyên. Reuse
analyze_result/BaslerBridge normalization, Detection ROI V1.4, calibration,
tracker, ObjectLedger và encoder_sync; không loop YOLO/engine thứ hai.
Mỗi session có VisionSession/tracker/generation/UID riêng. Sequence gốc giữ nguyên
frame index/BlockID/ticks/host arrival; không lấy processing timestamp thay capture.

Output root:
`D:\Blister_AI_System\.runtime\vision_v151_real_replay\run-20261022T054103274187Z`

| Metric | S1 | S2 |
|---|---:|---:|
|REAL BMP processed|319/319|319/319|
|Track/UID riêng|3|1|
|Observed track-label changes|2|0|
|LOST events / runtime expired tracks|7 / 2|25 / 0|
|Frame không có raw blister parent|142|43|
|Frame không có eligible parent|142|112|
|Eligible parent / calibration ROI reject|177 / 177|207 / 207|
|Detection ROI rejected parent|0|0|
|BOARD observations|0|0|
|Mean / median inference ms|87.73 / 74.21|82.42 / 79.18|
|p95 inference ms|89.25|101.18|
|Inference-only FPS, gồm first cold inference|11.40|12.13|
|Inference-only FPS bỏ first frame|13.11|12.22|
|Wall FPS gồm load + replay pacing + xử lý|6.67|7.55|
|Camera source FPS|31.789811|31.789811|

S1 T00001 quan sát frame87..179; T00002 frame187..236; T00003 frame257..318.
Frame187 tạo track mới vì khoảng cách tới dự đoán106.377px > gate100px, size ratio
vẫn trong giới hạn. Sau frame236 tới257 là21frame(~0.661s)>expiry0.6s. Không nới
gate/expiry để làm đẹp kết quả. Vỉ bị cắt ở mép ảnh; bbox center thay đổi theo phần
vỉ nhìn thấy nên không thể coi là landmark vật lý cố định. Không có ground-truth
ID annotation nên không gọi số track-label changes là ID-switch metric chuẩn.

S2 T00001 quan sát frame24..318. Có69frame raw parent nhưng bị defer bởi
AMBIGUOUS_PARENT_OVERLAP (138 bbox full/partial), thêm43frame không raw parent;
đây là association guard hiện có, không gán pocket vào parent tùy ý.
Cuối S1 pocket counts EMPTY/OK/WRONG=0/6/0, cuối S2=0/10/0; chỉ CURRENT FRAME,
không finalquality. Toàn bộ per-frame counts/ownership/confidence lưu trong JSONL.

Calibration ROI guard từ chối vì bbox vượt polygon, dù một số center nằm trong.
Không dùng H ngoài guard, không sửa ROI để xuất mm. Quality raw NOT_EVALUATED,
object quality UNKNOWN/BLOCKED, không coi pocket_ok là sản phẩm QUALITY_OK.

## Correlation chỉ diagnostic

Tạo timeline từng UID từ ObjectLedger events; event close không có capture time
giữ trong object-events.jsonl gốc replay, không tự tạo observation timestamp.
CSV proxy chỉ nội suy trong miền bracket host của cùng session, không extrapolate.
Dùng request START hoặc response END làm trục host, không dùng midpoint giả PLC time.
Proxy field có tên riêng `encoder_request_start_proxy_mm`/`encoder_response_proxy_mm`;
nhãn HOST_ARRIVAL_PROXY_ONLY / UNVERIFIED_TIMING, evidence DERIVED_ESTIMATE.
Không ghi giá trị đó vào encoder_at_capture.

S1 có146 observed pairs trong encoder host window; Pearson(centerY, proxyEncoder)
=−0.994516, Y899.850→773.617px; fitted Y slope−22.685px/s trên t2.719..9.016s.
S2 có191 pairs; Pearson−0.988064, Y772.079→602.507px; slope−24.026px/s trên
t0.719..9.469s. Khoảng này gồm ramp/plateau và center bị clipping; slope không phải
tốc độ vật lý mm/s. Encoder tăng, pixelY giảm; không xác nhận conveyor→BOARD axis.
Encoder net delta20.7526/22.1689mm; central feedback slopes3.331468/3.333042mm/s
theo audit trước. Không kết luận không trượt hay dynamicaccuracy từ correlation cao.

Nguồn REAL là BMP/ticks/MC log. YOLO/tracking/correlation/plots là kết quả DERIVED
từ nguồn thật; không dùng SIMULATED thay dữ liệu bị thiếu. Flags mọi output giữ
UNSYNCHRONIZED, encoder_at_capture=null, machine_ready=false, pick_target=null.

## High-resolution timebase cho phiên MỚI

Audit runtime Python3.10.11: time.monotonic dùng GetTickCount64, resolution15.625ms;
perf_counter dùng QueryPerformanceCounter, monotonic=true, adjustable=false,
resolution1e−7s (100ns). Độ phân giải KHÔNG phải accuracy capture/PLC.
[Python time documentation](https://docs.python.org/3.10/library/time.html#time.perf_counter_ns)
mô tả perf_counter_ns là performance counter với integer ns; epoch không phải UTC.

Sửa tối thiểu:
- scripts/axis4_readonly_diagnostic.read_sample nhận optional clock_ns, giữ default
  diagnostic cũ. Nhánh mới lưu request_start_ns/end_ns, tính RTT từ hiệu integer,
  check clock lùi. Không đổi MC transport, frame read, timeout hoặc parser scaling.
- standalone_session.live_frames nhận optional host_clock_ns, dùng ngay sau
  RetrieveResult. Default Standalone/capture cũ không đổi; dual recorder truyền
  perf_counter_ns. Camera rawticks/tickfrequency vẫn clock độc lập.
- dual_recorder dùng cùng perf_counter_ns cho scheduler/start/end/markers/arrivals/
  request, clock revision `host-perf-counter-ns/v1.5.1`, clock ID riêng theo session.
  Lưu clock info, sample interval, event integer ns. Field legacy có tên monotonic
  nay vẫn là monotonic seconds/ns nhưng phải đọc clock_revision, không trộn epoch.
  wait_until rechecks early wake, không catch-up; 2Hz/max20/10s/timeout0.5s giữ nguyên.
- encoder_sync fail-closed thêm real ROI và verified CPU RUN/servo alarm status;
  missing status không được coi là RUN/no alarm. SIMULATED test vẫn không cấp
  VERIFIED cho real session. diagnostic_rows giữ các trạng thái chưa biết.

Không chuyển timestamp cũ sang clock mới hoặc tạo offset cho hai phiên cũ.
Không tích hợp encoder vào GUI; BaslerBridge/YOLO/model/tracker/H/ROI không đổi.
Clock mới chỉ được test offline và dry-run metadata; chưa hardware accepted.

## Sync gates và uncertainty

PASS: source hashes/order, cùng phiên thu host, độc lập UID/generation, replay gốc.
BLOCKED: exposure→host offset/drift/transfer latency bound, PLC sample timestamp/
mirror freshness/coherence/competing writers, epoch/reset, CPU/servo status verified,
calibration ROI/physical acceptance/MACHINE/TCP và approved timing budget.
Clock map chưa có → associate_capture trả UNSYNCHRONIZED; không tự đánh VERIFIED.
Missing detection không cấp observation mới; ROI reject không cấp BOARD/pick.

Cần operator xác định position tolerance, tốc độ/gia tốc tối đa rồi phân bổ budget:
timing contribution khoảng |v|δt + 0.5|a|δt². Nội suy linear có bound a_max*gap²/8
chỉ khi a_max và source timing đã có bằng chứng. Cộng riêng calibration/scaling/slip,
không coi term UNKNOWN bằng0. 2Hz ở200mm/min cách mẫu khoảng1.667mm, không phải
error bound; chưa đủ high-speed. Cải thiện clock PC không tạo timestamp QD75MH.

CPU13FPS sau warmup vẫn thấp hơn31.79FPS; replay xử lý tất cả vì offline, không
chứng minh LIVE theo kịp. Existing LIVE LatestImageOnly sẽ bỏ frame khi inference
chậm, nên chưa chấp nhận high-speed ID continuity. Không tối ưu model/threshold
hoặc thay tracking trong lượt này.

## Artifact và reproducibility

Trong output root có real_replay_summary.json, per_frame_tracks.jsonl,
object_uid_timeline.csv, encoder_vision_correlation.csv, S1/S2-timeline.png,
S1/S2-correlation.png, S1/S2-overlay.mp4 và5annotatedPNG mỗi session.
Mỗi video decode kiểm tra319frame1280×960. S1/S2/run-*/ giữ summary, full frames,
object-events JSONL từ engine hiện có. uncertainty-validity-report.json,
host-clock-info.json, tracking-diagnostics.json và source-preservation.json đi kèm.
638sourceBMP và toàn bộ hash cũ khớp sau replay; model/H/manifest/ROI hash giữ nguyên.

Replay runner đã chạy thực tế, từ PowerShell project root:
`& 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -B 'D:\Blister_AI_System\.runtime\vision_v151_real_replay\replay.py'`
Runner tạo output mới; analyze.py ở cùng runtime folder xử lý latest-run.txt.
Không hardware access trong các script này.

139 PASS/0FAIL/0SKIP:32MC+21Axis4+15sync+11recorder+21Standalone+8capture+
17tracking+14V1.4. Bao gồm nsRTT/backwards-clock, injected camera arrival,
thread monotonic clock, early wake scheduler, real ROI/status gates.
Dry-run recorder hiện clock QueryPerformanceCounter revision mới, không kết nối.
HEAD705ecff, index trống; git diff --check PASS, không commit/tag/push.

**Một bài hardware tiếp theo nếu operator duyệt:** dùng chính lệnh dual recorder
đã bàn giao, phiên10s mới với conveyor đứng yên, camera/MC cùng ghi. Không cần RUN
hoặc R/S; MISSING_EVENT_MARKERS là bình thường. Kiểm tra ns/clockrevision/RTT/
spacing trên hardware trước khi yêu cầu đo dynamic uncertainty. Bài này chỉ xác
nhận timebase acquisition mới, không phải physical synchronization acceptance.

**V1.5.1 REAL REPLAY RUNNABLE + HIGH-RES HOST CLOCK PREPARED.**
