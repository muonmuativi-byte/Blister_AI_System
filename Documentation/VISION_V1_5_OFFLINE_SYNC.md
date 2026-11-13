# Pr.21=1 RUN verification / V1.5 offline synchronization

2026-10-22 follow-up: dual recorder đã chuẩn bị và kiểm thử offline;
xem [VISION_V1_5_DUAL_RECORDING.md](VISION_V1_5_DUAL_RECORDING.md).
Các mục chưa triển khai recorder dưới đây là trạng thái lịch sử 2026-10-21.
Chưa có joint hardware session hoặc clock mapping được nghiệm thu.

2026-10-21. Không hardware access, không đổi parameter/Ladder/Device Map/GUI.

## 1. Log mới — kết quả kiểm tra

Đúng thư mục `.runtime/axis4_encoder/Run_conveyor_auto`,1session:
`HOST_SESSION:20261021T114953733489Z-54ad294e`. Đủ4files;20samples mỗi JSON,
CSV,JSONL; toàn bộ fields khớp, decode20response bằng parser MC hiện có khớp
raw/mm, request0401/0000 đúngD400/2words. Session dynamic/COMPLETE, indices0..19,
clock duy nhất, timestamps tăng. Hash4files lưu trong analysis.json và kiểm tra
không đổi sau phân tích. Hash không tự chứng minh provenance máy ngoài log.

| Chỉ tiêu | Kết quả |
|---|---|
|MC success/failure/endcodes|20/0/0x0000|
|Raw đầu/cuối/min/max|675983/992963/675983/992963|
|mm đầu/cuối/min/max|67.5983/99.2963/67.5983/99.2963|
|Net delta / sampled absolute delta|+31.6980 /31.6980mm|
|Delta dương/âm/zero|19/0/0|
|Host start đầu/cuối|25077.9869217/25087.4938826s|
|Khoảng quan sát giữa hai start|9.5069609s|
|Interval min/median/mean/max|500.0955/500.3674/500.3664/500.5888ms|
|Interval jitter population stddev|0.153967ms|
|RTT min/median/mean/max/p95|2.6763/3.4642/3.9554/8.8140/6.703385ms|
|Vận tốc observed toàn đoạn đang tăng|3.3341885mm/s =200.0513mm/min|
|Vận tốc interval min/max|3.304650/3.365027mm/s|
|Timeout/error/missing index/gap>1s|0/0/0/0|

p95 nội suy linear(n−1)*.95; speed=delta position/delta host request_start.
Không sử dụng inference time. Cả19interval đều tăng gần đều, không thấy đoạn
đứng yên hoặc ramp đủ phân biệt. Không biết mốc nút RUN/STOP:9.507s là cửa sổ
quan sát, không phải toàn thời gian motor chạy. Không suy ra acceleration/time
constant từ nhiễu interval. Không signed-wrap>=2^31 hoặc bước nhảy rõ theo chuỗi;
không loại trừ reset nhỏ/torn read nếu không có epoch/source evidence.

200mm/min vẫn là dự kiến từ operator, không được session ghi nhận là setpoint
đã xác minh tại capture. Sai khác số học so200 là+0.0513mm/min (~0.0257%), không
phải kết quả nghiệm thu accuracy, không chứng minh setpoint chỉ vì số đo gần.

**MC_TRANSPORT_PASS; CONTINUOUS_POSITION_UPDATING_PASS; DIRECTION_CONSISTENT;
OBSERVED_SPEED_ESTIMATE; HIGH_SPEED_TRACKING_NOT_YET_VALIDATED.**

## 2. Trước / sau

|CONFIG (operator báo cáo)|MC PASS|SAMPLES|DELTA MM|SPEED|STATUS|
|---|---:|---:|---:|---|---|
|Pr.21=0, Conveyor_run_auto cũ|20/20|20|−0.0469|không có đoạn RUN đều|continuous không xác minh|
|Pr.21=1, Run_conveyor_auto mới|20/20|20|+31.6980|~200.0513mm/min|position updating PASS|

