# Standalone V1.3 — V0 + five-class blister/pocket

2026-10-20. **OFFLINE INTEGRATION PASS; BASLER LIVE V1.3 PENDING OPERATOR TEST.** Operator báo V1.2 LIVE/Reset đã kiểm chứng trên hardware; task này không mở camera/PLC và không dùng kết quả đó làm nghiệm thu model V1 mới. HEAD705ecff, mọi thay đổi chưa commit giữ nguyên.

## Audit và model thật

- Guard gây lỗi ở `standalone_session.py::_run`; P2 map_result cũng chỉ chấp nhận Blister, BaslerBridge lọc class Blister, tracker chỉ cho class Blister. Overlay/GUI ghi cố định V0. Sửa những điểm này bằng profile + helper dùng chung; không tạo Vision Engine/camera owner/tracker thứ hai.
- V0: detect, `{0: Blister}`, SHA256 `8dd19738476dcdb0101aa6e9f7b235f625fc3bda58f2c148569fc6bbc0d84cf5`.
- V1 thật: `D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt`, task detect; `0 blister_full, 1 blister_partial, 2 pocket_empty, 3 pocket_ok, 4 pocket_wrong`. SHA256 `46449a5a6dc1e55a914da3a5faecef8a2013fddc03459856409d5377ea6da321`.
- Checkpoint V1 ghi train Ultralytics8.4.183, model yolo26n.pt, imgsz960, data `/content/data.yaml`; runtime hiện8.4.155, không nâng dependency. Load/inference thực thành công, không suy ra tương thích mọi artifact/model khác.
- ZIP `Blister_Pack_Final_Dataset.v1-dataset_final_1.yolo26.zip` cạnh best.pt có data.yaml cùng5names, README ghi481images; **không có dataset hash để chứng minh checkpoint được train từ đúng ZIP**. Các PNG trong folder broken/missing/ok/Wrong_model không được coi là BMP Basler độc lập hay ground truth. Không sửa weights/annotations/data, không retrain.
- V3 định nghĩa kết quả sản phẩm OK/MISSING/BROKEN/WRONG_MODEL; V1 định nghĩa hình dạng vỉ và nhãn hốc. Chưa có quy ước xác nhận `blister_partial→BROKEN` hay `pocket_wrong→WRONG_MODEL`. Không map trực tiếp, không xuất quality_final/reject/routing. Profile xác nhận schema, không xác nhận chất lượng model/dataset.

## Hành vi V1.3

`model_profiles.py` là helper thuần về schema/ownership, không sở hữu model/camera/worker. Giữ tên/ID class gốc. Hai class vỉ đi vào MultiObjectTracker hiện hữu; class thay đổi không tham gia association, nhưng pixel/time/size/ambiguity gates vẫn áp dụng. Pocket không đi vào tracker.

Ownership: **toàn bộ bbox pocket phải nằm trong đúng một bbox vỉ**. Không có →UNASSIGNED; nhiều bbox cha→AMBIGUOUS. Không lấy confidence cao nhất để đoán owner. Gán parent detection index trước tracking, rồi parent_track_id theo association thật. Cha không có track hợp lệ→PARENT_TRACK_UNRESOLVED, không tạo ID cho pocket. Các raw detections vẫn đầy đủ.

Near-duplicate bbox vỉ có IoU≥0.85 được giữ trong raw/unresolved_blisters và tạm không tạo track cho cả hai; không gộp thành một sản phẩm hoặc chọn class thắng. Đây là chính sách chẩn đoán hình học, chưa nghiệm thu cho vỉ chồng lấp. Hai vỉ tách nhau giữ hai ID. Gate/expiry P4 không đổi; các frame bị defer có thể tạo LOST ngắn hạn.

Mỗi frame JSONL có raw_detections, pockets/class/confidence/bbox/candidate owners, unresolved blisters; mỗi active track có class và pocket_counts E/O/W của **frame hiện tại**, không cộng dồn hốc qua frame. LOST có counts=null/NOT_OBSERVED, không dùng counts cũ. expected_pockets=null, recipe TBD, quality NOT_EVALUATED với lý do mapping/recipe chưa xác minh. Không suy 10hốc là recipe chỉ vì ảnh đang thấy10hốc.

