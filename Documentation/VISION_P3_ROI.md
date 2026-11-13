# P3 — ROI offline validation (DATN 4.4.5)

Ngày 2026-10-16. **P3 ROI OFFLINE RUNNABLE DEMO — PASS**, phạm vi kiểm tra hình học offline; không phải nghiệm thu calibration/máy/quality.

## Audit và phạm vi

- HEAD thực tế `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`, index trống; bảo toàn toàn bộ thay đổi chưa commit.
- Đã đọc AGENTS/context, Calibration, BaslerBridge, demo P2 và tests. Không tìm thấy file lộ trình `LO_TRINH_VISION_4_4_2_DEN_4_4_8_BLISTER_AI.md` hoặc tên tương đương trong repo; áp dụng tiêu chí 4.4.5 do user nêu, không suy diễn các mục khác. Đề xuất V3 có ROI nhưng không phải lộ trình này và không được triển khai.
- Bridge đã từ chối bbox không hữu hạn/đảo cạnh/vượt ảnh. Calibration.predict đã từ chối sai size/setup và tâm ngoài ROI. Phần còn thiếu là kiểm tra toàn bbox và cảnh báo sát mép ảnh.
- Chỉ sửa module P2 hiện có `vision/offline_board_demo.py` và mở rộng `tests/test_offline_board_demo.py`. Không thêm engine/helper/GUI/service. Giữ nguyên core calibration, bridge, Basler worker, best.pt và artifact P1/P2.

## Quy tắc ROI

1. **IMAGE BOUNDS:** bbox dùng tọa độ ảnh gốc 1280×960, qua kiểm tra hiện hữu của bridge. Bbox vượt ảnh là lỗi input, fail closed; không tự sửa/clamp bbox để cho qua. `bbox_in_image_bounds=true` chỉ xuất sau khi kiểm tra này đạt.
2. **CALIBRATION ROI:** dùng đúng `roi_undistorted_px` trong H đang chọn. Demo chỉ hỗ trợ Direct H/lens=null nên polygon ở pixel gốc. `core.inside` dùng convex hull; tâm và cả bốn góc bbox được kiểm tra riêng. Bốn góc trong polygon lồi bảo đảm toàn hình chữ nhật bbox trong polygon. Không thay polygon bằng bounding rectangle hoặc cả FOV; không copy ROI Press-Fit.
3. **CLIPPING:** khoảng cách bbox tới bất kỳ biên ảnh ≤1px báo `POSSIBLE_AT_IMAGE_EDGE` và ROI REJECT. Đây là biên cảnh báo số học bảo thủ, không phải dung sai mm. YOLO đã clamp bbox theo ảnh nên không chứng minh được vật thể thật bị cắt hay không: `image_clipped=null`. Không sát biên báo `NO_BBOX_EDGE_CONTACT`, không phải bằng chứng chắc chắn vỉ nguyên vẹn.
4. **OVERALL:** chỉ PASS khi tâm/bbox trong ROI và bbox không sát mép ảnh. Tâm trong nhưng bbox vượt → REJECT/BBOX_EXTENDS_OUTSIDE_CALIBRATION_ROI, vẫn giữ BOARD của tâm để chẩn đoán. Tâm ngoài → REJECT, BOARD=null. Điểm trên biên polygon theo quy ước core.inside hiện hữu được tính trong (tolerance số học 1e-5px); không bổ sung safety margin cơ khí.
5. **FUTURE PICK ROI:** NOT_DEFINED/null. ROI ở đây là vùng fit calibration, không phải vùng đã nghiệm thu độ chính xác, vùng gắp hoặc giới hạn máy. PASS không đổi quality NOT_EVALUATED, calibration PROVISIONAL, calibration_valid=false hoặc machine_ready=false. Bbox center không phải PICK/TCP.

## Kết quả thật và giả lập

BMP P2 được operator xác nhận setup: `D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Image__2026-10-16__15-25-22.bmp`, vỉ63×45mm theo operator. H `P1-A-20261016-132546/board-plane.json` giữ nguyên.

- Một Blister; confidence0.6721848249; bbox `[196.2637939,185.1170044,1032.6458740,782.8469849]`px.
- Center `(614.454834,483.981995)`px → PROVISIONAL BOARD `(44.561504,26.438453)`mm.
- center_in_calibration_roi=true; bbox_fully_inside_calibration_roi=true; bbox_in_image_bounds=true; image_clipping_status=NO_BBOX_EDGE_CONTACT; image_clipped=null.
- roi_decision=PASS, reason=FULL_BBOX_INSIDE_ROI_NO_IMAGE_EDGE_CONTACT; quality NOT_EVALUATED, cả hai validity flags false.
- Output mới `.runtime/p3_roi/demo/run-20261016T085506818955Z/overlay.png` và `result.json`. Overlay giữ1280×960, đã xem toàn khung ROI/bbox/center và text; schema output nâng `p2-offline-board/v2`, không ghi đè JSON P2/v1.

