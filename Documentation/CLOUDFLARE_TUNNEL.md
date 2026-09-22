# Phase C1 — Chuẩn bị Cloudflare Tunnel cho Web SCADA

Cập nhật: 2026-09-22 (Asia/Saigon). Trạng thái: **chỉ chuẩn bị, chưa mở public Quick Tunnel**. Baseline tham chiếu `08f938223710f19123248ee92b5a33855412b2bc` / tag `simulation-baseline-v1` vẫn là mốc simulation đã đóng băng; các file C1 đang chờ review, chưa commit. MAIN vẫn là `blister_ai`; không migration hay ghi database trong C1. Mitsubishi PLC và VisionPro/camera thật **NOT INTEGRATED**.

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

## C2 sau này: Quick Tunnel thử nghiệm

**Các lệnh trong mục này chưa chạy ở C1.** Quick Tunnel là công cụ development/testing, tạo hostname ngẫu nhiên `*.trycloudflare.com`, không có SLA. Giới hạn hiện được Cloudflare công bố là 200 request đang xử lý đồng thời (vượt mức trả 429) và không hỗ trợ Server-Sent Events. Vì URL thay đổi sau mỗi lần tạo, Compose đặt `restart: "no"`; không lưu URL ngẫu nhiên vào `.env`. Không mount cấu hình named tunnel trong Quick Tunnel. [Cloudflare Quick Tunnels](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/).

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

## Trạng thái kiểm chứng và bước tiếp theo

- Docker → Windows FastAPI: **PASS**, chỉ nội bộ, `GET /` 307; Host sai 400; forwarded HTTPS redirect nội bộ PASS.
- Compose parse/config: **PASS**. PowerShell parser và origin validation: **PASS** (xem `PROJECT_CONTEXT.md` và `FIX_PROGRESS.md` cho số case cuối cùng).
- MAIN `blister_ai`: **không migration, không test data, không ghi database**. Probe dùng `/`, không dùng `/health` vì endpoint đó truy vấn DB. FastAPI tạm của probe đã dừng sạch.
- PUBLIC QUICK TUNNEL: **NOT TESTED — C2**.
- REMOTE HTTPS LOGIN: **NOT TESTED — C2**.
- REMOTE NETWORK ACCESS: **NOT TESTED — C2**.
- REAL CLOUDFLARE COOKIE BEHAVIOR: **NOT TESTED — C2**.

C2 cần kiểm tra trên HTTPS thật: GET `/dashboard/`, POST `/auth/login`, Set-Cookie (`Secure`, `HttpOnly`, `SameSite=Strict`, host/path), GET `/auth/me`, protected POST hợp lệ và logout. Không sử dụng localhost smoke cũ làm bằng chứng Cloudflare. Sau đó mới xem xét C3; không bắt đầu phần cứng từ tài liệu này.
