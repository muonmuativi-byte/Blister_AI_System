# Cloudflare Tunnel cho Web SCADA — C1 preparation và C2 runtime verification

Cập nhật: 2026-09-23 (Asia/Saigon). C1 đã commit `058e9985fc287dd4acb7bf1e385f0fd71c4e6cab`; C2 Quick Tunnel thật đã kiểm chứng và dừng sạch. Baseline `08f938223710f19123248ee92b5a33855412b2bc` / tag `simulation-baseline-v1` vẫn là mốc simulation đóng băng. MAIN vẫn là `blister_ai`; C2 không migration/reset. Mitsubishi PLC và VisionPro/camera thật **NOT INTEGRATED**.

## Kết quả Phase C2 — real Quick Tunnel

- Docker cloudflared tạo public HTTPS hostname `*.trycloudflare.com` và kết nối thành công tới FastAPI Windows qua `http://host.docker.internal:8000`. Actual hostname không được lưu ở đây vì Quick Tunnel là tạm thời và có thể đổi mỗi lần recreate.
- Public `/dashboard/`, CSS/JS/static, protected APIs và navigation **PASS**. FastAPI vẫn bind `127.0.0.1:8000`. Tunnel không publish PostgreSQL 5432, Ollama 11434, Gateway hay PLC protocol.
- Observer thật login qua HTTPS, `/auth/me=OBSERVER`, giữ session khi chuyển trang và refresh. HOME, OVERVIEW, PRODUCTION, VISION, EVENTS, ALARMS và HISTORY đều tải dữ liệu/render; SIMULATION hiển thị rõ. Observer read-only và không có ACK action.
- Manager thật login, `/auth/me=MANAGER`, UI role và session sau refresh **PASS**. Đã logout trước shutdown.
- `TrustedHostMiddleware` chấp nhận đúng hostname public; POST login qua exact public Origin/CSRF **PASS** mà không tắt bảo vệ. Cookie dùng nhánh HTTPS `__Host-scada_session`, `Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/`, không Domain. Browser tool không cung cấp cookie inspector; evidence là actual HTTPS login/session persistence kết hợp cấu hình server đã kiểm tra.
- Điện thoại Wi-Fi OFF, 4G/5G ON mở `/dashboard/` đầy đủ: **REMOTE DIFFERENT-NETWORK PASS**.
- AI Assistant qua Cloudflare/FastAPI/Ollama: **PASS transport**, một response, không duplicate, không machine command. Chất lượng diễn giải một số số liệu mô phỏng chưa chính xác vẫn là **KNOWN LIMITATION** của AI.
- Authenticated History và Events export qua public session trả HTTP 200; UI báo tải và filename hợp lệ: **EXCEL THROUGH CLOUDFLARE PASS**. In-app Browser giữ blob trong vùng tải nội bộ và không cung cấp file path Windows, nên openpyxl không mở lại được chính artifact C2; bytes/workbook generator đã được xác nhận ở Phase 5.
- Một lần cloudflared QUIC idle timeout/reconnect làm login UI nhận HTML thay JSON; refresh khôi phục session đã tạo. Đây là **KNOWN LIMITATION** về thông báo lỗi/retry khi Quick Tunnel chập chờn, không có source fix trong C2.
- PostgreSQL đang publish trên host `0.0.0.0:5432` và `[::]:5432`: **SECURITY FOLLOW-UP** cần harden riêng. Cloudflare Tunnel không forward cổng này; C2 không đổi container/firewall.
- MAIN có ghi runtime dự kiến từ Gateway/FakePLC SIMULATION và các thao tác auth/audit/report; không migration, reset, delete hay SQL test data thủ công.
- Sau thu evidence: Gateway/backend Tunnel dừng, Compose down xóa tunnel container/network; backend Local được khởi động kiểm tra `/dashboard/` HTTP 200 rồi dừng. Runtime Python/JavaScript/SQL không đổi; không bắt đầu C3.

## Tunnel làm gì

