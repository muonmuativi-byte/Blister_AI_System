# V1.3.1 — Pocket UI readability

2026-10-20. **OFFLINE PRESENTATION PASS; V1.3.1 LIVE appearance/performance pending operator test.**
Operator xác nhận V1.3 LIVE: 1 blister_full, 10 linked pockets (empty/ok/wrong=0/7/3), unassigned/ambiguous=0, capture≈31.79FPS/inference≈9.5FPS. Đây là báo cáo operator; phiên này không mở camera.

## Thay đổi và nguồn dữ liệu

- `vision/standalone.py`: thay E/O/W bằng tên class đầy đủ, màu và số đếm; click hàng Track ID để chọn vỉ. Giữ lựa chọn qua frame, tự chọn vỉ đang quan sát đầu tiên khi ID cũ hết hạn. SIMPLE hiển thị cùng track đang chọn. LOST/no active/Reset/Start/model change xóa số đếm cũ thành “—”, không giả 0. V0 không có pocket evidence → N/A.
- Counts lấy từ `active_tracks[].pocket_counts` do `model_profiles.attach_observations` đã tạo từ các pocket có đúng parent_track_id. Không cộng nhiều vỉ; confidence từ detection cùng track trong frame. Unassigned/Ambiguous/unlinked là **frame-wide**, ghi nhãn riêng; Counter có evidence nhưng thiếu bucket nghĩa là 0, V0 thiếu evidence hiển thị “—”.
- `vision/tracking_offline.py`: palette dùng chung RGB→BGR tường minh, pocket có viền tối bên ngoài + màu opaque + label ngắn nền tối. `?` nghĩa chưa liên kết track, không thay ownership. ROI tím nét 1px khác bbox vỉ, ROI PASS/REJECT vẫn bằng chữ. Class color không biểu diễn quality cuối.
- `vision/standalone_session.py`: chỉ đổi lời gọi render để hoãn vẽ pocket đến sau resize trên GUI; không thay payload, inference, queue, model instance, camera acquisition hay tracker. Native overlay xuất file vẫn vẽ pocket mặc định. GUI dùng OpenCV resize thay PIL resize rồi chuyển RGB cho Tk, tối thiểu 2px cho pocket ở kích thước preview.
- Setup/files, RESET TRACK ID, SIMPLE/FULL cùng session giữ nguyên. Header V1.3.1. Không đổi model_profiles, association, confidence/ROI thresholds, BaslerBridge, tracking, model, calibration guards hoặc Web/Backend.

| Class | RGB | Nhãn trên ảnh |
|---|---|---|
| pocket_ok | #20C65A | OK |
| pocket_empty | #FFC107 | EMPTY |
| pocket_wrong | #FF453A | WRONG |
| blister_full | #00D9FF | class + Track ID |
| blister_partial | #FF8A24 | class + Track ID |
| calibration ROI | #AD8BFA | legend ROI, nét mảnh |

`CURRENT FRAME` là frame đang hiển thị, không tổng hợp cuối track. Khi phiên đã dừng, dòng provenance ghi HISTORICAL; không phải inference LIVE hiện tại. Expected pockets vẫn TBD, quality NOT_EVALUATED, calibration PROVISIONAL, validity/machine_ready=false. BOARD không phải PICK/TCP.

## Kiểm chứng

**123 PASS / 0 FAIL / 0 SKIP**: 115 tests Vision runtime + 8 bridge regression trong backend venv. Gồm 11 tests UI mới: 0/7/3 đúng thứ tự, nhiều vỉ/chọn track, frame kế tiếp/expiry, LOST/no track, zero vs missing/V0, sparse counters, views không reset, BGR/màu parent/pocket/ROI, độ dày sau scale, unowned không sửa evidence và label gần mép ảnh. RESET/source lifecycle còn được kiểm tra bởi regression Standalone.

Hai model thật V0/V1 replay cùng 60 BMP Basler gốc qua VisionSession, pypylon bị chặn trong runner. V0 khớp baseline P4. V1 vẫn raw60full+7partial+600pocket_ok; 530assigned/70ambiguous, 1track, 5lost/0expired, 16ROIpass/37reject. Đây là hành vi V1.3 đã có, không sửa model/gates để thay kết quả.

Frame30 inference V1 mới: T00001, blister_full confidence0.960389, center(584.166748,512.197601)px, BOARD≈(46.897,24.248)mm; pocket_ok10/empty0/wrong0. Detection, pockets và active_tracks đối chiếu bản V1.3 không đổi. Ảnh SIMPLE/FULL được chụp từ **cửa sổ Tk thật** hiển thị kết quả replay thật, không mockup và không LIVE hardware mới. Ảnh riêng `gui-SIMULATED-0-7-3.png` chỉ kiểm layout, có nhãn SIMULATED rõ; không phải đoán thêm lỗi thuốc trên BMP.

Benchmark paired rendering cùng frame/result, 10 warmups +100 lần ở mỗi cách:

| Thành phần | Median trước → sau |
|---|---|
| Worker overlay | 1.779 → 1.538 ms |
| Resize preview704×528 + pocket drawing | 35.690 → 1.291 ms |
| Native full overlay xuất file | 1.779 → 2.162 ms |

Không bao gồm ImageTk upload/event loop trong microbenchmark. Replay V1 median inference81.34ms (cùng model/inference code), so với lượt cũ70.52ms ở thời điểm khác không phải benchmark LIVE trước/sau có kiểm soát. Không suy ra LIVE FPS tăng/giảm từ hai lần đo. Operator cần kiểm tra lại capture/inference/display khi chạy LIVE V1.3.1.

## Artifacts và lệnh

Runtime mới, tách khỏi toàn bộ artifact P1–P4/V1.2/V1.3:
`.runtime/vision_standalone/v131-review-20261020-01/`

- `gui-real-full.png`, `gui-real-simple.png`: ảnh app thực, saved REAL inference frame30.
- `real-overlay-frame-30.png`, `V1-frame-30.json`: overlay native và kết quả gốc.
- `gui-SIMULATED-0-7-3.png`: bố cục test 0/7/3, không inference thật.
- `real-sessions/`: JSONL/summary của hai phiên replay60frames.
- `ui-verification.json`, `real-verification.json`, `focused-reviewed.txt`, `bridge-final.txt`: bằng chứng kiểm thử/render/timing.
- `before/`, `source-before.json`, `runtime-before.json`, `final-audit.json`, `incremental.diff`: backup và kiểm tra bảo toàn.

Windows PowerShell, lệnh tự chứa, mở IDLE bằng launcher hiện có:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; $env:BLISTER_VISION_MODEL='D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt'; & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\Blister_AI_System\run_vision.py'
```

Stop→Exit phiên cũ để nạp source mới. Chọn REPLAY REAL rồi Start để xem offline; FULL click Track ID, SIMPLE giữ cùng lựa chọn. Kiểm tra RESET sau Stop. Operator tự kiểm chứng LIVE sau khi camera được giải phóng; task này không mở camera hoặc điều khiển cơ cấu. Không cần capture mới để hoàn tất UI; BMP thật có empty/wrong sẽ bổ sung evidence màu trên chính lỗi thật khi có.

Không commit/tag/push. **VISION STANDALONE V1.3.1 — POCKET UI READABILITY PASS (offline).**
