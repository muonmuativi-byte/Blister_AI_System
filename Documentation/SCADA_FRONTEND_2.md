# SCADA Frontend 2 — Overview / Production / Vision

Ngày 2026-09-10. Baseline Frontend 1: 4d65ed34d4a90e07c9a0a579688869754ec769a9. Working tree clean trước phase; Frontend 2 chưa commit.

## Phạm vi triển khai

Reuse shell, Auth và HOME. Observer/Manager xem cùng ba trang; không thêm control hoặc ACK. Events/Alarms/History vẫn placeholder. Không Chart.js/CDN/dependency mới, không backend/SQL/config thay đổi.

OVERVIEW: Feeder → Conveyor → Sensor → Vision → Classification → Sorting → OK Output / NG Reject. Từng block ghi NOT AVAILABLE vì contract hiện tại không có telemetry riêng; không suy diễn RUNNING/IDLE/FAULT từ máy tổng thể, kết quả Vision hoặc alarm tổng. Dải trạng thái tổng hiển thị machine RUN/STOP/UNKNOWN, speed, servo, source, freshness và active machine run. Latest product/result luôn ghi kết quả đã lưu và timestamp.

PRODUCTION: thống kê đúng active machine run, Total/OK/NG/ERROR/TIMEOUT, tỷ lệ backend trên OK+NG, sorted count/mismatch. Bảng tối đa 10 kết quả, có time/ID/result/defect/sorted-to/inspection time. Không tính sản lượng từ ID, không tải toàn bộ lịch sử. Không active run/freshness/matching scope thì xóa số live và bảng, hiện lý do; không dùng collection totals thay thế.

VISION: latest inspection, source/result/defect/time/sorted-to và thời điểm đã lưu. Vision status NOT AVAILABLE vì không có heartbeat riêng; NG/ERROR/TIMEOUT không suy diễn thành lỗi phần cứng camera. Summary và defect distribution lấy tổng collection, ghi collection ID/as_of và lịch sử khi stale. Inspection time SIMULATION được ghi rõ mô phỏng, đơn vị chưa xác minh, không benchmark máy thật. Dùng bảng phân bố lỗi, không chart trang trí.

## API và freshness

- GET /snapshot: HOME/Overview, latest product và Vision summary/defects.
- GET /machine-runs?collection_run_id=...: chọn đúng một ACTIVE thuộc collection hiện tại.
- GET /snapshot?run_id=...&machine_run_id=...: Production chỉ lấy snapshot khớp collection + machine_run, telemetry FRESH/running=true.
- Session, polling, timeout, CSRF và response-generation guard giữ nguyên cơ chế hiện có. Không route/backend mới.
- Source SIMULATION độc lập freshness. STALE/DISCONNECTED/UNKNOWN/API error không giữ số live cũ. Vision lịch sử vẫn có nhãn rõ; API error xóa kết quả/summary.
- Snapshot Production có đồng hồ freshness riêng: request máy tổng mới không làm snapshot Production cũ trở lại fresh khi request lọc đang chậm.
- Request scoped lỗi/mismatch/response cũ sau logout không khôi phục dữ liệu; không fabricate số mặc định.
- Runtime string qua textContent/createElement; result class whitelist. Cả bảng product và phân bố defect đã thử payload XSS.

## Kiểm chứng

- Python unittest: 88 PASS / 0 FAIL / 0 ERROR.
- JavaScript: 31 PASS / 0 FAIL (21 coverage nền + 10 tests phase này).
- Node syntax, pip check, git diff --check PASS.
- MAIN read-only xác nhận current_database()=blister_ai, snapshot source SIMULATION. Không migration/DB write/account/password/history thay đổi.
- Browser Edge headless: ba trang ở 1366x768 và 1920x1080, không page horizontal overflow, panel không cắt nội dung dữ liệu đã kiểm tra; table cuộn trong vùng riêng khi 10 dòng, không cuộn mất shell. Không pageerror.
- Backend thật GET /snapshot không cookie trả 401. Page data dùng snapshot MAIN read-only và session fixture trong context browser riêng; thêm fixture active run/result types/XSS để kiểm tra Production có dữ liệu. Không bypass Auth backend hoặc ghi fixture vào MAIN.
- Browser DISCONNECTED/API error xóa production/vision theo contract. Đã xem ảnh ba trang 1366, trong đó Production populated là fixture.
- Ảnh ignored .runtime/phase2-overview-1366.png, phase2-production-1366.png, phase2-vision-1366.png và tương ứng -1920; populated/XSS fixture: phase2-production-fixture-1366.png. Header LAYOUT FIXTURE không phải tài khoản thật.

## File và giới hạn

Sửa dashboard/index.html, dashboard/style.css, dashboard/dashboard.js, tests/dashboard.test.cjs; cập nhật PROJECT_CONTEXT.md và Documentation/FIX_PROGRESS.md; tạo tài liệu này.

Chưa browser login thật với user/password trong lượt này; Auth MAIN đã kiểm chứng phase trước. Chưa heartbeat/trạng thái từng subsystem, đơn vị thiết bị thật, PLC/VisionPro/control, chart/history/Excel/email. Production hiện tại chủ đích không hiển thị totals của phiên đã đóng; HOME/Vision vẫn có collection history gắn nhãn.

Dừng chưa commit để review Frontend 2, không tự triển khai Phase 3.