```text
Trình duyệt từ Internet
  → Cloudflare Edge (HTTPS)
  → cloudflared trong Docker Desktop
  → http://host.docker.internal:8000
  → FastAPI trên Windows, lắng nghe 127.0.0.1:8000
  → /dashboard/ và các API cùng origin
```

Tunnel chỉ chuyển lưu lượng **Web/FastAPI**. Nó không chuyển PostgreSQL, Ollama, giao thức PLC hay cổng nội bộ của Gateway ra Internet; không chạy lệnh điều khiển máy; không thay Gateway hoặc cơ chế đăng nhập của FastAPI. FastAPI vẫn truy cập các dịch vụ nội bộ theo cấu hình sẵn có. Docker Desktop dùng `host.docker.internal` để container tìm máy host; `127.0.0.1` trong container là chính container đó. [Docker: kết nối từ container đến host](https://docs.docker.com/desktop/features/networking/networking-how-tos/).

Compose C1 chỉ có một service `cloudflared` từ image chính thức `cloudflare/cloudflared:latest`, không publish port, không mount Docker socket/token/.env, không dùng privileged và không nối vào container PostgreSQL. Compose đặt entrypoint và command thành `cloudflared tunnel --no-autoupdate --url http://host.docker.internal:8000` một cách tường minh, tránh phụ thuộc vị trí của `--no-autoupdate` trong entrypoint mặc định của image. `latest` thay đổi theo thời gian; phiên bản/digest cần ghi nhận khi thật sự pull trong C2, chưa có chính sách pin image ở project. [Cloudflare Tunnel setup](https://developers.cloudflare.com/tunnel/get-started/), [Dockerfile chính thức](https://github.com/cloudflare/cloudflared/blob/master/Dockerfile).

## Bằng chứng kiến trúc và kiểm chứng C1

- API, `/dashboard/`, Auth và exports cùng FastAPI; frontend dùng URL tương đối và cookie cùng origin. `/ai-chat` hiện là POST HTTP thường trả JSON, **NO QUICK-TUNNEL SSE BLOCKER DETECTED**; đây không phải kết quả kiểm thử AI qua Internet.
- `BLISTER_WEB_ORIGIN` được đọc khi import backend. Host từ origin này là danh sách cho phép duy nhất của `TrustedHostMiddleware`; login yêu cầu `Origin` bằng chính origin đã cấu hình, header `X-SCADA-Request: 1`, và POST có session yêu cầu CSRF. GET trang hoạt động chưa chứng minh login/POST hoạt động. Cookie session HTTPS là `__Host-scada_session`, `Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/`; `Secure` dựa trên **origin cấu hình HTTPS**, không dựa vào HTTP giữa Docker và Windows.
- Launcher C1 đặt `--proxy-headers --forwarded-allow-ips 127.0.0.1`, không tin header forwarded từ mọi IP. Docker → FastAPI trên máy này đã được thử cô lập: container gọi `host.docker.internal:8000`, FastAPI đang bind `127.0.0.1:8000`, nhận `GET /` và trả 307 `/dashboard/`. Log cho thấy peer `127.0.0.1`. Probe có `X-Forwarded-Proto: https` tạo redirect HTTPS; Host sai trả 400. Đây là probe nội bộ, **không phải** bằng chứng proxy header/Host/cookie qua Cloudflare thật.
- Cloudflared chỉ đổi địa chỉ origin khi proxy request; theo source của Cloudflare, HTTP Host của request được giữ trừ khi cấu hình `httpHostHeader`, nên Compose C1 không đặt tùy chọn đó. Đây là suy luận từ source, phải kiểm tra bằng phiên HTTPS thật ở C2. [Cloudflared origin proxy source](https://github.com/cloudflare/cloudflared/blob/master/ingress/origin_proxy.go), [Origin parameters](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/origin-parameters/). Cloudflare cung cấp `X-Forwarded-Proto`; Uvicorn chỉ xử lý proxy header từ peer được tin cậy. [Cloudflare HTTP headers](https://developers.cloudflare.com/fundamentals/reference/http-headers/), [Uvicorn settings](https://uvicorn.dev/settings/).
- Một backend chỉ chấp nhận **một Web Origin tại một thời điểm**. Khi cấu hình origin public, request bằng Host localhost có thể bị 400 và login localhost có thể bị 403; đây là hệ quả của ranh giới Auth hiện hành. Khi hostname Quick Tunnel đổi, phải khởi động lại backend với origin mới và đăng nhập lại trên hostname mới.

## Chạy LOCAL (PowerShell trên Windows)

Từ thư mục `D:\Blister_AI_System`, tại terminal **Backend**:

```powershell
.\scripts\start_scada_backend.ps1 -Mode Local
```

Mở `http://127.0.0.1:8000/dashboard/`. Script dùng `venv\Scripts\python.exe`, đặt origin chỉ trong process backend và chạy Uvicorn foreground trên `127.0.0.1:8000`. Dùng Ctrl+C để dừng. Script không khởi động PostgreSQL, Gateway, Ollama hay Docker; các dịch vụ cần thiết phải được vận hành riêng như trước. Nếu port 8000 đã có process khác, xử lý process đó theo chủ sở hữu; script không tự kill.

Có thể kiểm tra cú pháp/giá trị origin mà **không khởi động backend**:

```powershell
.\scripts\start_scada_backend.ps1 -Mode Local -ValidateOnly
.\scripts\start_scada_backend.ps1 -Mode Tunnel -Origin 'https://example.trycloudflare.com' -ValidateOnly
```

## Cách chạy Quick Tunnel thử nghiệm

Quick Tunnel là công cụ development/testing, tạo hostname ngẫu nhiên `*.trycloudflare.com`, không có SLA. Giới hạn hiện được Cloudflare công bố là 200 request đang xử lý đồng thời (vượt mức trả 429) và không hỗ trợ Server-Sent Events. Vì URL thay đổi sau mỗi lần tạo, Compose đặt `restart: "no"`; không lưu URL ngẫu nhiên vào `.env`. Không mount cấu hình named tunnel trong Quick Tunnel. [Cloudflare Quick Tunnels](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/).

Từ `D:\Blister_AI_System`, terminal **Docker/Tunnel** của C2:

```powershell
docker compose -f deploy/cloudflare/compose.quick-tunnel.yml config
docker compose -f deploy/cloudflare/compose.quick-tunnel.yml up
```

Chờ log in ra URL dạng `https://<random>.trycloudflare.com` và **tự sao chép nguyên hostname thật**, không lấy ví dụ trong tài liệu làm URL. Lúc này backend LOCAL nếu đang chạy thì dừng bằng Ctrl+C, rồi mở terminal **Backend** và chạy:

```powershell
.\scripts\start_scada_backend.ps1 -Mode Tunnel -Origin 'https://<random>.trycloudflare.com'
```

Mở `https://<random>.trycloudflare.com/dashboard/` từ trình duyệt. Có thể xem log và container bằng terminal Docker khác:

```powershell
docker compose -f deploy/cloudflare/compose.quick-tunnel.yml logs -f cloudflared
docker ps --filter "name=blister-cloudflared"
```

Để dừng, dùng Ctrl+C ở terminal Tunnel, sau đó:

```powershell
docker compose -f deploy/cloudflare/compose.quick-tunnel.yml down
```

Để quay lại localhost, dừng backend Tunnel bằng Ctrl+C và chạy lại `-Mode Local`. Không chạy song song hai backend trên port 8000. Nếu Quick Tunnel khởi động lại và URL đổi, dừng backend, chạy lại `-Mode Tunnel -Origin '<URL mới>'` và đăng nhập lại. C3 (named tunnel, hostname cố định, Cloudflare Access và chính sách restart riêng) là phase sau, chưa triển khai.

## Khi dịch vụ dừng

- Laptop ngủ/tắt, mất Internet hoặc Docker Desktop dừng: truy cập từ xa ngừng. Docker Desktop dừng cũng làm container PostgreSQL sẵn có ngừng hoạt động cho đến khi được khởi động lại; dữ liệu không tự bị reset.
- Gateway dừng: trang có thể vẫn mở nhưng số live sẽ stale/UNKNOWN theo logic SCADA. Backend dừng: tunnel có thể còn kết nối Cloudflare, nhưng request đến app lỗi, thường là 502. PostgreSQL dừng: API cần database có thể trả 503.

## Xử lý sự cố

| Biểu hiện | Kiểm tra đầu tiên |
|---|---|
| `Invalid host header` / 400 | `BLISTER_WEB_ORIGIN` của backend có đúng hostname public hiện tại không? Backend cần restart sau khi URL đổi. Không dùng wildcard TrustedHost. |
| Trang GET được nhưng login/POST 403 | Kiểm tra URL browser và origin backend có khớp chính xác; giữ Origin/CSRF, không tắt bảo vệ. |
| Tunnel trả 502 | Backend còn chạy ở `127.0.0.1:8000` không; Docker container có gọi `host.docker.internal:8000` được không? |
| Docker không chạm được FastAPI | Kiểm tra Docker Desktop và `host.docker.internal:8000`; không tự đổi backend sang `0.0.0.0` hoặc mở firewall/LAN. |
| API trả 503 do database | Kiểm tra PostgreSQL/container `blister-postgres` riêng; tunnel không cung cấp database. |
| SCADA mở nhưng không có live data | Kiểm tra Gateway/FakePLC và nhãn STALE/UNKNOWN; không coi số lịch sử là live. |
| Login được rồi mất session | Kiểm tra hostname browser có đổi không, cookie `Secure`/`HttpOnly`/`SameSite`, origin và HTTPS proxy headers trong C2. |
| AI không stream | Hiện AI dùng HTTP JSON thường, không dùng SSE. Quick Tunnel không hỗ trợ SSE nếu kiến trúc AI sau này thay đổi. |
| URL Quick Tunnel đổi | Dừng backend và chạy lại launcher Tunnel với URL mới; đăng nhập lại. |

Việc Compose C1 không forward 5432 không chứng minh cổng PostgreSQL trên host không truy cập được từ mạng khác. Docker Desktop hiện có binding 5432 trên host từ cấu hình container sẵn có; C1 không thay cấu hình đó hoặc kiểm tra firewall/LAN. Việc giới hạn cổng host là review mạng riêng trước sử dụng từ xa thật.

## Trạng thái kiểm chứng

- Docker → Windows FastAPI: **PASS**, chỉ nội bộ, `GET /` 307; Host sai 400; forwarded HTTPS redirect nội bộ PASS.
- Compose parse/config: **PASS**. PowerShell parser và origin validation: **PASS** (xem `PROJECT_CONTEXT.md` và `FIX_PROGRESS.md` cho số case cuối cùng).
- MAIN `blister_ai`: C1 probe không ghi database. Trong C2 không migration/reset/manual SQL test data; Gateway SIMULATION cùng auth/audit/report tạo các ghi runtime dự kiến. Các process C2 đã dừng sạch.
- PUBLIC QUICK TUNNEL: **PASS — C2**.
- REMOTE HTTPS LOGIN: **PASS — Observer và Manager**.
- REMOTE DIFFERENT-NETWORK 4G/5G: **PASS**.
- HTTPS COOKIE / TRUSTED HOST / ORIGIN-CSRF: **PASS** theo actual session và server configuration evidence.
- SCADA seven-page public session: **PASS**.
- AI transport: **PASS**, quality limitation giữ riêng.
- Excel transport: **PASS**; exact in-app downloaded artifact không có filesystem path để re-open bằng openpyxl.

C2 đã hoàn tất và được commit tại `8007f9b`. C3 Named Tunnel/fixed hostname/Cloudflare Access hiện **DEFERRED / OPTIONAL** theo commit `da3d127`; remote access development/demo tiếp tục dùng Quick Tunnel khi cần.
