# Product Recipe V1 draft — operator review

Ngày tạo: 2026-10-29. Nguồn duy nhất: Basler `REAL_LIVE`, session `c23fe8a6-aca1-4d3a-b983-fa6dd0fd12b5`, generation `633eed84-ee00-478a-8685-2dfcdba79900`, Object UID `2885404e-5836-5543-a0a5-6941908293f3`.

Recipe: `vision/config/product_recipes/blister_live_2x5_draft_20261029.json`. Trạng thái `PROPOSED`; production release `BLOCKED`. Product code chưa biết và không được tự đặt.

## Evidence đo được

- 307 frame nguồn, 305 confirmed observations của một UID.
- 305/305 observation có đúng 10 pocket được tracker gán `ASSIGNED` cho parent; tất cả là raw class `pocket_ok`.
- Bố cục đo được tách thành hai hàng, mỗi hàng năm cluster trong cả 305 usable frame.
- Parent `blister_full` confidence 0.964918–0.968525; pocket confidence 0.964530–0.975088.
- Max normalized distance từ sample tới median slot là 0.007292. Đây là độ phân tán detector trong một phiên tĩnh, không phải tolerance đã nghiệm thu.
- Model profile `V1_BLISTER_POCKET`, SHA256 `46449a5a6dc1e55a914da3a5faecef8a2013fddc03459856409d5377ea6da321`.
- Setup `P1-A-20261016-132546`; calibration `PROVISIONAL`; Detection ROI revision cũng `PROPOSED`. Không có MACHINE/TCP hoặc ground truth.

Pocket centers là median của tâm bbox pocket, chuẩn hóa theo bbox parent. Số 1–10 trong preview tương ứng R1C1..R1C5 rồi R2C1..R2C5, trái sang phải theo ảnh. Hướng đánh số này cần operator xác nhận.

| Preview # | Slot draft | X normalized | Y normalized | Samples | Max radius |
|---:|---|---:|---:|---:|---:|
|1|R1C1|0.170506|0.268217|305|0.007292|
|2|R1C2|0.341397|0.273311|305|0.007267|
|3|R1C3|0.514364|0.275166|305|0.006280|
|4|R1C4|0.683880|0.278542|305|0.005679|
|5|R1C5|0.851736|0.272013|305|0.006161|
|6|R2C1|0.173630|0.728678|305|0.006973|
|7|R2C2|0.342725|0.731466|305|0.006582|
|8|R2C3|0.514471|0.733042|305|0.006551|
|9|R2C4|0.683969|0.729139|305|0.006389|
|10|R2C5|0.852422|0.723636|305|0.006056|

Preview đánh số: `.runtime/product_recipe_v1/live-draft-20261029/pocket_slots_numbered.png`. Bảng đầy đủ gồm mean/P05/P95/std nằm trong recipe và `pocket_slots.csv`. Ảnh gốc không bị sửa.

## Các giá trị đề xuất, chưa được chấp nhận

| Field | Draft | Cơ sở | Trạng thái |
|---|---:|---|---|
| Expected pocket count | 10 | mode=10 trong 305/305 observations | PROPOSED_FROM_MEASURED; operator phải xác nhận thông số sản phẩm |
| Layout | 2 × 5 | cluster center trong 305 frames | PROPOSED_FROM_MEASURED; operator xác nhận orientation/numbering |
| Minimum detection confidence | 0.96 | làm tròn xuống min đo được 0.964530 | PROPOSED; chưa thử lỗi/che khuất |
| Slot tolerance normalized | 0.015 | 2× max measured radius rồi làm tròn lên | PROPOSED; chỉ một run tĩnh |
| Temporal confirmation | 3 complete frames | policy bảo thủ ban đầu | PROPOSED; chưa thử tốc độ/defect thật |
| Missing | phải có `pocket_empty` rõ ràng | absence không phải defect | PROPOSED policy |
| Occlusion | incomplete visibility → reject frame/UNKNOWN | chống missing giả | OPERATOR_APPROVAL_REQUIRED |
| Multiple defects/ambiguity | UNKNOWN | chưa có priority được duyệt | OPERATOR_APPROVAL_REQUIRED |

