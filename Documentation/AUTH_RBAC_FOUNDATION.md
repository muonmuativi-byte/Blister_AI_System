# Authentication + RBAC — bàn giao 2026-09-09

Checkpoint trước phase: `3783428bab62019cf4ec5294211b39739fdd8cd8` (`feat: add event audit foundation`). Working tree clean trước phase. Auth phase **chưa commit**; migration **chưa chạy**, chưa tạo tài khoản thật.

## Kiến trúc

Auth nhỏ dựa trên FastAPI dependency + server-side session PostgreSQL. Không thêm auth framework, JWT hoặc public registration. Domain/database vẫn dùng service nội bộ; HTTP là ranh giới xác thực và phân quyền. `ai_agent.context_builder` gọi snapshot trực tiếp, không HTTP vòng về backend nên không cần user cookie cho luồng nội bộ. Không cấp quyền điều khiển PLC cho AI hoặc bất kỳ endpoint mới nào.

Mật khẩu dùng **Argon2id** qua `argon2-cffi==25.1.0`, salt do thư viện sinh; rehash khi tham số thư viện thay đổi và login thành công. Không tự viết thuật toán hash. SHA256 trong code chỉ dùng cho token session ngẫu nhiên 256 bit và giá trị CSRF dẫn xuất, **không dùng hash mật khẩu**. Tham khảo [argon2-cffi API](https://argon2-cffi.readthedocs.io/en/stable/api.html).

Dependency trực tiếp mới chỉ argon2-cffi. Đã cài vào venv để test; dependency kéo theo argon2-cffi-bindings, cffi, pycparser. Không thay phiên bản FastAPI/psycopg2/Pydantic cũ, không thêm SMTP, httpx hoặc framework Auth. `pip check` PASS.

## Schema migration 006

`006_auth.sql` thêm:
- `users`: UUID id, username unique/canonical lowercase, password_hash, role CHECK đúng OBSERVER/MANAGER, is_active, created_at, last_login_at.
- `auth_sessions`: UUID id, token_hash unique, user_id FK, created_at, expires_at, revoked_at. Timestamp TIMESTAMPTZ.

Không sửa 001–005, không seed account; các actor ID lịch sử không bị ép FK vào users hoặc backfill giả. Dữ liệu Auth mới chỉ được ghi khi người dùng chủ động chạy bootstrap/login sau khi schema được triển khai. Account PostgreSQL trong .env khác với user đăng nhập SCADA.

## Bootstrap tài khoản

Sau review và sau khi migration 001→006 được kiểm chứng/áp dụng ở môi trường đã chọn, chạy trong **PowerShell tại D:\Blister_AI_System**:

```powershell
.\venv\Scripts\python.exe -B -m database.users create --username hieu.manager --role MANAGER
.\venv\Scripts\python.exe -B -m database.users create --username ca.observer --role OBSERVER
```

Tên ở trên chỉ là ví dụ, thay theo tài khoản muốn tạo. CLI hỏi mật khẩu hai lần bằng getpass, không hiển thị, không nhận password qua argument/env; nếu terminal không ẩn được thì dừng. Mật khẩu mới 12–128 ký tự. Username 3–64 ký tự ASCII chữ/số/`_ . -`, lưu lowercase. Username trùng bị từ chối, không ghi đè tài khoản cũ. Kết quả thành công chỉ in username/role, không password/hash.

**Chưa chạy hai lệnh này.** Không có tài khoản/mật khẩu mặc định hoặc account bí mật lúc backend start. .env local giữ nguyên; .env.example chỉ thêm cấu hình origin và thời hạn session không có credential thật.

## Session/cookie và CSRF

- Login hợp lệ tạo token ngẫu nhiên 32 byte, cookie HttpOnly, SameSite=Strict, Path=/; DB chỉ giữ digest. Token không nằm trong response JSON hoặc audit. Login lại thành công đổi token và revoke cookie phiên cũ nếu có; các browser khác có thể có session riêng.
- Expiration tuyệt đối mặc định 8 giờ, cấu hình `BLISTER_SESSION_HOURS` từ 1–24. `/auth/me`/polling không gia hạn. Logout revoke phía server trước khi xóa cookie; session hết hạn/revoked/user inactive trả 401. Role và is_active được đọc lại từ DB ở mỗi request, không tin role cũ trong browser.
- `BLISTER_WEB_ORIGIN` mặc định `http://127.0.0.1:8000`. Chỉ cho HTTP trên loopback. LAN phải cấu hình origin HTTPS thực tế; cookie tự dùng Secure và tên `__Host-scada_session` khi HTTPS. HTTP local dùng `scada_session`. TrustedHost chỉ chấp nhận hostname đã cấu hình.
- Frontend dùng URL tương đối và credentials same-origin. Mở dashboard qua backend, không mở index.html bằng file:// và không dùng origin khác cấu hình. Với mặc định: `http://127.0.0.1:8000/dashboard/`.
- `/auth/me`/login trả user công khai, expires_at và CSRF token dẫn xuất từ session. CSRF chỉ giữ trong bộ nhớ JS; không localStorage/sessionStorage. POST có cookie yêu cầu Origin chính xác + X-CSRF-Token. Login chưa có session yêu cầu Origin chính xác + X-SCADA-Request=1. Không bật CORS cho origin ngoài.
- Responses có Cache-Control: no-store; lỗi validation không echo input password/hash/token. Cookie flags và CSRF là các lớp riêng; tham khảo [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
- Giới hạn login: 10 request hợp lệ về cấu trúc mỗi IP/60 giây/process, tối đa 4096 bucket; quá giới hạn trả 429. Đây là guard cho triển khai local, chưa throttle phân tán qua nhiều worker/proxy hoặc chống brute-force cấp triển khai.

## Policy endpoint/role

| Endpoint | Policy |
|---|---|
| GET `/`, `/health`, static `/dashboard/*` | Public; root chuyển tới dashboard/login, static không chứa dữ liệu runtime |
| POST `/auth/login` | Public nhưng có origin/custom-header/validation/rate guard |
| GET `/auth/me` | Session hợp lệ |
| POST `/auth/logout` | Session hợp lệ + CSRF |
| Các GET monitoring `/events`, `/runs`, `/machine-runs`, `/snapshot`, `/machine-status`, `/analytics/all`, `/production-summary`, `/vision-summary`, `/vision-result`, `/machine-data`, `/alarms/active`, `/alarms/history`, `/alarm-history`, `/latest-alarm`, `/ai-diagnosis` | OBSERVER hoặc MANAGER |
| POST `/ai-chat` | OBSERVER hoặc MANAGER + CSRF, chỉ phân tích đọc |
| POST `/alarms/{alarm_instance_id}/ack` | MANAGER + CSRF |

Không publish `/docs`, `/redoc`, `/openapi.json` trong phase này. Các API runtime cũ giữ response nghiệp vụ; thay đổi có chủ đích là HTTP phải login. Gọi Python service trực tiếp vẫn là nội bộ đáng tin, không phải cách phân quyền HTTP.

Observer đọc dữ liệu vận hành, sản lượng, Vision, alarm, run/history, events và AI; không ACK/control. Manager thêm ACK. Theo mục quyền của thiết kế SCADA, category AUTH được lọc khỏi `/events` của Observer ngay trong SQL; Manager xem được. Cursor gắn cả phạm vi này, không tái dùng cursor Manager cho Observer. Các nhóm vận hành/ACK audit vẫn xem được. Chưa triển khai supervisory command, quản trị user/đổi role qua web hoặc full History UI.

401: session thiếu/sai/hết hạn hoặc login bị từ chối. 403: role không đủ hoặc Origin/CSRF sai. 404: UUID alarm hợp lệ nhưng không có resource. 422: input/schema/cursor sai. 429: login rate limit. DB không sẵn sàng vẫn 503, không đổi thành đăng nhập thành công.

## ACK và Event/Audit

Manager ACK lấy user UUID/username từ session đã xác thực; body gửi username/actor_id không được sử dụng. acknowledged_by lưu UUID của user, acknowledged_at do DB tạo. ACK không clear condition; retry giữ ACK đầu tiên và không thêm audit lần hai.

LOGIN_SUCCESS, LOGIN_FAILED, LOGOUT dùng Event foundation. LOGIN_FAILED cho username không có/password sai/inactive có cùng phản hồi chung; audit không ghi username do client gửi, password, token hoặc hash. Request bị chặn trước login (validation/origin/rate) không tạo thêm LOGIN_FAILED, tránh spam audit.

ALARM_ACKNOWLEDGED có actor ID/name từ Manager, liên kết alarm instance/collection/machine run nếu có. ACK và event cùng transaction; lỗi audit rollback ACK. Không tạo generic event trên mỗi GET. Hàm ACK nội bộ cũ vẫn tương thích; audit_actor chỉ được tầng đã xác thực cung cấp, không tự tạo user cho caller legacy. Không backfill audit cho ACK cũ.

## Frontend foundation

Thêm login form, user/role, logout và vùng chọn alarm chưa ACK dành cho Manager. Observer ẩn vùng ACK nhưng backend mới là nơi quyết định quyền. Không redesign các panel SCADA. UI ACK hiện chọn instance đang active/chưa ACK; endpoint cũng giữ khả năng ACK sau CLEAR của lifecycle cũ nhưng chưa có history ACK UI đầy đủ.

Lúc khởi động chỉ gọi /auth/me, chưa polling monitoring trước login. Token/password không lưu trong storage. Input mật khẩu được xóa sau submit. Logout/401 ẩn dashboard, xóa dữ liệu/chat/chart và chặn response cũ của session trước khôi phục live. Session được kiểm tra lại mỗi 30 giây; monitoring 401 cũng đưa về login. Logout lỗi mạng thông báo chưa xác nhận logout, không giả rằng cookie server đã bị revoke.

## Files

Tạo: `core/auth.py`, `backend/auth.py`, `database/auth.py`, `database/users.py`, `database/migrations/006_auth.sql`, `tests/test_auth.py`, tài liệu này.

Sửa: `backend/main.py`, `core/settings.py`, `database/alarms.py`, `database/events.py`, dashboard HTML/JS/CSS, requirements.txt, .env.example, tests/dashboard.test.cjs và các fixture kiểm tra route Alarm/Event/Product/MemoryDB. Cập nhật PROJECT_CONTEXT, FIX_PROGRESS và ghi chú SCADA design. Không sửa PLC/Vision/AI implementation hoặc migrations 001–005.

## Kiểm chứng và giới hạn

- **88 Python PASS / 0 FAIL / 0 ERROR**, gồm 74 regression tests trước phase và 14 Auth tests mới.
- **13 JavaScript PASS / 0 FAIL**, gồm 9 tests cũ + 4 Auth/UI tests mới; JS syntax PASS; git diff --check PASS; pip check PASS.
- Auth tests gọi ứng dụng ASGI thật (routing/dependencies/cookies/status), DB giả, chặn psycopg2/requests/socket.connect khi request chạy. Windows tạo socketpair nội bộ cho event loop trước tripwire; không kết nối backend HTTP, DB, PLC hoặc dịch vụ ngoài.
- Lượt test đầu lỗi fixture socketpair Windows, lazy included-router của FastAPI 0.141 và DOM chưa tạo username. Đã sửa fixture đúng nguyên nhân, không bỏ kiểm tra quyền hay làm yếu assertion nghiệp vụ; bộ đầy đủ sau sửa PASS. Test cũ từng yêu cầu chưa có ACK API nay chỉ bảo vệ các route GET cũ, quyền ACK mới được test HTTP 401/403/200 riêng.
- Argon2 hash/verify thật được kiểm tra trên dữ liệu test chỉ ở memory; audit không chứa password/token; role downgrade/inactive/expiry/logout/CSRF và rollback ACK audit đều được test.
- Chưa chạy migration, chưa ghi DB/tạo user thật, chưa khởi động backend/gateway/Ollama hoặc thiết bị. Có đọc tài liệu chính thức và tải dependency từ PyPI; tests không gọi dịch vụ thật.
- Chưa kiểm chứng PostgreSQL DDL/concurrency/query plan, browser/cookie HTTPS thực, reverse proxy/TLS/LAN, load/rate-limit đa worker; chưa là security audit độc lập.
- Chưa user management/reset password/change password UI, session cleanup/retention, idle timeout riêng, MFA hoặc quản lý toàn bộ session qua web. Không email/Excel/notification worker hoặc lệnh PLC.

Dừng chưa commit để review. Bước tiếp theo đề xuất: review diff Auth → checkpoint Git → kiểm thử PostgreSQL cô lập cho schema 001–006, bootstrap và browser login/ACK trên simulation. Không tự chạy migration hoặc bootstrap trước review.
