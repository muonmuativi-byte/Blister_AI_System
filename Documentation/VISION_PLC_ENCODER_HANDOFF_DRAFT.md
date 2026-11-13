# Vision ↔ PLC / Encoder Axis 4 — DRAFT

2026-10-17. Chỉ thiết kế dữ liệu; chưa có transport, kết nối PLC, encoder reader hay quyền motion. Device map/Ladder giữ nguyên. Không dùng tài liệu này làm cấu hình đọc/ghi máy.

## Nguồn sự thật và phạm vi

- Người dùng chốt thiết kế: Q04UDEHCPU + QD75MH4; Axis 1 X, 2 Y, 3 Z với đầu hút, 4 servo conveyor. Vacuum là chức năng riêng do PLC quản lý, không suy ra là một servo axis.
- Mục tiêu tương lai: conveyor liên tục, gantry gắp NG đang di chuyển; OK đi tiếp; MISSING/BROKEN/WRONG_MODEL là các loại mong muốn, **V0 chưa phân loại được**. Sensor DEFERRED; chưa có Product_ID/correlation vật lý.
- Evidence hiện có: Basler 22452240, ảnh gốc 1280×960, YOLO V0 một lớp Blister; P4 real replay và LIVE logs. Calibration PROVISIONAL, quality NOT_EVALUATED, calibration_valid=false, machine_ready=false. BOARD chưa phải MACHINE/TCP.
- `gateway/plc/interface.py` hiện chỉ có snapshot máy tổng quát và health. `position_x`, `speed`, `connected`, `servo_ready` không chứng minh vị trí/velocity/ready của Axis 4. Không gán lại semantics các field này.
- `Documentation/PLC_DEVICE_MAP.md` là template chưa commissioned; ví dụ readback cũ không chứng minh Axis 4. Physical address/buffer/slot/datatype/scaling dưới đây đều TBD, chỉ Auto PLC được đối chiếu map chính thức; không tạo device map thứ hai.

```mermaid
flowchart LR
  Camera[Basler frame + camera clock] --> Vision[YOLO V0 → ROI → tracker]
  Vision --> Observation[Observation: pixel / provisional BOARD]
  Observation --> UI[Standalone / future shared Web view]
  PLC[PLC / QD75 actual feedback — TBD] -. future read-only adapter .-> Encoder[Axis 4 feedback + clock quality]
  Observation -. future verified clock alignment .-> Review[Tracking / geometry / quality guards]
  Encoder -.-> Review
  Review -. NOT IMPLEMENTED .-> Authority[PLC realtime interlock and motion authority]
```

## Vision observation contract (đề xuất chuẩn hóa, chưa API mạng)

Các field hiện có trong JSONL dùng lại; tên alias dưới đây là draft cho transport tương lai. Giá trị thiếu là null kèm status, không thay bằng 0/false đoán. Khóa track toàn cục là `(vision_session_id, tracking_generation, track_id)`, không phải Product_ID.

| Field / kiểu, đơn vị | Nguồn sự thật / quy tắc |
|---|---|
| schema_version, source: string | Producer; phân biệt BASLER LIVE / REPLAY REAL / SIMULATED. Replay không là dữ liệu hiện tại của máy. |
| vision_session_id, tracking_generation: UUID; track_id: string | Session/worker. Reset sau Stop tạo generation mới; T00001 có thể lặp giữa generation. |
| frame_id: string; camera_block_id: int/null | Frame đã dùng inference; SDK BlockID trong acquisition, không gán frame UI mới nhất vào detection cũ. |
| capture_timestamp_s, raw_camera_ticks, tick_frequency_hz, clock_id, time_source | Camera exposure/acquisition clock theo SDK; current 125 MHz từ manifest/log, không cố định cho camera khác. Session-relative seconds, không phải UTC; reset camera tạo clock epoch mới. |
| host_acquisition_monotonic_ns: int; processing_timestamp_utc: ISO8601 | Host lấy frame / hoàn tất inference+mapping. UTC chỉ audit; không tự coi host acquisition là thời điểm exposure. |
| host_acquisition_age_ms: number/null; clock_sync_uncertainty_ms: number/null | V1.2 có tuổi từ host nhận frame đến xử lý (LIVE), replay null; chưa bao gồm latency exposure→host. Sai số đồng bộ camera/PLC TBD. Không trừ hai clock khác domain. |
| model_id/version/hash; class/confidence [0..1] | Local best.pt SHA256 trong input manifest; model V0 class Blister. Detection confidence không phải độ tin cậy calibration/quality. |
| image_size_px [1280,960]; bbox_xyxy_px [4]; center_px [2] | Original-image coordinates từ YOLO/map_result; không double-rescale letterbox. |
| board_projection_mm [X,Y]/null; coordinate_status | Direct H trong cùng setup/plane, PROVISIONAL; track ROI reject/LOST/EXPIRED không xuất BOARD. Không phải pick point. |
| calibration_id, setup_id, calibration_sha256 | File H/manifest đã verify; đổi camera/focus/ROI/resolution/plane/mốc gốc phải invalidate/review. |
| roi_decision/reasons; center_in_roi; bbox_inside_roi; image_clipping_status | P3 geometry; ROI PASS không đồng nghĩa chất lượng hoặc máy sẵn sàng. |
| track_state: TENTATIVE/CONFIRMED/LOST/EXPIRED; last_observed_s | Tracker; CONFIRMED chỉ đủ số detection, không xác nhận danh tính sản phẩm. |
| association_diagnostics[] | V1.2: lý do gated/ambiguous/no detection/expired, khoảng cách dự đoán px, size ratios, tuổi track s. Chẩn đoán, không ground truth. |
| quality_status, quality_label/null | V0 luôn NOT_EVALUATED và label null. UNKNOWN khác NOT_EVALUATED; không tạo OK/NG. |
| availability, stale: bool/null, stale_reason, max_age_ms/null | Future transport contract. TTL và end-to-end latency budget TBD; không tự dùng expiry 0.6 s hay UI stale 2 s làm hạn điều khiển. Thiếu clock/budget → UNKNOWN, không eligible. |
| calibration_valid, machine_ready; product_id, pick_target | Hiện false/false/null/null. Không tạo target điều khiển từ bbox center. |

