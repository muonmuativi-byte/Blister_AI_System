# Phase C3 — Named Tunnel + Fixed Hostname + Cloudflare Access

**Status:** DEFERRED / OPTIONAL

**Decision date:** 2026-09-23 (Asia/Saigon)

**Recorded in Git:** `da3d127` (`docs: defer cloudflare c3 deployment`)

C3 chưa triển khai vì người dùng chưa sở hữu domain và hiện chưa muốn mua domain. Đây không phải blocker: C2 đã kiểm chứng Cloudflare Quick Tunnel qua public HTTPS và mạng điện thoại 4G/5G, nên nhu cầu remote access cho development/demo hiện đã được đáp ứng.

Tài liệu này chỉ ghi quyết định và runbook tương lai. Không mua domain, không tạo Named Tunnel/token/credential, không đổi Compose và không khởi động dịch vụ trong phase tài liệu này.

## Kiến trúc remote access hiện tại

```text
Remote Browser
    ↓ HTTPS
Cloudflare Quick Tunnel
    ↓
cloudflared Docker
    ↓
http://host.docker.internal:8000
    ↓
FastAPI Windows (127.0.0.1:8000)
    ↓
Web SCADA
```

Quick Tunnel chỉ chuyển Web/FastAPI. Các dịch vụ nội bộ sau không được public qua tunnel:

- PostgreSQL
- Ollama
- Gateway
- PLC protocol/device network
- VisionPro/camera service

PostgreSQL host binding `0.0.0.0:5432` và `[::]:5432` là security follow-up riêng đã ghi ở C2; Quick Tunnel không forward 5432.

## Mục tiêu C3 trong tương lai

Khi người dùng có domain do mình kiểm soát, kiến trúc mục tiêu là:

```text
Internet
    ↓
https://scada.<user-domain>
    ↓
Cloudflare Access
    ↓
Cloudflare Named Tunnel
    ↓
cloudflared Docker
    ↓
FastAPI Windows
    ↓
SCADA Auth/RBAC
```

C3 dự kiến cung cấp:

- hostname cố định, ưu tiên `scada.<domain>`;
- Named Tunnel thay hostname ngẫu nhiên `trycloudflare.com`;
- Cloudflare Access ở lớp ngoài;
- FastAPI Auth/RBAC vẫn bắt buộc ở lớp ứng dụng;
- `TrustedHost`, exact Origin/CSRF và cookie `Secure`/`HttpOnly`/`SameSite=Strict` vẫn giữ nguyên;
- PostgreSQL, Ollama, Gateway, PLC và VisionPro không public;
- Cloudflare chỉ phục vụ supervisory Web SCADA, không tham gia realtime control, interlock hoặc safety.

## Điều kiện cần trước khi bắt đầu C3

- Người dùng sở hữu và kiểm soát một domain.
- Domain được cấu hình phù hợp với Cloudflare.
- Có Cloudflare account quản lý domain/tunnel/access policy.
- Chọn hostname cố định, ví dụ `scada.example.com`.
- Xác định Access policy và người dùng được phép truy cập trước khi mở production-like endpoint.

Không cần và không được tự thực hiện các bước này bây giờ. Không mua domain, không tạo tunnel token và không lưu credential vào Git/tài liệu.

## Mô hình Docker dự kiến cho C3

Compose Quick Tunnel hiện tại được giữ nguyên cho development/demo cho đến khi C3 thật sự được triển khai.

Trong C3 tương lai:

- `cloudflared` vẫn ưu tiên chạy bằng Docker;
- dùng Named Tunnel và hostname cố định;
- token/credential nằm ngoài Git, không ghi vào image hoặc tài liệu;
- trước runtime verification vẫn dùng chính sách restart thận trọng;
- chỉ sau khi fixed-hostname/Auth/Access/recovery verification PASS mới cân nhắc `restart: unless-stopped`.

Quick Tunnel hiện tại tiếp tục dùng `restart: "no"` vì recreate có thể tạo URL mới và backend phải được restart với origin mới.

## Acceptance tests bắt buộc khi C3 được triển khai

- Fixed-hostname HTTPS: PASS.
- Different-network 4G/5G: PASS.
- Observer login và `/auth/me=OBSERVER`: PASS.
- Manager login và `/auth/me=MANAGER`: PASS.
- Session qua navigation/refresh: PASS.
- Cookie `Secure`, `HttpOnly`, `SameSite=Strict`: PASS.
- TrustedHost với hostname cố định: PASS.
- Exact Origin/CSRF: PASS, không wildcard/bypass.
- HOME, OVERVIEW, PRODUCTION, VISION, EVENTS, ALARMS, HISTORY: PASS.
- AI transport: PASS hoặc NOT TESTED nếu Ollama chủ động tắt; không machine command.
- Authenticated Excel download: PASS.
- Cloudflare Access policy: PASS.
- Docker/cloudflared restart không đổi hostname.
- PostgreSQL/Ollama/Gateway/PLC/VisionPro không public.
- Cloudflare outage không được làm thay đổi quyền điều khiển realtime/interlock/safety của PLC.

