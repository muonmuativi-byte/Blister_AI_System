# Yêu Cầu Chuẩn Bị Dataset & Retrain YOLO26 (Sửa Lỗi Pocket, Giữ Nguyên Object Detection & Tracking)

**Ngày lập:** `2026-11-25`  
**Áp dụng cho:** Chatbot/luồng công việc tạo Dataset mới & huấn luyện lại `models/best.pt` cho `D:\Blister_AI_System`  
**Nguyên tắc bất biến:** **GIỮ NGUYÊN 100%** hợp đồng Object Detection, Association & Tracking hiện tại (`vision/model_profiles.py`, `vision/tracking.py`, `vision/standalone_session.py`, `scripts/run_flypick_auto_daemon.py`). Chỉ thay thế file trọng số `models/best.pt` đạt chuẩn tương thích ngược hoàn toàn.

---

## 1. Hợp Đồng Kỹ Thuật Bắt Buộc Của Model (`V1_BLISTER_POCKET`)

Hệ thống Vision (`vision/model_profiles.py` & `vision/standalone_session.py`) kiểm tra chặt chẽ metadata bên trong file `.pt` khi nạp model. Nếu sai dù chỉ 1 chữ hoặc sai `task`, hệ thống sẽ **từ chối chạy** (`ValueError`).

| Thông số bắt buộc | Giá trị chuẩn hệ thống | Nguồn kiểm tra trong code |
|---|---|---|
| `task` | **`detect`** (Bounding Box 2D chuẩn; KHÔNG dùng `segment`, `obb`, `classify`) | `vision/model_profiles.py:12-14` |
| Số lớp (`nc`) | **`5`** | `vision/model_profiles.py:6-7, 17-18` |
| Từ điển lớp (`names`) đúng thứ tự ID | `0: "blister_full"`<br>`1: "blister_partial"`<br>`2: "pocket_empty"`<br>`3: "pocket_ok"`<br>`4: "pocket_wrong"` | `vision/model_profiles.py:6-7`<br>`dataset_tools/split_dataset.py:38-44` |
| Kích thước suy luận (`inference_imgsz`) | **`960`** (hệ thống tự ép `imgsz=960` cho profile `V1_BLISTER_POCKET`) | `vision/model_profiles.py:31`<br>`vision/standalone_session.py:358` |
| Ngưỡng lọc lúc chạy (`conf`) | **`0.40`** | `vision/standalone_session.py:358`<br>`dataset_tools/basler_yolo.py:35` |
| Giới hạn số box mỗi frame | `max_detections = 300` | `vision/offline_board_demo.py:33` |
| Kiến trúc nền khuyến nghị | `yolo26n.pt` (nhẹ, chạy CPU đạt ~9 FPS) | `models/best.pt` hiện tại (`5.24 MB`, `train_args.model='yolo26n.pt'`) |
| Đường dẫn đích thay thế | `D:\Blister_AI_System\models\best.pt` | `vision/standalone.py` |

> **Cảnh báo quan trọng khi export:** Tuyệt đối giữ đúng chính tả lowercase & dấu gạch dưới ở trên (`blister_full`, `blister_partial`, `pocket_empty`, `pocket_ok`, `pocket_wrong`) và đúng chỉ số ID `0..4`. Nếu tạo trên Roboflow, phải kiểm tra lại `data.yaml` trước khi train (nhiều lần Roboflow tự sắp xếp lại class theo bảng chữ cái làm sai ID!).

---

## 2. Đặc Tính Ảnh Đầu Vào Thật Từ Camera Basler

Code chạy thật (`vision/standalone_session.py`) và công cụ chụp (`dataset_tools/capture_basler_dataset.py`) thu ảnh với thông số cứng sau:

