# SCADA Frontend 3 — Events và Alarms

Ngày: 2026-09-11. Trạng thái: hoàn tất triển khai và kiểm tra bên dưới, chưa commit.
Repo: D:/Blister_AI_System. Baseline Frontend 2: 4331a097ec21634bd2352fc9dd5291a2b5648d97, working tree clean trước phase này.

## Thay đổi và API

- Hai trang placeholder thành Events/Alarms trong app shell/Auth hiện có. Không thay backend/domain/database, không thêm dependency hoặc control máy.
- Events dùng GET /events: start/end (input giờ local chuyển ISO có timezone), category, event_type, source, machine_run_id; limit=50 và cursor opaque trả từ backend. Newest first giữ thứ tự backend; Load more giữ bộ lọc đã Apply, không dùng input đang sửa. Refresh/Reset bắt đầu cursor mới. Tối đa 500 dòng đang hiển thị, yêu cầu thu hẹp bộ lọc khi chạm giới hạn; không tải toàn bộ DB.
- Events có time, category/type, message, source, actor, machine run và collection. Actor null là —; không edit/delete. Observer không có lựa chọn AUTH; server tiếp tục enforce policy. Lịch sử đọc thủ công để tránh đảo trang trong lúc xem.
- Alarms dùng GET /alarms/active và GET /alarms/history với cùng run_id từ snapshot. run_id chọn flow qua API hiện có, không có nghĩa chỉ alarm của một collection. Kiểm tra hai response cùng scope; hiển thị source/flow và thời điểm đọc.
- Active chỉ instance chưa clear, kể cả đã ACK. History chỉ instance đã clear trong tối đa 100 instance gần nhất API (API gốc có cả active). Nêu rõ giới hạn, không tạo pagination giả hoặc tuyên bố đây là toàn bộ lịch sử.
- Severity red/amber/gray; trạng thái ACK có marker riêng, không chuyển thành NORMAL. Hiển thị condition UNKNOWN khi nguồn thiếu/hết freshness, dựa last_observed_at/as_of và stale_after_seconds backend; alarm đã lưu không tự biến mất vì mất kết nối.
- Alarms refresh mỗi 5 giây khi đang xem, có refresh thủ công/loading/empty/error; bảng cuộn trong desktop cố định. Lỗi tải xóa danh sách để không nhận nhầm dữ liệu cũ là kết quả hiện tại. Không có active alarm không xác nhận máy NORMAL.
- Manager POST /alarms/{id}/ack dùng session/CSRF hiện có; không gửi username/actor/body. Disable khi chờ, chặn click trùng, báo lỗi/403, đọc lại active/history và snapshot sau thành công. Backend giữ first ACK khi retry. Observer không có control actionable và hàm ACK chặn request theo role.
- ACK chỉ xác nhận đã thấy; condition còn thì vẫn Active. Backend clear condition thì instance nằm History với cleared_at và lifecycle state. Không có nút CLEAR thủ công.
- Runtime strings dùng textContent/safe DOM. Không lưu token/password. Reuse 401 Login, 403 permission message; logout/role change invalidates dữ liệu và request cũ.

## Kiểm chứng

- Python unittest discover: 88 PASS / 0 FAIL / 0 ERROR. Backend Auth/ACK regression chạy với fake DB/network; giữ coverage actor session, role và ACK không CLEAR.
- JavaScript: 42 PASS / 0 FAIL. Thêm Events render/filter/cursor/reset/empty/error/null actor/XSS/response cũ; Alarms lifecycle/severity/UNKNOWN/empty/error, Manager/Observer/403, ACK busy/success/error/refresh và logout/role downgrade.
- node --check dashboard/dashboard.js và dashboard/history-ui.js: PASS. Venv pip check: PASS. git diff --check: PASS.
- Edge/Playwright: Events và Alarms tại 1366x768, 1920x1080 PASS; không page overflow hoặc pageerror. Đã xem ảnh 1366, bảng cuộn có kiểm soát.
- Browser có session fixture riêng, route payload đọc từ MAIN; load-more 50→100, AUTH filter 6 events và ACK fixture một POST không body, giữ acknowledged active, Observer không nút ACK, XSS an toàn PASS. Đây không phải login/ACK thật trên backend. Request HTTP không session /events trả 401 thật.
- MAIN current_database() = blister_ai; chỉ đọc snapshot/run/event/alarm. Đọc được event gateway (3), AUTH (6), machine run và connection, cùng trang cursor kế tiếp. Query ALARM_ACKNOWLEDGED trả 0; không bịa alarm audit. Active trả 0, history trả 72 tại lần đọc; các số này là quan sát tại thời điểm smoke.
- Runtime ACK trên MAIN: NOT TESTED. FakePLC có alarm tự nhiên nhưng chưa có phiên Manager xác thực để hoàn tất flow trong lượt này, đồng thời không có active tại lần đọc. Không yêu cầu/in password, không insert SQL demo, không tạo account/session giả trên server. Cần smoke với Manager thật để xác minh ACK→condition clear→History xuyên suốt trên MAIN; kết quả frontend fixture không thay thế bước này.

## Phạm vi dữ liệu và bàn giao

Không ghi/reset/xóa lịch sử MAIN, không migration, không thay .env/credential/backend/SQL/dependency. Backend local đã mở để phục vụ browser; helper, JSON đọc MAIN và screenshot nằm .runtime/ ngoài Git. Không tích hợp thiết bị thật, không bắt đầu History/chart/export/email/Phase 4.

Files: dashboard/index.html, dashboard/style.css, dashboard/dashboard.js, dashboard/history-ui.js (mới), tests/dashboard.test.cjs, PROJECT_CONTEXT.md, Documentation/FIX_PROGRESS.md, tài liệu này.
