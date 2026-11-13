# Axis4 dynamic observer — offline prepared

## P4.6 — đối chiếu log chính thức mới, 2026-10-21

Đọc đủ4file tại `D:\Blister_AI_System\.runtime\axis4_encoder\read-20261021T110348757102Z-8b2417cd`.
Đường dẫn user gõ `D:\Blister_AI_System.runtime\...` thiếu dấu phân cách trước
`.runtime` và không tồn tại; folder trong project ở trên có thật. Phiên105348
vẫn chưa có tại workspace, không đối chiếu được. Không dùng phiên SOCKET_ERROR103428.

- session.mode LIVE_OPERATOR_SESSION, observation_mode dynamic; đúng endpoint,
  D400,int32,2words,scale0.0001,0401/0000,timeout0.5s.
- result COMPLETE;20rows mỗi JSON/JSONL/CSV. JSONL bằng toàn bộ samples JSON;
  tất cả trường CSV khớp; decode lại20rawresponse bằng parser MC khớp raw/mm.
  Request hex khớp frame cố địnhD400+2words. sample_index0..19,không lỗi/endcode0000.
- Raw20mẫu đều29360 →2.936mm.19delta đều0, firstdelta không baseline.
  Không quan sát được đoạn chuyển động; không tính tốc độ chuyển động đều.
  Giá trị không đổi không chứng minh source không frozen hoặc cơ khí chính xác tuyệt đối.
- RTT min2.590/median3.643650/mean3.947165/max8.983300ms; population stddev1.555818ms.
- Start-start interval min500.093/median500.265800/mean500.313474/max500.670300ms;
  population stddev0.154519ms (jitter quanh mean). Không gap>1s,không thiếu index.
  Khoảng first request start→last request end9.5102142s, không phải đủ10s chuyển động.
- validity=false/machine_ready=false đúng guards, không phải lỗi transport.

**STATIONARY LIVE READ — PASS cho giao tiếp/value không đổi của phiên này;
DYNAMIC JOG — PENDING OPERATOR TEST.** Log không chứa xác nhận độc lập motor đứng
yên; kết luận stationary ở đây giới hạn ở tín hiệu quan sát, không nghiệm thu cơ khí.

SHA256 log gốc (không chỉnh sửa):

| File | SHA256 |
|---|---|
|result.json|14e58a183f4697c46b13a3fa5e5be741d8af167263bd1cc93d9044d592086360|
|samples.csv|c204a97356519affc1208b5f54aad38f7323bd6c8b1b942313a87c6ad44dcb7c|
|samples.jsonl|9c91330a25eb06b01f63a6f70404cb9abddd371a9ff4a29524461b7e3369621b|
|session.json|d0ca89afc97c5fbaa572633ed1a68397cee3d6991e309559eaa1b9cf02036133|

### Bàn giao Phase A/B/C

Source hiện tại đã đủ; không sửa code/parser/client. Chạy lại52testsPASS/0FAIL/
0SKIP và dynamic dry-run. Không requestPLC từ Codex. Command PhaseA dùng lệnh
dynamic ở phần dưới: đúng cờ dynamic, không stationary.

- A: khoảng2s đầu đứng yên; operator JOG+ khoảng3s khi an toàn; nhả JOG và xác
  nhận dừng; observer ghi tiếp đến hết. Gửi đủ4logs cùng mốc JOG/nhả/dừng thực tế.
  Đánh giá transport/endcode/count/gaps; raw/mm tăng rõ so với dao động baseline,
  net delta dương; sau dừng range/stddev trở về mức ổn định đo được. Không tự đặt
  tolerance nghiệm thu hoặc bắt mọi delta dương nếu có nhiễu. Không thấy chuyển
  động trong log → PENDING/điều tra timing, không tự kết luận mirror hỏng.
- B: chỉ sau A được đánh giá; phiên riêng JOG−. Cùng tiêu chí nhưng net delta âm.
  So start/end mean của các đoạn thật sự đứng yên, báo range/stddev và residual
  nếu có quãng đo độc lập. Chưa coi rawdelta là ground truth belt/vỉ.
- C: chỉ sau A/B đạt và operator duyệt; RUN/STOP conveyor bằng HMI hiện hữu.
  Setpoint200mm/min =3.333333mm/s, tham khảo10mm/3s hoặc33.333333mm/10s **nếu**
  chạy đều đúng tốc độ suốt khoảng đó. Quãng thực là tích phân tốc độ, có ramp
  tăng/giảm; không dùng setpoint thay feedback và không gán cho JOG speed.
  Chỉ báo tốc độ quan sát Δposition/Δhosttime hoặc slope trên nhiều mẫu đoạn
  đều đã được phân đoạn bằng evidence; nêu uncertainty source-time/2Hz/ramp.

Mọi phase: MCpass không đủ flying pick. Giữ source-age/coherence/writer/epoch/
camera clock TBD; predicted_pick_mm chưa được phép. Kế hoạch EncoderSample ↔
Basler ↔ UID phía dưới giữ nguyên, không implement Vision integration.

**AXIS 4 DYNAMIC FORWARD — READY FOR OPERATOR TEST.**