Tách ba tầng: **observation** có thể hiển thị PROVISIONAL; **quality assessment** hiện NOT_EVALUATED; **control-eligible target** chưa tồn tại. Một consumer phải giữ status/source/clock/guards, không chỉ nhận hai số X/Y.

## Feedback Axis 4 / PLC (TBD, chưa implement)

| Field / đơn vị đề xuất | Nguồn / xác minh còn thiếu |
|---|---|
| source_id, map_revision, axis=4, sample_id | Adapter server theo map đã duyệt. Axis 4 là thiết kế user; physical binding/module configuration phải xác minh. |
| feedback_kind, actual_position_raw, raw_unit | QD75/servo readback thực nào: current feed/feedback position/encoder? Phải phân biệt commanded vs actual, không dùng tốc độ đặt làm displacement thật. |
| encoder_count, resolution, scale_mm_per_count | Encoder/parameter/mechanical drive. Bit width, signedness, word order, atomic snapshot, gear ratio, pulley/lead và số xung/mm TBD. |
| conveyor_position_mm, velocity_mm_s | Chỉ derive khi scale, sign và clock đã verified; chưa biết → null. Motor encoder chưa chứng minh belt displacement nếu trượt. |
| direction_convention, reset_epoch, wrap_modulus, homed | Quy ước trục/rollover/reset/homing thực từ PLC+commissioning. Counter reset không được hiểu là chuyển động đột ngột. |
| sample_timestamp, clock_id, host_read_timestamp, sync_uncertainty_ms | Timestamp nguồn PLC nếu có; host lúc nhận gói không thay thế thời điểm encoder sampled. Cần chu kỳ cập nhật PLC, latency/jitter, sync scheme và lỗi tối đa. |
| servo_ready, running, alarm, conveyor_state | Feedback đúng Axis 4; null/UNKNOWN khi thiếu/mất kết nối; global connected không đủ. |
| available, stale, age_ms, sampling_period_ms | Adapter health + data quality; deadline, đọc tối đa/min poll rate, missing/gap policy TBD. Reconnect phải đổi epoch hoặc chứng minh continuity. |
| board_to_machine_transform/id; camera_to_pick_mm | Đo gốc/dấu trục/ít nhất 3 mốc không thẳng hàng + điểm kiểm tra độc lập; cần distance/direction thực, chưa định nghĩa từ H. |
| tcp_offset_mm, plane_height_mm, travel_limits_mm, permitted_pick_region | Đo/commission X/Y/Z, TCP, workspace, mặt đo, vacuum, khoảng hở; cơ cấu hút/dung sai TBD. Lens→mặt đo 155 mm không chứng minh các giá trị này. |

Mô hình tương lai để review: `Δs = s(t_now) − s(t_capture)`, rồi dịch điểm theo vector conveyor đã đo, đổi BOARD→MACHINE và TCP. Chỉ hợp lệ khi đồng bộ clock, interpolation/error/slip được kiểm chứng; không lấy tốc độ đặt × thời gian để coi là vị trí thật. Chưa thực thi công thức điều khiển, chưa flying pick.

## Điều kiện từ chối và câu hỏi cho Auto PLC

Từ chối target khi calibration/BOARD→MACHINE/TCP/tolerance chưa nghiệm thu, ROI reject, LOST/EXPIRED, clock thiếu/khác epoch, feedback stale/unavailable/reset, unknown scale/sign, chất lượng chưa đánh giá, correlation không rõ, product slip vượt bound hoặc PLC không cho phép. PLC luôn sở hữu limit/interlock/safety/motion/vacuum/kết quả gắp; Vision không cấp quyền bằng confidence.

1. Field readback nào là **actual** Axis 4? Cung cấp parameter, Ladder cross-reference và map revision được duyệt; không lấy ví dụ Axis 1/2 làm Axis 4.
2. Datatype/width/signedness/word order, cách đọc atomic nhiều word, buffer/update cycle? Địa chỉ chỉ đặt ở adapter đã duyệt sau.
3. Scale từ count đến belt mm, gear/roller, chiều dương, kiểm chứng trượt và sai số thực?
4. Hành vi reset/home/wrap/servo-off/reconnect? Làm sao nhận biết epoch thay đổi?
5. Timestamp sampled ở đâu, clock nào, có latch tại exposure không? Sync uncertainty/latency/jitter tối đa chấp nhận bao nhiêu?
6. Poll rate, tốc độ/acceleration thực và khoảng trống an toàn → observation TTL/error budget nào được duyệt?
7. BOARD→MACHINE, camera→PICK, TCP, Z/mặt chuẩn, travel limits và các mốc kiểm chứng lấy bằng phép đo nào?
8. PLC phân biệt ready/run/alarm/interlock từng axis như thế nào? Điều kiện vacuum/pick result/timeout/cancel thuộc PLC ra sao?
9. Chưa sensor thì correlation qua vùng khuất và re-entry làm thế nào; khi nào phải UNKNOWN thay vì gán Product_ID?
10. Ai duyệt dung sai hút, quality model NG và control eligibility? Thiếu bất kỳ mục bắt buộc nào tiếp tục machine_ready=false.

Không có field hay sơ đồ nào trong draft này cấp phép kết nối hoặc điều khiển PLC.
