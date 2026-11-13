# V1.5 — Dual recorder, offline ready

2026-10-22. Chưa mở Basler, chưa kết nối PLC trong lượt này. Không xác nhận hardware PASS.

## Baseline Axis 4

Pr.21=1 là xác nhận của operator; log RUN trước chứng minh vị trí cập nhật,
không thay thế backup/readback parameter. Chưa tìm thấy GX project/parameter export
trong các file project đã khảo sát. Không tự chốt baseline an toàn.

[QD75MH manual IB-0300117-B](https://dl.mitsubishielectric.com/dl/fa/document/manual/ssc/ib0300117/ib0300117b.pdf),
9-69/70, 5-142, 12-31/33, 9-87/95:
Pr.21=1 cập nhật current feed trong speed control; Md.101 phụ thuộc current feed
và sai lệch servo. Pr.12/13 đặt giới hạn, Pr.14 chọn hệ vị trí kiểm tra,
Pr.15 liên quan kiểm tra ở manual/JOG. Việc kiểm tra limit trong speed control
phụ thuộc cập nhật current feed. Speed-position switching ABS yêu cầu Pr.21=1.
Không suy ra JOG và speed control có cùng giới hạn hoặc tốc độ.

Cần operator lưu cùng một revision: backup GX Works2, readback parameter,
ảnh Axis4 Pr.1/Pr.12–15/Pr.21, thời điểm/người đổi, kết quả đối chiếu project với
active PLC, Ladder chuyển JOG/RUN/STOP và rung thay current value/HOME nếu có.
Không yêu cầu chạy tới limit hoặc thay tham số để kiểm tra.

Signed32 với scale hiện tại biểu diễn −214748.3648..214748.3647 mm.
Đây là giới hạn số học, KHÔNG phải hành trình an toàn hoặc kết luận cơ chế wrap
thực của QD75MH. Cần xác nhận tích lũy dài hạn, reset/current-value change, epoch,
power cycle và chuyển chế độ. Không tự unwrap hoặc reset counter.

## Source và cơ chế

- `scripts/dual_recorder.py`: điều phối recorder, không tạo MC client/camera service mới.
- Dùng nguyên `config_for_operator`, `read_sample`, `observed_delta`, MC transport và encoder parser.
- Dùng `standalone_session.live_frames` và khóa `standalone.single_owner`.
  Adapter chỉ thêm field `tick_frequency_hz`; không đổi acquisition strategy hoặc setting.
- Dùng cùng `diagnostic.lock` với diagnostic cũ. Khóa camera OS chặn Standalone;
  SDK access check/exclusive open chặn Viewer/worker không tuân thủ khóa local.
  Không force-open hoặc tự xóa khóa của tiến trình khác.
- Camera ghi BMP Mono8 gốc 1280×960 từ ba kênh giống nhau của adapter hiện tại;
  không resize. Ghi từng ảnh, không queue RAM vô hạn; tối đa 500 frame.
  LatestImageOnly có thể bỏ block khi disk chậm; lưu skipped_blocks và raw BlockID,
  không bù frame hoặc khẳng định mất packet mạng.
- Sau frame đầu ghi thành công, cửa sổ quan sát 10 giây bắt đầu, MC tối đa 2 Hz,
  timeout 0.5 s, không retry/burst; không bắt đầu request sau 9.5 s để dành timeout.
  Thông thường khoảng 19 mẫu; 20 là giới hạn trên, không hứa đủ 20 mẫu.
  Camera lỗi trước ready → không MC request. MC lỗi → dừng session và camera.
  Socket đóng sau từng request qua client cũ. Stop/timeout/exception đóng generator/camera.
- `vision/encoder_sync.py` thêm `object_encoder_displacement`: hai observation cùng
  UID/session/generation, thời gian tăng, từng observation vượt qua đầy đủ guards;
  chỉ trả delta phản hồi motor. Duplicate timestamp/UID sai/reset/thiếu map đều bị từ chối.

Các artifact trong thư mục mới `.runtime/dual_recording/dual-<UTC>-<id>/`:
`session.json`, BMP, `frames.jsonl`, `sequence.json`, `timestamps.csv`,
`samples.jsonl`, `samples.csv`, `operator-events.jsonl`, `result.json`, `hashes.json`.
Trường lỗi có thể để lại session chưa đủ file; giữ nguyên để điều tra, không coi là COMPLETE.
SHA256 bao phủ artifact đã lưu (trừ chính hashes.json), không chứng minh provenance phần cứng.
Không sửa/ghi đè bất kỳ artifact P1–P4/V1.x cũ.

Camera clock và host monotonic có ID riêng; cùng session_id KHÔNG có nghĩa cùng clock.
Camera raw ticks/frequency, host arrival_ns và request start/end được giữ nguyên.
MC source age, epoch, coherence chưa xác minh; `validity=false` không đồng nghĩa
MC giao tiếp lỗi. `encoder_at_capture=null`, `sync_status=UNSYNCHRONIZED`,
`calibration_valid=false`, `machine_ready=false` luôn được giữ ở recorder này.

Manifest tương thích cấu trúc loader replay hiện có. Nếu có BlockID gap,
`verified_manifest` của Standalone hiện từ chối — không nới guard trong lượt này.
Camera setup đối chiếu manifest P1/P4; operator phải xác nhận lens/focus/cao độ
không thay đổi vì những điều đó không thể kiểm tra hết bằng node camera.

## Một lệnh operator

Windows PowerShell; lệnh tự chuyển về project root. Đã chạy đúng đường dẫn ở
DRY RUN (bỏ hai cờ cuối), exit 0; chưa chạy LIVE.

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -B -m scripts.dual_recorder --manifest 'D:\Blister_AI_System\.runtime\p4_tracking\input\capture-20261016T103044647005Z\sequence.json' --calibration 'D:\Blister_AI_System\.runtime\camera_calibration\reprint\P1-A-20261016-132546\board-plane.json' --setup-id 'P1-A-20261016-132546' --serial 22452240 --live --confirm-dual-recording-safe-camera-released
```

1. Chốt gói baseline ở trên, bảo đảm cơ cấu an toàn và có thể STOP bằng HMI.
   Exit Standalone, release Viewer/worker và dừng diagnostic encoder khác.
   Đặt vỉ trước khi chuyển động; không đưa tay vào vùng cơ cấu đang chạy.
2. Conveyor đứng yên; chạy lệnh. Chờ dòng RECORDING. Session tự kết thúc sau 10s.
3. Giữ đứng yên khoảng 2s; operator dùng RUN HMI hiện có, tốc độ dự kiến 200 mm/min.
   Người hỗ trợ nhấn R ở terminal gần thời điểm RUN để đánh dấu, nếu có thể thao tác an toàn.
4. Khoảng giây 6–7, operator STOP HMI, xác nhận băng đã dừng; người hỗ trợ nhấn S.
   Để recorder ghi phần đứng yên còn lại. R/S chỉ là annotation, không gửi PLC command.
   Nếu không thể ghi phím an toàn, bỏ marker và ghi video HMI/terminal hoặc ghi chú sau;
   không giả định thời điểm thao tác từ keypress. Không kéo dài polling tự động.
5. Q/Ctrl+C chỉ dừng recorder, KHÔNG dừng motor. Luôn dừng conveyor bằng HMI trước.
   Gửi nguyên folder mới cùng baseline và video/ghi chú RUN/STOP, tốc độ đặt.

## Đối chiếu và tiêu chí synchronization

Sau khi có log thật: kiểm tra hash, số frame/mẫu, camera tick monotonic/BlockID,
MC endcode, RTT median/max, jitter của request start, gaps, plateau trước/sau RUN.
Delta và speed từ request times chỉ là chẩn đoán host-time, không phải servo sampling time.
Replay YOLO/ROI/tracker/ObjectLedger hiện có để lấy pixel/BOARD observation theo UID;
recorder không load model hoặc tự tạo Object UID/Product_ID.

Chỉ đồng bộ khi có mapping camera→encoder clock cùng phiên/revision, interval
hiệu lực và bound uncertainty đã kiểm chứng; encoder source timestamp/age,
coherence và epoch cũng phải có evidence. Fit camera ticks→host arrival có thể
đánh giá drift/residual, nhưng không tự loại bỏ bias truyền ảnh. MC midpoint/RTT/2
không được coi là timestamp/bound của QD75MH. Samples phải bao quanh toàn khoảng
uncertainty của capture, không extrapolate, không reset/gap/nguồn stale.

Ở 200 mm/min, 0.5s tương ứng khoảng 1.667 mm nếu chạy đều. Đây không phải error bound;
tăng/giảm tốc, độ trễ nguồn và trượt chưa biết. 2Hz chưa đủ chứng minh high-speed.
Giới hạn uncertainty/gap/error cần duyệt theo yêu cầu cơ khí. Muốn nâng polling cần
review protocol load/latency; PLC-side snapshot/sequence, hardware latch hoặc nguồn
timestamp tin cậy hơn cần duyệt riêng, chưa triển khai.

Phản hồi motor ≠ dịch chuyển dây băng ≠ vị trí vỉ. Đánh giá slip cần đo dấu dây băng
và vỉ đồng thời, scale/chiều conveyor→BOARD và sai số calibration độc lập.
BOARD không phải MACHINE/TCP; chưa có pickpoint, transform, TCP hoặc routing hợp lệ.

## Kiểm thử / trạng thái

132 PASS / 0 FAIL / 0 SKIP: 32 MC + 20 Axis4 + 14 sync + 7 recorder +
20 Standalone + 8 capture + 17 tracking + 14 V1.4. Test recorder dùng adapter
SIMULATED, gồm cửa sổ 10s, polling spacing/cap, image/hash, lỗi nguồn và cleanup.
Runtime fixture nằm dưới `offline-tests/SIMULATED-*`, không phải hardware evidence.
Dry-run CLI PASS. HEAD 705ecff; toàn bộ thay đổi vẫn chưa commit.

**VISION V1.5 REAL DUAL RECORDING — OFFLINE READY / PENDING OPERATOR TEST.**
