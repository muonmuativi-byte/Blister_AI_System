# SCADA Frontend 4 — History và Charts

Ngày 2026-09-11. Repo D:/Blister_AI_System. Baseline Frontend 3 d101b26 đã commit và clean trước phase. Phase 4 đã hoàn tất: offline/browser và MAIN read-only History smoke PASS; chuẩn bị commit theo phê duyệt.

## Layout và hành vi

HISTORY reuse Auth/navigation/shell công nghiệp, Observer và Manager cùng xem. Header ghi rõ Recorded machine runs / Không phải LIVE. Filter From/To, Apply, Reset và Refresh phía trên; danh sách machine runs bên trái, selected run/products/charts có vùng cuộn riêng bên phải. Desktop 1366x768 và 1920x1080. Bảng rộng cuộn ngang trong panel, không làm overflow toàn trang.

Danh sách newest first theo backend, có Start/End, Status/Duration, Source, End Reason/Collection. Nút Start chọn run và marker selection. Không tự chọn một run rồi coi là live. ACTIVE luôn End —, chưa final; INTERRUPTED duration —, mốc cuối không được coi là observed STOP. Duration ENDED dùng duration_seconds backend.

Selected run hiển thị ID, source, Start/End/Duration/status/as_of, Total/OK/NG/ERROR/TIMEOUT, OK/NG rate, pending, sorted, mismatch. Giá trị missing/invalid là —; zero chỉ hiển thị khi backend xác nhận số hợp lệ. Summary toàn run, không đếm từ Product ID hoặc chỉ 10 rows. Lịch sử không dùng live freshness, không bị timer HOME xóa. ACTIVE là snapshot tại lần đọc, không auto-poll History; Refresh tải lại danh sách rồi chọn lại run.

Products có time, ID, result, defect, sorted_to, inspection time, source. API hiện chỉ 10 kết quả gần nhất, nêu rõ không phải toàn bộ history và chưa pagination. Empty/loading/error rõ. Response khác collection/machine run/source bị từ chối; response cũ sau filter/reset/selection/logout/role change không khôi phục dữ liệu cũ.

## API và thay đổi backend tối thiểu

- GET /machine-runs vẫn trả list tối đa 100, default và collection_run_id cũ giữ nguyên. Thêm start/end optional: timezone-aware, inclusive theo started_at, không phải overlap toàn khoảng hoạt động. Lọc SQL trước ORDER BY started_at DESC,id DESC LIMIT 100; không lọc một trang 100 tại client rồi giả full database.
- UI datetime-local chuyển sang ISO UTC; Reset bỏ filter, trở lại 100 run mới nhất. API không có pagination; thu hẹp khoảng thời gian để xem các run cũ. Khoảng reversed/naive/invalid trả 422 và không mở DB transaction.
- GET /snapshot?run_id=<collection>&machine_run_id=<selected>: reuse product_scope, vision_status aggregate và products. Kiểm tra scope/source trước render. Không dùng machine_status hoặc current_machine của collection làm telemetry history cho selected run.
- Chỉ sửa backend/main.py và database/service.py cho hai filter; không endpoint/schema/migration/aggregate/domain mới. Query dùng tham số và transaction(readonly=True).

## Charts có dữ liệu hỗ trợ

Không còn Chart.js trong frontend hiện tại, không thêm thư viện/CDN. Dùng SVG native, runtime values textContent/createElementNS; axes/title và SVG title tooltip/aria-label tại data point.

- OK vs NG distribution: count từ vision_status toàn selected run; không gồm ERROR/TIMEOUT (có trong summary). Nếu không có OK/NG hoặc aggregate không hợp lệ thì empty, không giả chart zero.
- Inspection time: điểm theo inspection_timestamp, fallback product timestamp khi field thiếu, tối đa 10 products; chỉ finite nonnegative time và timestamp hợp lệ. Trục thời gian local, đơn vị inspection chưa xác minh, tooltip có timestamp/ID/value/source. SIMULATION được ghi rõ là mô phỏng, không benchmark máy thật.
- Production cumulative và speed: NOT AVAILABLE. Backend hiện không trả series theo machine run. Không lấy collection average/latest speed hoặc cộng 10 latest products để giả cumulative toàn run.

## Kiểm chứng và giới hạn runtime