Temporal quality aggregation chưa implement: history đã có generation/track/frame/capture clock/raw evidence cho bước sau; cần recipe, visibility/completeness, dedup hốc, frame correlation và tiêu chí persistence được duyệt. Không vote OK/NG từ một frame.

ROI/H chỉ áp dụng tâm bbox vỉ; track ROI REJECT không có BOARD. Pocket không có BOARD/PICK. Calibration PROVISIONAL, calibration_valid=false, machine_ready=false và PLC LIVE LOCKED giữ nguyên.

## Model selection / UI / lifecycle

- Setup/files giữ các đường dẫn và Browse. Khi Browse model, cùng worker slot inspect local task/names/hash/version ở nền; không mở camera. Start cũng kiểm lại model thật. Schema/task khác bị từ chối trước source acquisition.
- Không hardcode model V0 cũ trong GUI; model lấy `BLISTER_VISION_MODEL` nếu có, nếu không để trống và chọn Browse. P2/P4 CLI cũ vẫn chỉ cho V0; V1.3 chạy qua Standalone/session, không tự mở rộng mọi CLI.
- Chỉ inspect/chuyển model khi worker đã dừng (IDLE/STOPPED/COMPLETED; lỗi phải xử lý trước khi vận hành lại). Khi đang bận, Browse/entry bị khóa, session API từ chối Start/inspect thứ hai. Mỗi Start tạo fresh tracker/new generation; model cũ không giữ giữa phiên. Reset vẫn Stop→Reset→Start; không đổi calibration/safety, không xóa lịch sử.
- Setup hiển thị path/profile/task/names/count/full SHA/train version; dataset UNVERIFIED. FULL hiện class vỉ, pocket counts, unassigned/ambiguous/unlinked, expected TBD, quality reason và profile/model. SIMPLE cùng session, ưu tiên preview. Bbox vỉ nét dày/ID; pocket nét mảnh có class/confidence, không tô “quality OK”.
- Một SDK LatestImageOnly và một latest UI packet như trước. Không queue inference vô hạn; LIVE có host_acquisition_age_ms, processing UTC và camera capture clock riêng. Tuổi host nhận frame không bao gồm exposure→host; TTL điều khiển vẫn chưa duyệt. Replay không dùng thời gian inference thay capture.
- Overlay/session JSON bổ sung fields; Web publisher vẫn lọc Blister theo contract V0. Không publish payload V1 vào Backend/Web hiện tại. Chỉ tách helper normalization từ bridge, không thay Web schema/transport.

## Kiểm chứng thực

Runtime mới: `.runtime/vision_standalone/v13-review-20261020-01/`. Không overwrite artifacts/sessions cũ.

Baseline trước sửa101PASS. Sau sửa **112PASS/0FAIL/0SKIP**: profiles11 + Standalone20 + tracking17 + P2/ROI9 + calibration39 + capture8 + bridge8. Tests mock/synthetic kiểm tra một/nhiều vỉ, owner ngoài/chồng lấp, parent duplicate, full→partial, chỉ pocket không vỉ, ROI reject, schemas/tasks/IDs, reset/switch V0→V1→V0, history, generation, busy worker và no-camera guard. Không gọi đây là AI accuracy PASS.

Chạy **hai model thật** trên cùng60BMP Basler gốc1280×960/manifest/hash/capture timestamps P4 qua VisionSession:

| Chỉ tiêu | V0 | V1 |
|---|---:|---:|
| Frame xử lý |60|60|
| Blister observations đưa vào tracker |60|53|
| New track / expired |1 /0|1 /0|
| Lost events |0|5|
| ROI pass /reject (observations) |14 /46|16 /37|
| Median inference CPU |39.81ms|70.52ms|
| Mean/max inference CPU |93.91 /3344.82ms|73.68 /184.71ms|