- **Cảm biến & độ phân giải:** `1280 x 960 px` (`OffsetX=5`, `OffsetY=2`).
- **Định dạng pixel:** Camera chụp **ảnh xám công nghiệp `Mono8`** rồi dùng `cv2.cvtColor(raw_mono, cv2.COLOR_GRAY2BGR)` nhân bản thành **3 kênh xám giống nhau** (`R = G = B`), lưu `.png` không nén mất chi tiết.
- **Chiếu sáng & phơi sáng:** Đèn LED góc ~35°, `GainRaw = 300`, `ExposureTimeAbs = 10000 us` (chế độ thường) và `5000 us` (chế độ tốc độ cao giảm nhòe chuyển động).
- **Vùng ROI & vạch Trigger:**
  - Detection ROI (`vision/config/detection_roi_v1.json`): `[95, 110, 1210, 958]`.
  - Vạch kích Trigger đo lường (`scripts/run_flypick_auto_daemon.py`): `Y = 480.0 px` (giữa khung hình theo chiều dọc, cộng/trừ vùng `20 px`).

### Lưu ý cực kỳ quan trọng đối với ảnh xám `Mono8`
1. **Không dùng ảnh màu điện thoại / ảnh không qua camera Basler Mono8** để train model chạy chính thức: nếu khác miền phân bố độ sáng, độ tương phản và phản quang màng nhôm dưới đèn 35°, độ chính xác `pocket_wrong` vs `pocket_ok` sẽ sụt mạnh ngoài máy thật.
2. **Phân biệt viên sai (`pocket_wrong`) trong ảnh xám:** Khi chuyển sang `Mono8`, 2 màu khác nhau nhưng cùng độ chói (luminance) sẽ ra mức xám rất giống nhau. Do đó phải chụp đủ đa dạng biến thể của `pocket_wrong` (viên sẫm/sáng hơn rõ rệt, viên sứt mẻ, viên lật/nghiêng, viên khác kích thước/khác loại) dưới đúng góc đèn `35°` để mạng học đúng đặc trưng cường độ sáng & hình dạng trên `Mono8`.
3. **Bắt buộc có ảnh chụp lúc băng tải ĐANG CHẠY (`2000–3500+ mm/min`)** bằng chế độ Auto-Burst (`phím [A]`) và cả `Exposure = 10000 us` lẫn `5000 us` trong `dataset_tools/capture_basler_dataset.py`, vì lúc chạy thật vỉ có chuyển động trượt (~`3.7–5.6 mm` trong mỗi `111 ms`).

---

## 3. Vì Sao Model/Dataset Cũ Hay Bị Lỗi Ở Pocket? (Phân Tích Từ Code Thật)

Qua đối chiếu trực tiếp mã nguồn `vision/model_profiles.py`, `vision/offline_board_demo.py`, `dataset_tools/basler_yolo.py` và `scripts/run_flypick_auto_daemon.py`, các lỗi ở pocket hiện tại bắt nguồn từ **4 cơ chế sau**:

### Nguyên nhân 1: Pocket lồi ra ngoài Bounding Box Vỉ Cha $\rightarrow$ Bị vứt bỏ (`UNASSIGNED`) $\rightarrow$ Đếm thiếu thành `< 10` $\rightarrow$ Đẩy nhầm `BOX 3`!
Trong `vision/model_profiles.py` (dòng `40-56`), hàm `group_pockets()` gán pocket vào vỉ cha bằng điều kiện **BAO TRỌN TUYỆT ĐỐI**:
```python
a, b, c, d = parent["bbox_xyxy_px"]
if a <= x1 and b <= y1 and x2 <= c and y2 <= d:
    candidates.append(i)
```
Chỉ cần **1 cạnh của bbox pocket ở góc vỉ lồi ra ngoài bbox `blister_full` / `blister_partial` đúng `1 px`**, pocket đó bị gán `UNASSIGNED` và **không được cộng vào `pocket_counts`**.
Ngay sau đó, logic phân loại trong `scripts/run_flypick_auto_daemon.py` kiểm tra:
- Nếu `total_pockets_found < 10` $\rightarrow$ hệ thống hiểu nhầm thành **VỈ BỂ / KHUYẾT TÚI** $\rightarrow$ gắp nhầm vào **`BOX 3`** dù vỉ thực tế còn nguyên 10 viên!