Folder cũ hiện không còn ở workspace; số cũ lấy từ artifact audit trước
`batch_verification/run-20261021T112533735964Z/analysis.json`, không thay bằng
folder mới và không khôi phục/ghi đè log. RevisionPr.21 là USER-confirmed, chưa
có exported project/current-parameter readback gắn với session để verify độc lập.

Artifact mới:
`.runtime/axis4_encoder/batch_verification/run-20261021T115417559505Z/`:
analysis.json,position-speed.png/svg,source-preservation.txt,report.md,
SIMULATED-sync-example.json,real-independent-sessions-rejected.json.
Script phân tích runtime analyze_pr21.py reuse script audit cũ, không phải MCclient.

## 3. Manual và giới hạn Pr.21

[Mitsubishi QD75MH IB-0300117-B](https://dl.mitsubishielectric.com/dl/fa/document/manual/ssc/ib0300117/ib0300117b.pdf):

-9-69…9-70: Pr.21=0 giữ Md.20 tại lúc bắt đầu speed control;1 cập nhật;2 zero.
-5-142: Md.101 là current feed trừ deviation; cập nhật1.7ms. Đây không phải chu kỳ PC.
-12-31: kiểm tra software stroke trong speed control phụ thuộc cập nhật current feed và Pr.14.
-9-87/9-95: Pr.21 cũng liên quan speed-position switching; ABS yêu cầu1.

**Suy luận kỹ thuật:** Md.101 phụ thuộc current feed, không phải counter motor
độc lập mọi chế độ. Log mới phù hợp với giải thích Pr.21, nhưng chưa chứng minh
quan hệ nhân quả duy nhất. Không lấy Md.21 làm actual feedback.

## 4. Baseline và kiểm chứng parameter còn thiếu

Chưa có evidence backup trước/sau, revision/GX project hash, compare activePLC
và project parameter. Không tự xác nhận cấu hình persistent sau powercycle.
Operator nên đóng gói bản export/readback đã có, ngày/người đổi và diffAxis4
để chốt baseline; không cần chạy lại các phép JOG đã đủ evidence.

Review riêng trước machine acceptance: Pr.1/unit,Pr.12/13/14/15 và Pr.21,
phạm vi vị trí dài hạn, current-value changes/HOME, start/stop/restart và các mode
positioning/JOG/speed-switching được Ladder sử dụng. Thay đổi vị trí tích lũy có
thể ảnh hưởng rung dùng position và limit behaviour; không mặc định JOG/stop/
positioning giữ nguyên mọi hành vi, cũng không kết luận parameter tự thay tốc độ.
Không thử tới limit hoặc thay setting từ task này. Khả năng dùng D400 theo dõi
continuous: phù hợp diagnostic hiện tại, chưa đủ high-speed/flying pick.

Torn32bit, competing writers D400/D401, source age, servoOFF/ALARM/CPU STOP,
reset/rollover/encoder epoch vẫn thiếu evidence. MCendcode0 không chứng minh các
điều kiện này. Pr.21=1 không sửa timestamp hay atomicity;2Hz vẫn hạn chế temporal
resolution. Belt scaling100/130mm là preliminary; không suy ra vỉ không trượt.

## 5. V1.5 offline code đã chuẩn bị

`vision/encoder_sync.py`: pure functions, không I/O/importcamera/socket/GUI.
Không client hoặc Vision Engine thứ hai; MCreader/parser/guards giữ nguyên.

- diagnostic_rows chuyển result của encoder diagnostic hiện tại thành input
  normalized, giữ valid/coherent false, source_time/epoch/uncertainty null.
  Không biến host_receive thành PLCsamplingtime.
- associate_capture nhận ObjectLedger event có session/generation/track/UID,
  capture_time, normalized encoder samples, clock mapping và explicitpolicy.
  Kiểm tra UID bằng cùng uuid5 rule của ObjectLedger; không cho dùng UID cũ
  sau resetgeneration. Đây là identity consistency, không phải xác thực nguồn.
- Clockmap phải gắn đúng camera/encoder clocks, visionsession/generation,
  epoch và revision, timevalidrange, affine scale/offset và uncertainty.
  EvidenceSIMULATED chỉ nhận SIMULATED_TIME+simulatedsamples. REAL cần external
  VERIFIEDmap và samplevalid/coherence/sourceage; flagVERIFIED là caller evidence,
  module không tự chứng nhận nguồn hoặc hiệu chỉnh đồng hồ.
- Nội suy linear chỉ khi đủ2samples bao quanh, time/age/uncertainty/gap trong
  policy, cùng epoch, không reset/wrap/duplicate/nonmonotonic. Cả khoảng uncertainty
  phải nằm trong bracket; không extrapolate. Missingmapping→UNSYNCHRONIZED;
  stale/timeout/sourceunknown→INVALID. Policy tests không là tolerance production.
- Output chỉ encoder_at_capture motor position diagnostic. Machine/calibration/
  handoff flags luônfalse; belt/blister/predicted_pick null. Không tự nội suy
  đường đi vật thể hoặc biến bboxcenter thànhTCP. Không thay quality/routing.
- Pure function không giữ historyUID hay filterevent; ObjectLedger/tracker hiện
  có vẫn sở hữu duplicate-frame/lifecycle. Caller tương lai chỉ đưa window cùng
  epoch; function fail-closed nếu lẫn epochs/missingproof trong window.

SIMULATED example: capture5s mapped→105s,encoder104.9s=10mm và105.1s=12mm→11mm;
SIMULATED_ALIGNED, khônghardwarePASS. Real event từ Basler session063335 và
encoder114953 khác phiên →NO_CLOCK_MAPPING/UNSYNCHRONIZED, không ghép giả.

Existing Basler live_frames giữ rawticks/frequency/sessionclock+hostarrival_ns;
timestamp_s tương đối firsttick. BaslerBridge previewtime không thaycapturetime.
V1.5 chưa nối live_frames/GUI/worker; engine+tracker+ObjectLedger nguyên trạng.
Quality nghiệp vụ OK/MISSING/BROKEN=blister_partial/WRONG_MODEL=pocket_wrong giữ
nguyên ý định USER; source finaldecision vẫnUNKNOWN/BLOCKED, không tự thêmqualityengine.

## 6. Để đồng bộ thật

1. Chốt baseline parameter và encoder snapshot/status/epoch/freshness evidence.
2. Duyệt riêng joint read-only acquisition protocol (không motorcontrol), một
   cameraowner và một MCowner; cùng hostclock identity. Pairrawticks/hostarrival
   chỉ giúp fit offset/drift, còn latencybias cần bound/reference thực.
3. Bound source sampling/refresh latency, clockmapuncertainty+drift; không coi
   RTT/2 là giới hạn chính xác. Xác định rate/gap/age/error budget từ tốc độ,
   gia tốc/tolerance, không tự tăng polling.
4. Chỉ nội suy cửa sổ clock/epoch hợp lệ để tính Δmotorfeedback từhai capture;
   belt/blister đòi hỏi scaling/slip, MACHINE/TCP cần calibration và pickpoint.
   Không predictedpick cho đến khi các điều kiện đó đạt.

**Một bước operator tiếp theo:** cung cấp gói backup/export+ảnh readback Axis4
hiện tại (Pr.21 và Pr.12–15, revision/compare project↔active nếu đã có), để chốt
baseline trước duyệt thu timestamp đồng thời. Không yêu cầu chạy lạiJOG/RUN đãPASS.

## 7. Tests / phạm vi

95PASS/0FAIL/0SKIP:32MC+20Axis4+12newsync+17tracking+14V1.4.
Không hardwaretests. Addedsource1file/tests1file, updateddocs/context/progress.
No model/H/ROI/GUI/MCtransport/parser/map/Ladder edits; logs unchanged; HEAD705ecff,
git diff --checkPASS, no stage/commit/tag/push.

**CONVEYOR RUN WITH Pr.21=1 — POSITION UPDATING VERIFIED (USER parameter revision).**
**VISION V1.5 ENCODER–BASLER SYNCHRONIZATION — OFFLINE PREPARED.**