- Python unittest discover: 92 PASS / 0 FAIL / 0 ERROR. Bổ sung service/API filter tests và HTTP ASGI tests cho hai role, valid/invalid/timezone/range. DB/network trong unit tests được mock.
- JavaScript: 49 PASS / 0 FAIL. Coverage list/select, ACTIVE/ENDED/INTERRUPTED, filter/reset, empty/missing, scoped counts/all result types/products/chart mapping, errors/scope mismatch, safe DOM và invalidation pending request.
- node --check dashboard/dashboard.js và dashboard/run-history.js: PASS; pip check PASS; git diff --check PASS.
- Browser Edge/Playwright fixture: HISTORY hai role tại 1366x768/1920x1080 PASS; 2 SVG charts, table/detail scroll, không page overflow hoặc pageerror. Filter/reset/error, selection/counts, tooltip title/aria-label và literal XSS PASS. Đã xem ảnh 1366 và thu gọn chiều cao charts còn 220px.
- HTTP GET /machine-runs không session trả 401 thật. Browser session/data là fixture cô lập tại browser, không bypass server Auth và không tạo account/session MAIN. Không được coi đây là smoke History từ MAIN.
- MAIN read-only inspection NOT TESTED/blocked: kết nối 127.0.0.1:5432 refused; Docker Linux engine pipe không tồn tại sau khi mở Desktop. Không in .env/secret, không đổi DB config. Tên blister_ai là cấu hình dự án; current_database() chưa đọc được lượt này.
- Không ghi/reset/xóa MAIN, không migration, không PLC/Vision/Gateway simulation producer. Backend local được mở để phục vụ browser static và kiểm tra unauthenticated401; .runtime chứa helper/payload/ảnh ignored.

## Tiếp tục khi Docker/PostgreSQL sẵn sàng

Từ repo, helper ignored .runtime/phase4_read.py chỉ gọi service/transaction read-only, assert current_database()='blister_ai', kiểm tra boundary start=end trên timestamp thật, lấy tối đa 100 runs và snapshot có product trong tối đa 20 run đầu để review. Chạy bằng Python -B qua runpy.run_path từ repo để giữ module path. Sau đó node .runtime/phase4_browser.cjs tự dùng payload MAIN mới và session fixture; báo tách biệt khỏi login thật. Không chạy migration hoặc chèn fixture vào DB. Chưa chốt runtime MAIN cho tới khi hai bước này PASS.

Files: backend/main.py, database/service.py, dashboard/dashboard.js, dashboard/history-ui.js, dashboard/index.html, dashboard/style.css, dashboard/run-history.js (mới), tests/dashboard.test.cjs, tests/test_machine_runs.py, tests/test_auth.py, PROJECT_CONTEXT.md, Documentation/FIX_PROGRESS.md, tài liệu này.

Dừng chưa commit, không bắt đầu Excel/email/control/Phase tiếp theo.


## Chốt MAIN History runtime smoke — 2026-09-11

Mục này thay thế trạng thái blocked ở lần kiểm tra trước bên trên.

- Xác nhận current_database() = blister_ai và transaction_read_only = on. Không insert/update/delete/reset/migration, không chạy FakePLC; không đổi runtime source trong lượt chốt này.
- GET /machine-runs và /snapshot qua FastAPI ASGI dùng query/DB MAIN thật: 38 runs, newest first đúng. start/end inclusive, start-only, end-only, khoảng tương lai rỗng: 4 checks PASS.
- Summary OK/NG/ERROR/TIMEOUT/total/rates của cả 38 runs khớp SQL read-only độc lập; danh sách latest products khớp thứ tự/ID SQL và machine_run_id/collection_run_id. Chọn ENDED có products để smoke.
- Browser History MAIN payload: completed run summary/products, SIMULATION, lifecycle ACTIVE/ENDED/INTERRUPTED PASS. OK/NG chart tooltip values khớp aggregate; inspection chart có 1 điểm hợp lệ từ run thật. Hai viewport 1366x768/1920x1080 PASS, không pageerror/page overflow. Filter rỗng/reset và lỗi đọc có state phù hợp.
- MAIN không có run không products trong 38 runs đã đọc: trường hợp empty-products không kiểm chứng bằng MAIN; regression offline phase này đã PASS. Không tạo dữ liệu chỉ để có case rỗng.
- Auth fixture chỉ trong process ASGI kiểm thử và browser context cô lập; không login/tạo session trên MAIN, không đổi Auth của backend đang chạy. Đây là smoke History với dữ liệu MAIN, không phải xác minh login browser thật. HTTP không session vẫn 401.
- Giữ kết quả offline đã PASS: Python92/JS49, syntax/pip. git diff --check PASS trước commit. Helpers/receipts/screenshots .runtime ignored. Phase 4 đủ điều kiện commit; không Excel phase.
