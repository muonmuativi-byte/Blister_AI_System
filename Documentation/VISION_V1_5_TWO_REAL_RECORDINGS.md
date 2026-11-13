# V1.5 — Audit hai dual recording thật và UX R/S

2026-10-22. Chỉ đọc file, không kết nối camera/PLC. Không trộn hai phiên.

## Kết luận

Session1 `dual-20261022T051637545389Z-27771d89` và Session2
`dual-20261022T051834066657Z-2c0fa546`: **DATA ACQUISITION PASS / SYNC PARTIAL**.
Không phải synchronization PASS hoặc machine acceptance.

Đọc toàn bộ JSON/JSONL/CSV, decode mọi BMP, kiểm tra toàn bộ SHA256 trong hashes.json
và danh sách file bao phủ; frames khớp sequence.json, cả hai CSV khớp JSONL
(CSV null được biểu diễn chuỗi rỗng, không phải chữ None). Reparse toàn bộ MC response
bằng parser có sẵn, kiểm tra low/high word, signed32, scale, request0401 D400/2word.
Manifest/H hash khớp artifact hiện tại; session/result metadata khớp; source REAL,
camera serial22452240, setup P1-A-20261016-132546. Kiểm tra lại hash sau audit PASS.
Hash chỉ chứng minh tính nhất quán file, không tự xác thực provenance thiết bị.

| Chỉ tiêu | Session 1 | Session 2 |
|---|---:|---:|
|BMP Mono8 gốc1280×960|319|319|
|BlockID|1..319, không gap|1..319, không gap|
|Camera span|10.00320516s|10.00320516s|
|FPS từ camera ticks|31.789811|31.789811|
|Host frame arrival span|10.000s|10.000s|
|Window gồm cleanup tới result timestamp|10.047s|10.063s|
|MC valid/endcode0000|19/19|20/20|
|Encoder sample span|9.031s|9.484s|
|Raw đầu→cuối|2490796→2698322|2698322→2920011|
|Position đầu→cuối mm|249.0796→269.8322|269.8322→292.0011|
|Delta mm|+20.7526|+22.1689|
|Net/span speed mm/s, gồm đứng yên|2.297929|2.337505|
|Central linear-fit speed mm/s|3.331468|3.333042|
|RTT min/median/max ms trong log|0/0/16|0/0/16|
|Request interval min/mean/max ms|500/501.722/516|484/499.158/500|
|Interval stddev ms|4.874|3.573|
|Gap>1s / lỗi MC|0/0|0/0|
|R mark kể từ window start|3.719s|4.922s|
|S mark kể từ window start|9.531s|8.828s|

Central fit dùng index6..15, loại đoạn đầu/cuối có đứng yên/ramp: S1 t3..7.531s,
S2 t2.984..7.484s. Đây là tốc độ phản hồi theo host time, không nghiệm thu belt speed.
Camera interval31.456616..31.456624ms, ticks/host arrivals tăng, không lỗi thứ tự mẫu.

S1 raw đứng yên ở0..2s, tăng từ mẫu2.5s; delta cuối còn0.0266mm nên chưa có chuỗi
plateau cuối dài để chứng minh dừng hẳn. S2 đứng yên0..1s, tăng từ1.5s, plateau
292.0011mm ở7.984..9.484s. Các khoảng này chỉ quan sát mẫu, không gán RUN/STOP HMI.

Contact sheets đã xem frame0/79/159/239/318 từng phiên: có vỉ thật, dịch chuyển
lên trên ảnh; S1 vỉ bị cắt ở mép dưới, S2 đi vào gần đầy đủ. Không suy ra bboxcenter,
BOARD, TCP, quality, slip hay ID từ contact sheet; không chạy lại YOLO trong audit.

## R/S có thật trong log

**Cả hai phiên đều có một R và một S trong thời gian recording**, hash hợp lệ,
clock/session đúng. Vì vậy KHÔNG gắn MISSING_EVENT_MARKERS cho hai phiên này.
Điều này khác mô tả “chỉ nhấn sau COMPLETE”; có thể thao tác sau COMPLETE là lần
khác, nhưng chưa biết và không tự giải thích. R của cả hai phiên trễ so với mẫu
encoder bắt đầu tăng. S1 S sau mẫu encoder cuối. Không dùng marker làm sự thật HMI.