### Nguyên nhân 2: Model dự đoán trùng 2 class đè lên cùng 1 ô pocket (`IoU >= 0.45`)
Khi dữ liệu gán nhãn có sự nhập nhằng ranh giới giữa `pocket_ok`, `pocket_wrong` và `pocket_empty`, model sinh ra **2 bbox đè lên cùng 1 ô túi thuốc** (ví dụ cùng 1 ô vừa ra `pocket_ok` `0.52` vừa ra `pocket_wrong` `0.48`), vì YOLO chạy **Class-agnostic NMS mặc định hay Class-wise NMS**: với Ultralytics `detect`, NMS mặc định lọc trùng theo từng class riêng biệt (`agnostic_nms=False`), nên 2 class khác nhau trên cùng 1 ô sẽ **cùng sống sót**!
Hệ quả:
- Tổng pocket đếm được > 10 hoặc `pocket_wrong > 0` làm vỉ ĐẠT bị ném nhầm sang **`BOX 2`** (`SAI`), hoặc bị ghi đè logic slot trong `make_10_pocket_states()`.
- (Trong `dataset_tools/basler_yolo.py:69`, chính dự án đã viết sẵn hàm `find_overlapping_pockets(..., iou_threshold=0.45)` để bắt lỗi này.)

### Nguyên nhân 3: Gán nhầm giữa `blister_full` và `blister_partial`
Trong `scripts/run_flypick_auto_daemon.py`:
- Hễ `category_name == "blister_partial"` $\rightarrow$ lập tức phân loại **`BOX 3 (VỈ BỂ / GÃY)`** bất chấp bên trong có `pocket_ok` hay `pocket_empty`!
- Trong `vision/offline_board_demo.py:69` & `vision/tracking.py:58`, nếu model xuất hiện cả 2 bbox `blister_full` và `blister_partial` đè lên nhau (`IoU >= 0.85`): hệ thống phải trì hoãn bằng `TEMPORAL_DUPLICATE_HYPOTHESIS` hoặc coi là vỉ cha mơ hồ (`AMBIGUOUS_PARENT_OVERLAP` / nhiều vỉ cha bao cùng 1 pocket).

### Nguyên nhân 4: Dữ liệu quanh vạch Trigger `Y = 480 px` và trường hợp biên (nghiêng/lệch Y/bóng đổ) còn mỏng
Hệ thống chốt kết quả phân loại vỉ tại frame đầu tiên khi tâm vỉ vượt `TRIGGER_LINE_V = 480.0 px` (với `HYSTERESIS_V = 20.0 px`) và còn đủ trong ROI `[95, 110, 1210, 958]`. Nếu model chỉ ổn định ở tâm ảnh nhưng tụt confidence hoặc hụt 1 góc pocket ở vùng `Y = 400..550 px` hay khi vỉ lệch ngang Y `±15 mm`, sai số phân loại xảy ra ngay tại khoảnh khắc chốt queue.

---

## 4. Quy Tắc Gán Nhãn Bắt Buộc (Annotation Guidelines) Cho Bộ Dataset Mới

1. **Quy tắc Vỉ Cha (`blister_full` vs `blister_partial`):**
   - **`blister_full`:** Dùng cho **mọi vỉ nhựa còn nguyên hình dạng chữ nhật 2x5 (không gãy/rách/cắt góc)** — **BAO GỒM CẢ vỉ trống 10/10 ô, vỉ thiếu vài viên, và vỉ chứa viên sai**! Không được gán `blister_partial` cho vỉ nguyên vẹn chỉ vì bên trong trống thuốc.
   - **`blister_partial`:** Chỉ dùng khi **phôi vỉ nhựa thực sự bị gãy, cắt mất góc, thiếu ô vật lý, biến dạng cấu trúc vỉ**.
   - **Bao trọn 100% pocket:** Vẽ bbox vỉ cha ôm theo mép nhựa ngoài cùng của vỉ sao cho **mọi cạnh của cả 10 bbox pocket đều nằm hoàn toàn bên trong bbox vỉ cha** (không trùng mép, không lồi ra dù 1 pixel).