Association giữ nguyên code hiện có: full pocket bbox phải nằm trong đúng một parent, parent track phải tồn tại và ownership phải là `ASSIGNED`. Draft không thay tracker.

## Kết quả trước và sau diagnostic

| Chạy | Official result | quality_valid | Diagnostic proposal | Accepted frames | Motion eligible |
|---|---|---:|---|---:|---:|
| Không recipe | UNKNOWN/code0 | false | none | 0 | false |
| Draft recipe, `--diagnostic-draft` | UNKNOWN/code0 | false | OK/code1, confidence 0.964530 | 305/305 | false |

Diagnostic OK chỉ nói rằng cùng dữ liệu dùng để đo draft khớp lại chính draft đó. Nó không phải independent validation và không chứng minh accuracy. Result lưu tại `.runtime/product_recipe_v1/diagnostic-live/quality_result_example.json`, với `rejection_reason=RECIPE_NOT_APPROVED_DIAGNOSTIC_ONLY` và `production_release_allowed=false`.

Production loader từ chối draft trước khi tạo output. Recipe chỉ dùng production khi `approval_status=APPROVED` và có đủ `approved_by`, `approved_at_utc`, `approval_evidence`. `save_recipe_draft`, `save_approved_recipe` và `load_recipe` đều fail nếu schema/version/provenance/approval không hợp lệ.

## Quy trình ground truth thật

1. Operator xác nhận product code và recipe revision trước khi ghi mẫu. Không đổi model/ROI/tracker giữa các mẫu cùng revision.
2. Thu riêng các vật mẫu đã được kiểm tra vật lý cho OK, MISSING, BROKEN và WRONG_MODEL. Mỗi vật/UID là một ground-truth unit; không gán nhãn từng frame như các vật khác nhau.
3. Lưu nguyên session/generation/Object UID, hash `frames.jsonl`, danh sách frame review và ảnh kiểm tra vật lý. Source chỉ được `REAL_LIVE` hoặc `REAL_REPLAY` của dữ liệu thật.
4. Frame che khuất hoặc ownership mơ hồ phải có disposition EXCLUDE, `quality_label=null`; không ép nhãn defect.
5. Dùng một phần dữ liệu thật để điều chỉnh threshold và một tập độc lập để validation. Không đưa synthetic/test fixture vào confusion matrix thật.
6. Hai người hoặc một operator cùng evidence ký `reviewed_by`, timestamp và defect notes. Tool `scripts.quality_ground_truth` kiểm schema, provenance và từ chối nguồn synthetic/test.
7. Chỉ tính confusion matrix theo Object UID sau khi đủ bốn class theo kế hoạch nghiệm thu do operator phê duyệt. Hiện chưa đặt số mẫu tối thiểu vì chưa có acceptance plan.

Required record contract nằm tại `vision/quality_ground_truth.py`: `vision-quality-ground-truth/v1`, full UID identity, recipe revision, REAL source, disposition, label, reviewer, defect notes, frames hash và frame IDs. Không có ground-truth record nào được tự tạo trong task này.

## Operator cần xác nhận

- Product code/tên thật và model SHA trên có đúng product đang review không.
- Vỉ thật có đúng 10 pocket, bố cục 2×5 và thứ tự số trên ảnh không.
- Chấp nhận hoặc chỉnh 0.96, 0.015, ba frame sau khi có mẫu lỗi/occlusion thật.
- Chấp nhận policy absence≠MISSING, incomplete visibility→UNKNOWN và conflict→UNKNOWN.
- Cung cấp approval evidence; hệ thống không tự đổi `PROPOSED` thành `APPROVED`.

Một hành động tiếp theo: operator mở preview đánh số và recipe JSON, ghi lại product code cùng quyết định chấp nhận/chỉnh các mục count/layout/numbering/threshold/temporal/policy trong một approval record.