`msvcrt.kbhit/getwch` đọc phím đơn trong console Windows có focus, không cần Enter.
Loop poll khoảng20ms chỉ khi recorder còn chạy; lưu time.monotonic tại lúc xử lý
phím, không phải timestamp PLC hoặc chính xác lúc nhấn RUN HMI. Khi quay về prompt,
PowerShell nhận chữ S như tên command; recorder không còn nhận phím. Nếu terminal
không focus hoặc cửa sổ10s đã hết sẽ không có event; không hồi tố hoặc tạo event giả.

Sửa tối thiểu scripts/dual_recorder.py:
- Hiện RECORDING + số giây còn lại khoảng mỗi giây, nhắc focus/không Enter.
- Ghi/flush event rồi in DA LUU + loại event + host timestamp/relative time.
- Không ghi event sau deadline; báo RECORDING ENDED trước cleanup, nhắc không gõ
  R/S sau COMPLETE. Không thay quyền điều khiển shell sau khi chương trình thoát.
- result mới có event_marker_count/status; thiếu R hoặc S ghi MISSING_EVENT_MARKERS,
  vẫn lưu session; không biến thiếu marker thành MC failure. Không sửa log cũ.
- Giữ window10s, timeout0.5s, cap20request, target2Hz, không tăng polling.

## Clock synchronization chưa đạt

Cùng session/host_clock_id và khoảng thu chồng nhau đã được xác nhận. Camera clock
vẫn riêng; biểu đồ dùng **host arrival** đặt camera event lên trục host, không coi
camera exposure time bằng host arrival/request time.

Điểm mới quan trọng: cả hai session ghi `GetTickCount64()`, resolution0.015625s.
RTT0ms là lượng tử hóa clock, KHÔNG phải mạng tức thời. Interval484ms cũng là giá trị
host quantized; chưa thể xác minh minimum500ms thực bằng dữ liệu này. Không âm thầm
sửa timestamp log. Muốn đo RTT/spacing chính xác hơn, bước kỹ thuật tiếp theo là
đánh giá monotonic độ phân giải cao nhất quán (ví dụ perf_counter) cho cả capture,
reader và scheduler, với clock revision mới và tests; chưa đổi clock trong lượt UX này.

Ngay cả clock PC tốt hơn cũng không chứng minh PLC source freshness/coherence/epoch,
latency refresh, camera transfer bias hoặc timestamp servo. Mapping/uncertainty chưa
được chứng minh; encoder_at_capture=null, UNSYNCHRONIZED, machine_ready=false giữ nguyên.
Không fit rồi gán VERIFIED chỉ vì camera/host có tương quan tuyến tính. Không dùng
MC midpoint làm timestamp QD75MH. Không công bố dynamicaccuracy/slip/flyingpick PASS.

## Artifact, test và bước tiếp theo

`.runtime/dual_recording/audit-20261022/`: audit.py, verify_preserved.py,
analysis.json, analysis-output.txt, source-hashes-after.json,
session1/2-contact.png và session1/2-timeline.png. Không ghi vào hai source folders.

134 PASS/0FAIL/0SKIP =32MC+20Axis4+14sync+9recorder+20Standalone+8capture+
17tracking+14V1.4. Test mới mock Windows key API, R/S acknowledgment/session clock,
missing-marker status; hardware logs cũ chứng minh recorder đã nhận phím thật,
UX mới chỉ được kiểm thử offline. git diff --check PASS; HEAD705ecff, index trống.

Không cần thu lại để chứng minh acquisition hoặc có vỉ/chuyển động; tái sử dụng hai
phiên riêng biệt cho replay và timing analysis. Thiếu chính xác là liên hệ marker↔HMI
và nguồn thời gian/coherence/uncertainty, không phải thiếu BMP hoặc thiếu R/S.
Chưa yêu cầu hardware repeat trước khi xác định phương án timebase/measurement budget.

**Một hành động operator:** xác nhận R/S ở hai phiên có được nhấn trễ so với thao tác
HMI không; nếu không nhớ, ghi UNKNOWN. Không chạy lại chỉ để sửa mô tả marker.

**DUAL RECORDING REAL DATA AUDITED + R/S EVENT MARKING VERIFIED.**