2. **Quy tắc Pocket (`pocket_ok`, `pocket_empty`, `pocket_wrong`) — Tuyệt đối 1 ô = 1 nhãn:**
   - Một vỉ nguyên (`blister_full`) có đúng **10 ô túi**, phải gán nhãn đủ cả **10 box pocket** (không bỏ sót ô trống — ô trống **phải** gán `pocket_empty`).
   - Kích thước bbox pocket: ôm sát vòng ép túi/viên bên trong rãnh vỉ, **chừa lề tối thiểu vài pixel bên trong đường viền bbox vỉ cha**, tránh vẽ rộng trùm ra mép vỉ hay lấn sang ô bên cạnh.
   - Quy ước ranh giới 3 trạng thái **nhất quán 100% toàn dataset**:
     - `pocket_ok`: Ô có đúng 1 viên thuốc chuẩn, nguyên vẹn, đúng độ sáng/hình dạng, nằm trong ô.
     - `pocket_empty`: Ô hoàn toàn không có viên thuốc (màng nhôm/nhựa rỗng).
     - `pocket_wrong`: Ô có viên lỗi — sai màu/khác độ sáng rõ rệt trên ảnh xám, viên vỡ/mẻ, lệch/chồng 2 viên, dị vật, viên khác kích thước.
   - **Cấm tuyệt đối:** Không bao giờ để 2 annotation pocket chồng nhau trên cùng 1 ô (IoU cao hoặc cùng tâm). Phải có bước script kiểm tra tự động sau khi gán nhãn!

3. **Ảnh Negative & Ca Khó Bắt Buộc Có:**
   - **Negative samples (10–15% số ảnh):** Ảnh băng tải trống hoàn toàn, băng tải có vệt phản quang đèn, tay người/gá chạm mép, hoặc vùng ngoài ROI $\rightarrow$ file label `.txt` **rỗng** (`split_dataset.py` hỗ trợ tự tạo file rỗng).
   - **Độ đa dạng vị trí & chuyển động:**
     - Vỉ chạy tĩnh lẫn chạy thật trên băng tải ở `2000–3500 mm/min`.
     - Vỉ lệch trái/phải theo trục Y (`-15 mm` đến `+15 mm` quanh tâm băng tải) và xoay nghiêng nhẹ (`±5°–12°`).
     - Vỉ đi qua vùng đầu ROI (`Y ≈ 150–300 px`), **giữa Trigger (`Y ≈ 450–520 px`)**, và vùng dưới (`Y ≈ 650–850 px`).
     - Các ca dễ nhầm lẫn: vỉ 10 ô trống hoàn toàn (`blister_full` + 10 `pocket_empty`), vỉ chỉ sai 1 viên ở góc, vỉ chỉ thiếu 1 viên ở góc, vỉ gãy 1 phần (`blister_partial`) có lẫn viên đạt và ô rỗng.
   - **Cân bằng số lượng instance theo class:** Đảm bảo `pocket_empty`, `pocket_wrong`, `pocket_ok` không bị chênh lệch quá lớn (ví dụ tránh 90% `pocket_ok` mà chỉ có 2% `pocket_wrong` khiến recall lớp sai thấp). Khuyến nghị tối thiểu vài trăm đến >1,000 instance cho mỗi lớp `pocket_*` và `blister_*`.

---

## 5. Quy Trình Kiểm Tra Chất Lượng Dataset & Huấn Luyện / Export