---
Các phần dưới là lịch sử chuẩn bị trước khi có log110348; kết quả mới ở trên
thay thế trạng thái thiếu evidence của phiên chính thức mới, không sửa log cũ.

2026-10-21. Không kết nối PLC/camera, không motion, không đổi Ladder/Device Map.

## Phiên đứng yên

Đường dẫn yêu cầu: `.runtime/axis4_encoder/read-20261021T105348644940Z-5943861a`.
**Không tồn tại tại workspace lúc kiểm tra.** Đã hỏi operator đường dẫn/copy;
không dùng phiên `read-20261021T103428919236Z-dc4b57f7` hoặc fixtures SIMULATED
thay thế. Vì vậy chưa xác minh JSON/CSV/raw packets và chưa tính lại jitter.

Evidence USER:20/20success,endcode0000,raw43755–43756,RTT min2.612/median3.313/
mean3.370/max4.652ms,interval gần500ms. Theo các số báo cáo: position4.3755–
4.3756mm,range0.0001mm; RTT range2.040ms. Đây không phải thống kê đọc lại file,
không chứng minh cơ khí ổn định đến0.0001mm. Không có lỗi mạng được USER báo cáo.
Operator sau đó chỉ đường dẫn `read-20261021T103428919236Z-dc4b57f7`.
Đã đọc thực tế: result.status=READ_FAILED,1sample,read_result=SOCKET_ERROR,
WinError10054,raw=null,endcode=null,RTT3.263999999ms; CSV cũng1row.
Không có khoảng liên mẫu để tính jitter. Đây là lỗi phiên cũ, không phủ nhận
phiên thành công USER báo cáo nhưng không phải bằng chứng20/20.
SHA256 result.json: `a564de590579a853a0a211ec152b2ab206df33736e7f66b50be13a58cf58dbda`.
SHA256 samples.csv: `0ca8833a534d3e5d211377326a64f6cd46e71514eecc57f6a90002d4bb4cb4d8`.
Không sửa file log. Cần copy đúng session105348 để hoàn tất audit LIVE.
validity=false phản ánh snapshot/source-time chưa nghiệm thu, không phải MC lỗi.
Khi có folder đúng: kiểm tra20rows/JSONL/CSV nhất quán, requestD400+2words,
decode packet/endcode, thứ tự monotonic, khoảng start-start min/mean/max/stddev,
RTT, raw range và missing/error. Giữ nguyên log gốc.

## Thay đổi tối thiểu / kiểm thử

Reuse `scripts/axis4_readonly_diagnostic.py`, thêm `--mode dynamic` và
`--confirm-dynamic-observation-safe`. Cờ stationary bị từ chối trong mode dynamic
và ngược lại. Default vẫn offline. Không sửa MC client, encoder parser, Vision.
Same lock/socket lifecycle, giới hạn2Hz/10s/20requests,timeout0.5s,
stop-on-first-error, không retry/catch-up. Request cuối có thể hoàn tất sau deadline
do timeout; thời gian timeout là từng socket operation, không hard realtime.

Dynamic rows thêm `delta_mm`, `observed_direction`, `delta_valid=false`,
`delta_status`. `delta_mm=(raw_i-raw_previous)*0.0001`; T+/T−/UNCHANGED chỉ là
dấu raw. Signed_delta_mm/direction đã guarded của parser giữ nguyên unknown/null.
Không baseline, lỗi/stale host, clock/order sai, gap>1s hoặc jump>=2^31 raw →
delta=null. Gap1s là policy diagnostic, không phải chứng nhận age PLC.
Reset nhỏ không thể tự phát hiện; không unwrap, không tạo encoder_epoch giả.
Những delta khác vẫn ARITHMETIC_ONLY_EPOCH_ATOMICITY_UNVERIFIED.

52PASS/0FAIL/0SKIP:32MC+10encoder+10diagnostic (3tests mới). Mock dynamic20samples
kiểm tra rate/cleanup, flags, forward/reverse/unchanged và delta rejection.
Dry-run `python -B -m scripts.axis4_readonly_diagnostic --mode dynamic` đã chạy.
Không có hardware dynamic evidence.

## Một lệnh operator (Codex chưa chạy LIVE)

