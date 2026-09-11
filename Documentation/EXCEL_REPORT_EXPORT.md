# Phase 5 — Excel Report / Export

Ngày 2026-09-11. Baseline a16c388 (Frontend 4), working tree clean trước phase. Hoàn tất, chưa commit.

## Endpoints và workbook

| Endpoint GET | Scope | Sheets |
| --- | --- | --- |
| /exports/history.xlsx?machine_run_id=<UUID> | Selected machine run | Summary, Products, Telemetry |
| /exports/events.xlsx | start/end, category, event_type, source, collection_run_id, machine_run_id | Events |
| /exports/alarms.xlsx?run_id=<collection UUID> | Flow của collection đang xem | Active, History |

Backend FastAPI tạo XLSX bằng openpyxl==3.1.5 mới thêm vào requirements (dependency phụ et-xmlfile==2.0.0 được pip cài). Response binary trong memory, MIME XLSX và Content-Disposition có timestamp UTC/context. Không lưu export permanent, không background job. Frontend chỉ gửi scope/filter rồi download Blob; không dựng workbook từ DOM.

History yêu cầu chọn run và tải thành công; nút ghi Export selected run. Filter danh sách giúp chọn run, không dùng để cắt products bên trong selected run. Summary reuse snapshot. Products xuất mọi kết quả hoàn tất của run, khác bảng UI chỉ hiện 10 gần nhất. Telemetry lấy samples liên kết chính xác run_id/machine_run_id, chỉ normalized timestamp/source/connected/running/servo_ready/speed. Disconnected speed là unavailable. Không địa chỉ PLC, đơn vị speed/inspection chưa xác minh, SIMULATION không benchmark máy thật. ACTIVE chưa final; INTERRUPTED không suy diễn duration.

Events dùng đúng eventFilters đã Apply, không lấy input đang sửa, không dùng cursor màn hình làm điểm bắt đầu. Reuse EventQuery và list_events với cursor chuẩn, trang 200, cùng role/include_auth. Xuất tất cả kết quả phù hợp trong giới hạn; Observer không xuất AUTH. Không xuất arbitrary metadata/payload, password/hash/session/token. Actor null là —.

Alarms pin collection đã dùng để đọc active/history, reuse list_alarms/read_instances theo flow. Active chứa cả ACK còn active; History chỉ cleared trong 100 instance gần nhất của API, giống panel hiện tại. Không trình bày phần giới hạn này như toàn bộ lịch sử alarm. ACK và CLEAR có cột/timestamp riêng.

Mỗi report đọc trong một transaction REPEATABLE READ readonly để giữ các sheet nhất quán khi có dữ liệu mới. Service snapshot/list_events/list_alarms được bổ sung cursor nội bộ để reuse transaction; default API/UI/AI vẫn giữ contract và giới hạn cũ. Không duplicate aggregate, không migration/schema/architecture mới.

History tối đa 10000 products và 10000 telemetry samples; Events tối đa 10000 dòng; Active alarms có cap an toàn tương tự. Vượt cap trả 413, không âm thầm truncate. Events có thể thu hẹp filter; History quá lớn hiện chưa có export từng phần. Alarm History giữ limit100 hiện tại.

## Chất lượng và an toàn workbook

Title/header rõ, các bảng có freeze A6/autofilter, column widths và row height theo dữ liệu, wrap text, fill xen kẽ nhẹ. Timestamp là Excel datetime UTC có label; tỷ lệ lưu dạng số thập phân với format 0.00%. Unknown dùng —, không tự zero. Summary là snapshot domain, không công thức tính lại từ một tập products giới hạn.

Mọi string ghi với cell type text, kể cả ký tự bắt đầu =/+/-/@; không formula/hyperlink từ runtime data. Allowlist cột và bỏ metadata/payload không cần thiết. Filename backend chỉ kind/UUID/timestamp; frontend chỉ chấp nhận filename XLSX ký tự an toàn. Header no-store reuse middleware. Cả Observer/Manager có auth như API nguồn; không thay Auth hoặc tạo account.

Frontend có loading/disabled/error/retry, timeout120s, MIME validation, filename response. Logout/401 hủy download và về Login; 403 báo quyền. Response về muộn sau đổi filter/selected run/role/session không tạo download sai scope. Nút Alarms chờ có collection và dữ liệu đã đọc.

## Kiểm chứng

- Python: 100 PASS / 0 FAIL / 0 ERROR. Gồm 8 tests export mới: binary API auth/role/filter/filename/MIME, XLSX mở hợp lệ/sheets/headers/typed values, empty, invalid/oversize, text formula injection, không xuất metadata secret, scope và shared readonly transaction.
- JavaScript: 53 PASS / 0 FAIL. Thêm download selected run, applied Events filter/cursor-free, pinned Alarm collection, filename, không upload dataset, loading/double-click, 413/403/MIME, 401/logout và response cũ.
- Syntax dashboard.js/exports.js/history-ui.js/run-history.js PASS; pip check PASS; git diff --check PASS. Một helper in log gặp Windows console encoding sau khi tests đã thành công; không ảnh hưởng source/workbook, các check còn lại đã chạy xong.
- MAIN runtime export PASS đã xác nhận: current_database()=blister_ai, transaction readonly. History run ENDED source SIMULATION: 1 product và 2 telemetry samples, summary/result counts khớp SQL; workbook mở hợp lệ. Events category=MACHINE/source=SIMULATION: 75 rows; Alarm History: 72 rows, Active:0.
- MAIN API ASGI dùng auth fixture cô lập, không login/session DB write; domain/service/SQL MAIN thật. Không reset/delete/insert/migration/FakePLC. Không chạy lại MAIN export ở lượt hoàn tất sau khi người dùng xác nhận PASS.
- Đã import/render và xem cả 6 sheet bằng artifact-tool: Summary/Products/Telemetry/Events/Active/History. Không worksheet trống ngoài ý muốn; headers/timestamp/rates/scope đọc được. Kiểm tra lưu/mở bằng openpyxl; chưa mở trong Microsoft Excel desktop thật.
- Browser Edge 1366x768: download History/Events/Alarms PASS; filename từ backend và bytes downloaded khớp ba XLSX MAIN đã tạo, filter/scope đúng, lỗi503 cho retry, không pageerror/page horizontal overflow. Browser session và route fixtures cô lập; không tuyên bố đây là login/download end-to-end với session thật. Backend local được mở lại để phục vụ UI.

## Bàn giao

Sửa backend/main.py; database/service.py/events.py; dashboard/index.html/style.css/dashboard.js/history-ui.js/run-history.js; requirements.txt; tests/dashboard.test.cjs. Thêm backend/excel.py, backend/reports.py, database/reports.py, dashboard/exports.js và tests/test_excel_reports.py. Cập nhật PROJECT_CONTEXT.md, FIX_PROGRESS.md và tài liệu này.

Helper, XLSX, ảnh render/download và logs chỉ trong .runtime ignored; không stage/commit runtime artifacts. Không Email/schedule/PDF/PLC/VisionPro/AI redesign. Không Excel chart mới vì không cần thêm để đáp ứng báo cáo. Dừng chưa commit để review Phase 5.