### Bước A — Audit file label `.txt` trước khi train (viết script kiểm tra trên dataset)
Mọi file `.txt` (chuẩn YOLO `cls cx cy w h`) nên vượt qua **4 kiểm tra tự động** sau trước khi bấm Train:
1. Chỉ chứa class ID thuộc `{0, 1, 2, 3, 4}`.
2. Không có 2 box pocket (`cls in {2,3,4}`) trùng nhau với `IoU >= 0.35` trong cùng 1 ảnh.
3. Mọi box pocket (`cls in {2,3,4}`) nằm bên trong một box vỉ cha (`cls in {0,1}`) với điều kiện `x1_p >= x1_parent` và `y1_p >= y1_parent` và `x2_p <= x2_parent` và `y2_p <= y2_parent`.
4. Số lượng box pocket bên trong mỗi `blister_full` phải bằng đúng **`10`** (nếu <10 hoặc >10 thì in tên ảnh để người gán nhãn sửa ngay trước khi train!).

### Bước B — Cấu hình Training khuyến nghị cho ảnh xám `Mono8 1280x960`
- `imgsz = 960` (khớp 100% lúc inference, không bị lệch tỷ lệ box nhỏ).
- `model = yolo26n.pt` (giữ tốc độ CPU ~`100–115 ms/frame`; không đổi sang bản quá nặng như `x`/`l` nếu chưa có GPU rời vì sẽ kéo tụt FPS dưới 5 FPS và tăng trễ dồn vỉ!).
- **Augmentation đề xuất khi train trên Ultralytics:**
  - `hsv_h=0.0, hsv_s=0.0` (vì ảnh `Mono8` 3 kênh xám bằng nhau; không giả lập đổi hue/saturation), chỉ dùng `hsv_v=0.25`–`0.35` (giả lập sáng/tối đèn vừa phải).
  - `degrees=8.0`, `translate=0.08`, `scale=0.10` (nhẹ, sát sai số thực tế trên băng tải).
  - `fliplr=0.5`, `flipud=0.5` (hợp lệ để học nhận diện pocket đủ 4 hướng góc), **không** bật `mosaic=1.0` suốt tới cuối mà nên `close_mosaic=15`–`20` ở các epoch cuối để bbox ôm khít chính xác từng `1 px` quanh pocket!
  - Chia dữ liệu theo **phiên/lượt chụp** (hoặc đảm bảo ảnh chụp liên tiếp burst giống hệt nhau không bị rò rỉ vừa nằm ở `train` vừa nằm ở `val`/`test` làm ảo chỉ số mAP).

### Bước C — Tiêu chí nghiệm thu trước khi đưa `best.pt` vào hệ thống thật
1. Kiểm tra metadata trên `yolo_basler_env\Scripts\python.exe`:
   - `model.task == "detect"`
   - `model.names == {0: 'blister_full', 1: 'blister_partial', 2: 'pocket_empty', 3: 'pocket_ok', 4: 'pocket_wrong'}`
2. Chạy `dataset_tools/basler_yolo.py` trực tiếp với camera Basler thật ở tốc độ `2000` và `3000 mm/min`:
   - Vỉ nguyên 10 ô đếm đúng `10/10` ổn định, **0 cảnh báo overlap (`IoU >= 0.45`)**, **0 pocket rớt ngoài vỉ cha** quanh `Y = 480 px`.
   - Thử các loại vỉ mẫu (Đạt 10/10, Thiếu 1..3 viên, Sai 1..2 viên, Trống 10/10, Vỉ bể) thấy khớp đúng nhãn mong muốn ở cả `10000 us` và `5000 us`.
3. Chép đè vào `D:\Blister_AI_System\models\best.pt` (nhớ lưu dự phòng 1 bản trước khi chép đè) và chạy test xác nhận bằng `vision\standalone.py` / `tests\test_vision_model_profiles.py` + `tests\test_vision_standalone.py`.
