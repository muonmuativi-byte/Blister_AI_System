# V1.5.3 — Real multi-object tracking acceptance, 2026-10-23

**MULTI-OBJECT REAL TRACKING — PARTIAL.** Đã sửa fragmentation tái hiện được trong replay; chưa nghiệm thu đầy đủ LIVE, gần nhau/che khuất và rời ROI. Không mở camera/PLC, không thay mailbox V1.6, model, H hoặc ROI. HEAD kiểm tra: `705ecff`; toàn bộ thay đổi chưa commit được giữ nguyên.

## Bằng chứng thực

- Session mới chính xác: `.runtime/dual_recording/dual-20261023T040514505384Z-4301c38f`, COMPLETE. Không dùng S1/S2 cũ làm bằng chứng multi-object.
- 320/320 BMP gốc 1280×960, 328/328 hash khớp. Manifest, frames JSONL/CSV, sequence và encoder JSONL/CSV khớp; camera BlockID 1–320 liên tục, timestamp đơn điệu. Thời lượng camera 10.034662 s, 31.789811 FPS, tick frequency 125 MHz.
- 19/19 MC response end code 0; giải mã lại signed32 low-word-first và scale. RTT median 4.1417 ms, max 7.646 ms; interval 0.500216–0.502658 s. D400 từ 2.9162 tới 2.8691 mm, delta −0.0471 mm. Không có R/S marker: MISSING_EVENT_MARKERS.
- Operator xác nhận conveyor chạy. Ảnh có dịch chuyển, nhưng encoder gần như đứng yên: chưa xác định nguyên nhân; không dùng log này suy ra belt speed, source freshness hay encoder-at-capture. Clock camera và host vẫn tách biệt, UNSYNCHRONIZED.
- Đối chiếu trực quan: A là vỉ nguyên phía trên, B là vỉ cắt dạng L phía dưới. Không lấy số UID làm ground truth. A thấy xuyên suốt; B đã thấy từ đầu nhưng parent YOLO chỉ xuất hiện ở frame 251 (~7.896 s). Hai vỉ có khoảng cách rõ; chưa có bằng chứng chồng lấp vật lý/che khuất.

## Trước/sau trên cùng raw YOLO

Fresh VisionSession REPLAY REAL trước và sau đều chạy YOLO V1 CPU toàn bộ 320 BMP. Raw detections giống nhau hoàn toàn; confidence 0.40, imgsz 960, model/H/ROI không đổi.

| Chế độ | UID trước → sau | LOST trước → sau | EXPIRED trước → sau | Xử lý/bỏ frame |
|---|---:|---:|---:|---:|
| Full real replay | 3 → 2 | 6 → 4 | 1 → 0 | 320/0 |
| Cadence 11 FPS giả lập | 4 → 2 | 4 → 2 | 2 → 0 | 112/208 |
| Cadence 12 FPS giả lập | 3 → 2 | 4 → 2 | 1 → 0 | 122/198 |

Sau sửa: A/T00001 có 320 observations, B/T00002 có 44 observations từ frame 251–319. B LOST/RECOVERED 4 lần, vẫn giữ cùng UID. Không thấy đổi UID giữa A/B hoặc false merge trong các frame có parent được kiểm tra. Chưa thể bảo đảm các tình huống thiếu dữ liệu. Vỉ A đã giữ T00001 ở cả baseline: hiện tượng operator báo vỉ đầu 1→2 chưa tái hiện đúng trong session này.

18 cặp full/partial cùng parent được logic hiện có giải quyết; không coi chúng là hai vỉ vật lý. Crossing line chẩn đoán y=650/up có 0 event đúng footage: A đã ở phía trên line từ đầu, B vẫn ở dưới line lúc cuối. Không có positive crossing hoặc cả hai vỉ rời Detection ROI để nghiệm thu expiry thực. Calibration ROI reject toàn bộ 368 parent hypotheses; BOARD không được xuất như tọa độ hợp lệ.

## Nguyên nhân và sửa tối thiểu