PowerShell, lệnh tự đặt project root:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m scripts.axis4_readonly_diagnostic --mode dynamic --live --confirm-dynamic-observation-safe
```

Cờ xác nhận operator đã kiểm tra điều kiện vận hành an toàn và tự điều khiển
JOG hiện có; Python chỉ quan sát D400/D401. Giữ gantry/đầu hút an toàn, không
đưa tay vào vùng đang chuyển động. Bắt đầu quan sát đứng yên → operator JOG tiến
ngắn bằng điều khiển hiện có → operator dừng → quan sát raw/delta cuối.
Không dùng script để kích M20/M21 hoặc Y8E/Y8F. Nếu đủ điều kiện, lần chạy riêng
JOG lùi xác minh dấu âm. Mỗi lần vẫn chỉ10s, không tự tăng polling.

**Ctrl+C chỉ dừng observer, không dừng motor.** Operator phải dừng JOG bằng
điều khiển máy hiện có. Log lỗi không thể stop conveyor. Observer tự đóng socket
và bỏ lock khi thoát bình thường/Ctrl+C; hard-kill có thể giữ lock.
Log thư mục mới `.runtime/axis4_encoder/read-.../`: session.json/result.json,
samples.jsonl/samples.csv. Gửi kèm thời điểm JOG/dừng, hướng và ảnh monitor GX.
Không dùng expected_raw56406 lịch sử làm điều kiện kết quả phải bằng giá trị đó.

## Audit consistency — chưa sửa PLC

| Rủi ro | Bằng chứng/việc cần xác minh |
|---|---|
| Torn pair | DMOV và một MC response không tự chứng minh source/mirror coherent; cần kiểm chứng tại chuyển low-word carry và review cập nhật module/CPU |
| Nhiều writer | Cross-reference D400/D401, indirect/indexed/block moves, HMI và AutoRefresh; chưa có export để chứng minh độc quyền |
| Old data/endcode0 | Cần source tick/heartbeat cập nhật ngay cả lúc đứng yên; raw không đổi không phân biệt stop với mirror frozen |
| Reset/rollover | Nguồn reset/HOME/current-value-change/powercycle, epoch persistence và wrap policy chưa có; reject discontinuity, không tự nối quãng đường |
| Servo OFF/ALARM/PLC STOP | Chưa có verified status map; null, không suy diễn RUN/READY từ MC success hoặc raw |
| Clock khác nhau | Host request interval không phải servo sample/camera exposure; RTT không phải sample age |

Phương án để duyệt riêng: single PLC writer lấy source32bit bằng cơ chế đã được
xác minh, publish epoch/source tick/status cùng sequence. Có thể bracket các
CPU0401 reads bằng sequence_before/after, chỉ nhận equal-even; writer đánh odd
trước cập nhật/even sau. Cần xác minh sequence chính nó không torn, ordering,
refresh/scan và wrap/ABA; không chỉ thêm một DMOV rồi tuyên bố atomic. Chỉ dùng
CPU D commands đã có, không0601; địa chỉ/width/rung/semantics vẫn cần duyệt và
đối chiếu manual CPU/module cụ thể trước implement. Không cấp thêm vùng D ở đây.

## EncoderSample stream và kế hoạch Basler (thiết kế, chưa code integration)

Tách stream encoder khỏi object stream. EncoderSample cần session_id/sample_index,
source/config revision, raw/mm, request_start/end/clock_id, source_tick/clock nếu
có, epoch, sequence, status, transport_result và validity riêng. Epoch/source
time chưa biết vẫn null; không dùng session UUID làm encoder epoch máy.

Observation tham chiếu vision_session_id, tracking_generation, object_uid,
camera_capture_timestamp + clock_source/clock_id/frame identity. Association
tương lai lưu encoder sample IDs bao quanh capture, clock-map revision,
offset/drift/uncertainty và cùng epoch. Không gán mọi frame cho mẫu mới nhất.

1. Đọc metadata clock Basler thực và host acquisition timing; phân biệt capture,
   SDK return, inference. Xác minh tần số/reset của clock, không dùng FPS giả.
2. Thu paired-clock evidence để ước lượng offset/drift và giới hạn sai số; nếu
   cần latch/trigger PLC thì thiết kế riêng. Midpoint request chỉ là estimate,
   không chứng minh source sample nằm trong RTT khi mirror có thể stale.
3. Chỉ nội suy khi timestamps đã cùng hệ, có samples bao quanh, cùng epoch,
   gap/age/status/uncertainty đạt tiêu chí. Nếu không: UNSYNCHRONIZED, không
   encoder_at_capture hoặc predicted_pick_mm.

2Hz có gap khoảng0.5s: đủ xem dấu và tổng delta JOG, không đủ chứng minh tracking
high-speed; có thể bỏ lỡ tăng tốc/dừng/đảo chiều. Nếu dùng last sample ở vận tốc v,
sai số thời gian0.5s tương ứng tới khoảng0.5*v mm dưới giả định vận tốc không đổi;
chưa có v thật để cho số mm. RTT nhỏ không khắc phục gap hay stale source.
Nâng rate chỉ sau duyệt riêng: đo source/scan/refresh, coherent snapshot, PLC/load,
network jitter/drop và latency budget; chọn rate từ tốc độ/gia tốc/tolerance,
không tự tăng trong task này.

Flying pick còn thiếu: dynamic evidence, độc quyền writer/atomicity/freshness,
reset/status/epoch, clock mapping/error budget, độ trượt belt/vỉ, calibration
độc lập+tolerance, BOARD→MACHINE/TCP, camera→pick geometry, motion/interlock và
handoff/ack do PLC quản lý. predicted_pick_mm=null; không mở PLC LIVE của Vision.

HEAD705ecff, giữ thay đổi cũ; git diff --check PASS, không stage/commit.
**AXIS 4 DYNAMIC ENCODER OBSERVER — OFFLINE PREPARED / PENDING OPERATOR TEST.**