V0 detection/time/track fields cũ khớp reference P4; model warm-up khiến max V0 lớn, không so mean để kết luận V1 nhanh hơn. V1 chạy imgsz960 theo checkpoint, V0 giữ640; cùngconf0.40.

V1 raw:60blister_full +7blister_partial +600pocket_ok. 7frame có hai bbox vỉ gần trùng bị defer;70pocket AMBIGUOUS;530pocket ASSIGNED trên53frame. Tracker không sinh ID thứ hai;5lost transitions rồi reassociation,0expiry. Đây là dấu hiệu cần review duplicate full/partial của model, không tự hạ RMS/đổi annotation/gates hay giả quality.

Frame30: T00001, blister_full confidence≈0.960, pixel≈(584.17,512.20), BOARD≈(46.897,24.248)mm PROVISIONAL;10pocket_ok trong frame, expected count vẫnTBD. Khác center V0 do model bbox khác, H không thay đổi.

Median70.52ms tương ứng khoảng14.18inference/s, thấp hơn nguồn camera31.79FPS; đây là benchmark offline trên PC, không chứng minh LIVE đạt realtime. Camera LIVE sẽ bỏ qua frame khi xử lý chậm; cần test ID/gap/age với V1 thực trước nghiệm thu.

Artifacts: `real-verification.json`; `real-sessions/run-20261020T112238676633Z/` (V0), `real-sessions/run-20261020T112247252963Z/` (V1), mỗi thư mục frames.jsonl/summary.json. `V1-frame-00/30/59.png` +JSON; V0 tương ứng. `gui-v1-full.png`, `gui-v1-simple.png`, `gui-v1-setup.png` là cửa sổ Tk thật hiển thị **saved real result**, không LIVE mới. UI Reset/view/metadata checks trong gui-review.json.

Thiếu evidence thật: pocket_empty, pocket_wrong, vỉ partial độc lập đã xác nhận, hai vỉ cùng frame và owner không chắc chắn. Chuỗi hiện tại không có ground truth các lỗi; chưa kết luận precision/recall/quality. Cần BMP gốc và operator xác nhận nhãn, recipe/expected pockets, định nghĩa full/partial và quy tắc chất lượng trước bước tiếp theo.

## Operator RUN sau offline PASS

Đóng phiên cũ bằng Stop→chờ source closed→Exit để nạp source mới. Windows PowerShell, một lệnh tự chứa:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'; $env:BLISTER_VISION_MODEL='D:\KhoaHocDoAn\Main!!!\Pylon_Viewer\Dataset(Fake)\best.pt'; & 'D:\KhoaHocDoAn\Tailieu_Khoahoc\YOLOV11\Folder_TakePic_ToTrain\yolo_basler_env\Scripts\python.exe' -X utf8 -B 'D:\Blister_AI_System\run_vision.py'
```

1. Setup/files→Browse model nếu cần; kiểm profile V1/taskdetect/5class/hash. Start REPLAY REAL trước, FULL xem pocket counts/unassigned, SIMPLE xem preview.
2. Stop/chờ kết thúc; camera không bị Viewer/worker khác giữ. Chọn BASLER LIVE, xác nhận setup đúng rồi Start với vỉ tĩnh và cơ cấu an toàn. Không khởi động motor/PLC từ ứng dụng.
3. Theo dõi New/Lost/Expired, full/partial chồng nhau, confidence, FPS/age; không coi 10pocket_ok là quality OK. Stop→Reset→Start, đổiSIMPLE/FULL; xác nhận không còn pocket state cũ sau Reset.
4. Để regression, Stop rồi Browse model V0 cũ; Start phải profileV0 và generation mới. Gửi session summary/frames và screenshot nếu có lỗi. Không đổi model giữa phiên.

Lệnh operator chỉ mở ứng dụng IDLE; task đã chạy runner/session/GUI offline, không tự thực thi Basler LIVE. Không PLC/Ladder/encoder, motion, train, model/dataset/calibration changes, commit/tag/push.