# Current Daily Startup — Quick Tunnel

Các lệnh dưới đây khớp với `scripts/start_scada_backend.ps1` và `deploy/cloudflare/compose.quick-tunnel.yml` tại commit C2.1 `0f07195`. Chạy từ PowerShell ở `D:\Blister_AI_System`. PostgreSQL, Gateway và Ollama được vận hành ở terminal riêng khi chức năng tương ứng cần dùng; launcher backend không tự start chúng.

## A. Local SCADA startup

Terminal **Backend**:

```powershell
cd D:\Blister_AI_System
.\scripts\start_scada_backend.ps1 -Mode Local
```

Mở:

```text
http://127.0.0.1:8000/dashboard/
```

Backend chạy foreground, listen `127.0.0.1:8000` và dùng origin `http://127.0.0.1:8000`. Dùng `Ctrl+C` trong terminal Backend để dừng.

## B. Public Quick Tunnel startup

Giữ backend Local chạy trước để cloudflared có origin. Mở terminal **Tunnel** khác:

```powershell
cd D:\Blister_AI_System
docker compose -f deploy/cloudflare/compose.quick-tunnel.yml up
```

Compose chạy foreground, không publish port và chỉ chuyển tới `http://host.docker.internal:8000`.

## C. Lấy random URL hiện tại

Đọc log terminal Tunnel và sao chép nguyên URL dạng:

```text
https://<random>.trycloudflare.com
```

Không dùng URL ví dụ, không ghi URL ngẫu nhiên vào `.env` hoặc Git. Có thể xem lại log bằng terminal PowerShell khác:

```powershell
docker compose -f deploy/cloudflare/compose.quick-tunnel.yml logs cloudflared
```

## D. Restart backend ở Tunnel mode

Sau khi đã lấy URL:

1. Dùng `Ctrl+C` ở terminal Backend để dừng backend Local.
2. Trong terminal Backend chạy đúng URL vừa lấy, không thêm `/dashboard/` vào `-Origin`:

```powershell
.\scripts\start_scada_backend.ps1 -Mode Tunnel -Origin 'https://<random>.trycloudflare.com'
```

Launcher giữ backend listen `127.0.0.1:8000` và đặt `BLISTER_WEB_ORIGIN` chỉ trong process đó. Không đổi backend sang `0.0.0.0`.

## E. Mở Web SCADA public

```text
https://<random>.trycloudflare.com/dashboard/
```

Đăng nhập bằng account hiện có. Không chia sẻ password, cookie hoặc session token. Nhãn SIMULATION/UNKNOWN/STALE vẫn phải phản ánh đúng nguồn và chất lượng dữ liệu.

## F. Clean shutdown

1. Logout Web SCADA nếu đang có session.
2. Dùng `Ctrl+C` ở terminal Backend để dừng backend Tunnel mode.
3. Dùng `Ctrl+C` ở terminal Tunnel, rồi chạy trong PowerShell tại project root:

```powershell
docker compose -f deploy/cloudflare/compose.quick-tunnel.yml down
```

Lệnh này dừng/gỡ container và network của Quick Tunnel, không xóa PostgreSQL data.

## G. Quay lại Local mode

Terminal Backend:

```powershell
cd D:\Blister_AI_System
.\scripts\start_scada_backend.ps1 -Mode Local
```

Mở lại `http://127.0.0.1:8000/dashboard/`. Không chạy đồng thời hai backend trên port 8000.

## H. URL thay đổi sau lần start mới

Quick Tunnel hostname là ephemeral. Khi container/tunnel được tạo lại, URL có thể đổi. Mỗi lần URL đổi phải:

1. lấy URL mới từ cloudflared log;
2. dừng backend đang dùng origin cũ;
3. chạy lại `-Mode Tunnel -Origin '<URL HTTPS mới>'`;
4. mở `/dashboard/` trên hostname mới và đăng nhập lại.

Không bật auto-restart cho Quick Tunnel chỉ để giữ URL; `restart: "no"` là chủ ý hiện tại. Named Tunnel/fixed hostname chỉ được làm trong C3 sau khi có domain và review riêng.

## Trạng thái quyết định

- C3: **DEFERRED / OPTIONAL**.
- Lý do: chưa có custom domain và hiện chưa muốn mua domain.
- Remote access hiện tại: **Cloudflare Quick Tunnel verified PASS** cho development/demo.
- Next primary phase: **PostgreSQL network hardening**; C3 không chặn phase này.