1. Frame 279–288 có 4 bbox nhỏ cỡ hốc thuốc được model gán `blister_full`, tạo T00003 trên cùng vỉ B. Trì hoãn tạo UID mới cho parent chưa association có cả width/height ≤50% parent lớn và containment ≥85%. Giữ raw evidence, ghi `NESTED_PARENT_HYPOTHESIS_DEFERRED`; không ép ghép, không đổi class/quality. Rủi ro: vật nhỏ thực nằm trong bbox vỉ lớn có thể bị trì hoãn; chưa nghiệm thu overlap.
2. Cadence 11 FPS chỉ có hai observation B đầu (251,254), sau đó gap 1.006612 s tới 286. Vận tốc từ hai bbox nhiễu dẫn đến dự đoán sai ~220 px, vượt gate 100 px. Chờ ít nhất ba observations trước khi dùng vận tốc median. Không mở rộng gate.
3. Standalone giữ expiry danh nghĩa 0.9 s, thêm recovery grace tối đa 0.3 s chỉ cho confirmed track. Trong grace phải có predicted IoU ≥0.60 và tỷ lệ từng cạnh 0.75–1.333, cùng gate/ambiguity hiện có. Tentative không được grace; generic mặc định grace=0. Chỉ tăng expiry mà không sửa vận tốc vẫn tạo 4 UID ở thí nghiệm 11 FPS; không chọn cách đó.

File source: `vision/tracking.py` (+33/−5 so với snapshot đầu task), `vision/standalone_session.py` (+2/−1); helper `scripts/verify_stable_tracking.py` thêm tham số grace để benchmark cùng tracker. Thêm 8 simulated tests trong `tests/test_vision_v153.py`. Không tạo engine/camera client mới.

## Timing và giới hạn

11/12 FPS dùng latest-slot schedule giả lập trên capture timestamps thật, không phải hardware LIVE benchmark. Các start offset 0/1/2 đều giữ 2 UID. CSV lưu chính xác frame xử lý/bỏ và tuổi frame giả lập. Max age lúc bắt đầu/kết thúc: 11 FPS ~56.25/147.16 ms; 12 FPS ~48.67/132.00 ms (gồm drain frame cuối). Không phải latency đo từ exposure đến GUI; không chứng minh clock mapping camera↔host. Inference full replay xử lý tuần tự mọi frame, không được coi là tốc độ LIVE.

Object UID stability độc lập quality, PLC transaction và encoder synchronization. Raw quality NOT_EVALUATED, object quality UNKNOWN, calibration PROVISIONAL; calibration_valid=false, machine_ready=false, encoder_at_capture=null. Không tạo Product_ID hoặc pick target.

## Artifacts và kiểm thử

Root: `.runtime/vision_v153_multi_object/run-20261023T040901932067Z/`.

- `capture-audit.json`, `protected-inputs-after.json`: audit và bảo toàn hash.
- `before.mp4`, `after.mp4`: 320 frame/video; `11fps-simulated-cadence.mp4`: 112 frame. Đã decode lại đủ số frame/1280×960.
- `before-history.csv`, `after-history.csv`: full Object UID, track state, capture time, pixel, BOARD/null; video hiển thị UID prefix và hướng dịch chuyển bbox (không phải hướng encoder).
- `before-replay/` và `after-replay/`: fresh inference `frames.jsonl`, `object-events.jsonl`, `summary.json`.
- `full-final-stats.json`, `11fps/12fps-before-stats.json`, `11fps/12fps-final-stats.json`: counts, lost/recovery, association diagnostics.
- `11fps-timing.csv`, `12fps-timing.csv`, `cadence-timing-summary.json`: SIMULATED timing, danh sách frame bỏ.
- `tracking.py.diff`, `standalone_session.py.diff`, `package-verification.json`: diff theo đầu task (source chưa tracked từ các phase trước).

255 focused tests PASS / 0 FAIL / 0 SKIP: 176 Vision/calibration/ROI/recorder/sync và 79 MC/mailbox/Axis4; 8 tests V1.5.3 nằm trong 176, không cộng lại. Tests dùng fixture/mock, không thiết bị thật. Git diff --check PASS (chỉ cảnh báo LF/CRLF của working tree). Model/H/ROI/mailbox/MC/encoder và các source ngoài phạm vi trong baseline hash không thay đổi.

## Hành động tiếp theo

Operator kiểm tra video sau sửa, sau đó khi an toàn cung cấp một phiên LIVE/recording chứa hai vỉ phân biệt được từ lúc vào đến lúc ra ROI, có đoạn đi gần nhau và log ứng với lần đổi ID nếu còn xuất hiện. Đây là các tình huống còn thiếu; không cần thu lại chỉ để chứng minh chuỗi hiện tại có conveyor chạy. Không yêu cầu thay model/PLC hoặc khởi động motor từ Python. Dừng trước commit, AUTO Motion và PLC handoff.
