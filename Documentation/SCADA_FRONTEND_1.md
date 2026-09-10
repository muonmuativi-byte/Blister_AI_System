# SCADA Frontend 1 — Login / App Shell / HOME

Ngày 2026-09-10. Checkpoint database docs: d8d808e (docs: complete main database promotion); working tree clean trước frontend. Frontend chưa commit.

## Phạm vi và giao diện

Giữ HTML/CSS/JavaScript, không framework/dependency mới. Tên hệ thống BLISTER PACK INSPECTION & SORTING SCADA SYSTEM. Header/nav/footer cố định trong viewport; panels có border, desktop-first. Source độc lập quality, RUN xanh, STOP xanh lam, UNKNOWN/STALE/OFFLINE xám, CRITICAL đỏ, WARNING hổ phách.

Navigation theo yêu cầu Frontend 1: HOME, OVERVIEW, PRODUCTION, VISION, EVENTS, ALARMS, HISTORY. Sáu trang sau là placeholder rõ chưa triển khai, không bảng/biểu đồ/dữ liệu giả. AI là panel riêng trong HOME; không thêm trang riêng ở phase này. Không tự gộp nghiệp vụ Production/Vision.

HOME: Machine bên trái, Production trên giữa, sơ đồ feeder→conveyor→sensor→vision→sorting→OK/NG ở giữa, Vision/Active Alarm phía dưới, AI bên phải có cuộn riêng và input cố định. Sơ đồ tĩnh mô tả chức năng, không giả vị trí hoặc trạng thái thiết bị. Không ACK UI hoặc Start/Stop control.

## API từng vùng

| Vùng | API / field |
| --- | --- |
| Login / session | POST /auth/login → GET /auth/me; khởi động GET /auth/me; POST /auth/logout |
| Header + Machine | GET /snapshot: run.source, current_machine, as_of |
| Production | Cùng snapshot: vision_status; totals theo collection, tỷ lệ backend trên OK+NG |
| Current machine run | GET /machine-runs?collection_run_id=<snapshot.run.id>; chỉ ACTIVE thuộc collection và telemetry FRESH mới hiện ID |
| Vision | Cùng snapshot: products[0], nhãn kết quả đã lưu và timestamp; không heartbeat camera |
| Active Alarm | Cùng snapshot: active_alarms; ưu tiên CRITICAL/WARNING, không lấy latest-alarm hoặc history để suy ra active |
| AI | POST /ai-chat, question + run_id đang xem; CSRF cùng origin, chỉ phân tích |

Snapshot là cùng transaction read-only ở backend cho các panel chính. Machine-runs là request riêng nên nếu lỗi/không nhất quán trả UNKNOWN, không phỏng đoán phiên hiện tại. Mặc định HOME chọn collection mới nhất của backend; chưa có bộ chọn lịch sử/flow. Không sửa API/backend/database.

## Auth và freshness

- Không polling trước login; login thành công phải xác nhận /auth/me. Hiển thị username/role; Observer/Manager đều xem và hỏi AI, không có điều khiển/ACK trong HOME. Backend vẫn enforce quyền.
- Password xóa khỏi input sau submit; không browser storage. CSRF chỉ trong memory, cookie same-origin. 401 về Login và xóa dữ liệu/chat; 403 thông báo không đủ quyền. Response cũ không khôi phục dữ liệu sau logout; logout lỗi không giả revoke thành công.
- Tuổi mẫu tăng bằng monotonic performance time gồm thời gian request; mỗi 500 ms kiểm tra ngưỡng stale. FRESH không được gọi là PLC connected.
- STALE/DISCONNECTED/ENDED/NO_DATA/UNKNOWN/invalid: RUN và servo UNKNOWN, speed —. Source SIMULATION vẫn giữ đúng nguồn. API error xóa dữ liệu panel cũ.
- Statistics và Vision khi stale vẫn có thể xem dưới nhãn LỊCH SỬ/KHÔNG LIVE hoặc kết quả đã lưu với thời điểm. Không có collection/data thì —, không tự 0.
- Active alarm mất quality không bị clear: giữ severity/count đã lưu, ghi điều kiện hiện tại UNKNOWN. Empty list chỉ NORMAL khi fresh/assessment ASSESSED, còn lại UNKNOWN.
- ERROR/TIMEOUT tính riêng, totals phải khớp. Không gán đơn vị speed/inspection time chưa được xác minh.
- AI Enter gửi, Shift+Enter xuống dòng, IME không gửi sớm; loading/chặn concurrent send/lỗi rõ. Dùng textContent/DOM. Không machine command.

## Kiểm chứng

- Python: 88 PASS / 0 FAIL / 0 ERROR.
- JavaScript: 21 PASS / 0 FAIL; cập nhật tests theo HOME snapshot thay chart/history/ACK UI đã loại khỏi scope. Backend regression Auth/ACK còn nguyên.
- JS syntax, pip check, git diff --check PASS.
- Browser Edge headless qua Playwright có sẵn; backend uvicorn thật 127.0.0.1:8000 dùng MAIN blister_ai. Trang Login thật và GET snapshot không cookie trả 401 PASS.
- HOME visual/navigation/offline/chat scroll dùng session fixture chỉ trong browser test riêng và snapshot đọc READ-ONLY từ MAIN. Không bypass Auth backend, không tạo user/session trong DB; không coi đây là browser login thật.
- 1366x768 và 1920x1080: không horizontal page overflow, các panel không vertical overflow với snapshot hiện có; chat dài có vùng cuộn riêng. Không pageerror. Đã xem ảnh Login/HOME 1366.
- Ảnh ignored: .runtime/scada-login-1366.png; .runtime/scada-home-1366.png; .runtime/scada-home-1920.png. Header LAYOUT REVIEW trên HOME là fixture kiểm tra, không user thực hoặc UI runtime mặc định.
- Không migration, không ghi dữ liệu mới trên MAIN, không đổi .env/credential; không chạy FakePLC/VisionPro/PLC hoặc Ollama. Backend local đã được khởi động để review, PID/log nằm trong .runtime ignored.

## File và giới hạn

Sửa dashboard/index.html, dashboard/style.css, dashboard/dashboard.js, tests/dashboard.test.cjs; cập nhật PROJECT_CONTEXT.md, FIX_PROGRESS.md, SCADA_DASHBOARD_DESIGN.md và báo cáo này. Không commit frontend.

Auth MAIN thật đã PASS ở phase trước qua CLI/ASGI của người dùng. Chưa kiểm chứng login hai role trong browser với UI mới, TLS/LAN, AI model trả lời thật hoặc máy thật. Manager ACK vẫn thuộc phase ALARMS; không đưa trở lại HOME chỉ để giữ test UI cũ.

Dừng Frontend 1 để review; không tự mở rộng Phase 2.