Không có bộ BMP cùng vỉ63×45/setup đã xác nhận cho gần biên/vượt ROI/bị cắt. BMP15-23-06 trong Downloads nhìn thấy vỉ khác mẫu, không dùng làm chứng cứ những tình huống này. Các trường hợp biên ở tests ghi rõ **SIMULATED TEST CASE**: tâm trong/bbox vượt, tâm ngoài, bbox sát cả bốn mép ảnh, ROI nghiêng, bbox trên biên ROI và bbox input vượt ảnh/NaN/diện tích0. Chưa chứng minh YOLO vẫn phát hiện ổn định trên vỉ thật bị cắt/ra biên.

## Một lệnh RUN TEST đã chạy thực tế

Windows PowerShell; không phụ thuộc thư mục hoặc biến phiên trước. Mỗi lần tạo run mới; exit0 nghĩa demo thực thi xong, không phải nghiệm thu máy.

```powershell
& {
    Set-Location -LiteralPath 'D:\Blister_AI_System'
    & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B -m vision.offline_board_demo --image 'D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Image__2026-10-16__15-25-22.bmp' --model 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\best.pt' --calibration 'D:\Blister_AI_System\.runtime\camera_calibration\reprint\P1-A-20261016-132546\board-plane.json' --setup-id P1-A-20261016-132546 --setup-confirmed --output-root 'D:\Blister_AI_System\.runtime\p3_roi\demo'
}
```

## Kiểm chứng và phần còn thiếu

- Cùng Python Vision, từ root: `-X utf8 -B -m unittest discover -s tests -p 'test_offline_board_demo.py' -v`: **9/9 PASS** (5 P2 mở rộng +4 tests ROI mới); log `.runtime/p3_roi/p3-tests.txt`.
- `-X utf8 -B -m unittest discover -s tests -p 'test_camera_calibration*.py' -v`: **39/39 PASS**; log `.runtime/p3_roi/calibration-tests.txt`. Tổng48/48, không skip/fail. Thay đổi cuối sau tests chỉ bố trí chữ overlay, đã chạy lại demo thật và xem ảnh.
- `git diff --check` và kiểm tra whitespace các file mới PASS. Đối chiếu SHA-256 toàn bộ521 file đã chụp trước khi sửa: calibration/artifacts P1/P2/bridge/worker/model giữ nguyên. Số dòng thay đổi so với snapshot đầu lượt được ghi trong `.runtime/p3_roi/change-stats.json`, không lấy cumulative Git diff của toàn bộ calibration chưa commit.
- Dữ liệu cần cho P4 sau này: timestamp acquisition và đồng bộ clock; vị trí encoder tại observation cùng pulse/mm, chiều và rollover; camera→vùng PICK/BOARD→MACHINE, TCP và giới hạn máy; độ trễ, trượt và cửa sổ thời gian/vị trí; correlation thật cho cùng vỉ qua nhiều frame. Không dùng tốc độ đặt làm vị trí, không giả Product_ID hoặc Product Sensor. Chưa triển khai P4 trong lượt này.
- P1 vẫn diagnostic only (RMS0.640585/max0.886487mm, thước1mm); lens→mặt đo155mm không phải bằng chứng sai số đã đạt. Còn thiếu tolerance nghiệm thu và xác minh trên mặt vỉ. Không PLC/motion/conveyor/vacuum, Backend/SCADA, V3, commit/tag/push.

## Tiếp tục sau gián đoạn — kiểm chứng lại 2026-10-16

- Đọc lại source/untracked và diff tracked; không phát hiện lỗi cần sửa source/tests. Chạy lại P2+ROI **9 PASS**, Calibration **39 PASS**, bridge **8 PASS**: tổng **56 PASS / 0 FAIL / 0 SKIP**. Bridge chạy bằng `venv/Scripts/python.exe` với `-X utf8 -B -m unittest discover -s tests -p 'test_vision_bridge.py' -v`; hai suite còn lại dùng Python Vision như trên. Logs riêng: `.runtime/p3_roi/resume-20261016-01/`.
- Lệnh RUN TEST ở trên được chạy lại nguyên văn, exit0. Output mới `.runtime/p3_roi/demo/run-20261016T091309870632Z/overlay.png` và `result.json`: một Blister, center/BOARD/confidence và ROI PASS khớp kết quả trước. Overlay đã xem; guards/quality/PICK ROI không đổi. Không ghi đè artifact cũ.
- Đối chiếu lại521 hash được bảo vệ, hash source/tests đầu phiên, kích thước và hash output; git diff --check PASS. Source/tests không đổi trong phiên tiếp tục; chỉ bổ sung kết quả kiểm chứng vào ba tài liệu. **P3 ROI OFFLINE DEMO — PASS**. Không triển khai P4; dừng trước commit.
