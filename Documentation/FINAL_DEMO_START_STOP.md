# FINAL DEMO — ONE-CLICK START / STOP

## Official entrypoint

Mở VS Code tại `D:\Blister_AI_System`, mở `RUN_BLISTER_SYSTEM.py` rồi bấm **Run Python File**. Hoặc dùng PowerShell:

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -B .\RUN_BLISTER_SYSTEM.py
```

Chọn `LOCAL_REAL_READ_ONLY`, đánh dấu xác nhận camera đã được giải phóng, rồi bấm **START SYSTEM**. Đây là một thao tác Start duy nhất: GUI giao lifecycle cho `START_BLISTER_SYSTEM.ps1`; PowerShell là owner duy nhất của PostgreSQL/backend/Vision/tunnel và không chạy `gateway.main`.

Để tạo shortcut Windows, đặt **Target**:

```text
"D:\Blister_AI_System\venv\Scripts\pythonw.exe" "D:\Blister_AI_System\RUN_BLISTER_SYSTEM.py"
```

và **Start in** là `D:\Blister_AI_System`.

## Modes

| Thành phần | LOCAL_REAL_READ_ONLY | REMOTE_REAL_READ_ONLY |
|---|---|---|
| Existing PostgreSQL `blister-postgres` | Reuse hoặc start nếu container đã tồn tại | Như LOCAL |
| FastAPI | Local origin `127.0.0.1:8000` | Start sau khi lấy URL tunnel mới |
| Basler/YOLO/canonical/PLC READ | Auto-start GUI Vision Standalone bằng chính existing VisionSession; không cần bấm Start lần hai | Auto-start cùng VisionSession ở headless, không phụ thuộc desktop |
| Web SCADA | Local URL | Current `trycloudflare.com` URL |
| Cloudflare | OPTIONAL_OFF | Explicit opt-in; security failure => DEGRADED |
| Ollama | Optional, không phải machine dependency | Optional |
| PLC WRITE/AUTO | Disabled | Disabled |

REMOTE không dùng URL cũ. Launcher đọc URL được cấp trong log `blister-cloudflared`, kiểm tra backend Tunnel origin trước startup, giữ TrustedHost/CSRF/auth và không mở rộng trusted proxy.

## STOP

Bấm **STOP SYSTEM** trong GUI. GUI gửi request có đúng `session_id`; coordinator đang giữ lifecycle lock là writer duy nhất của `active.json`. Coordinator tạo stop-file cho VisionSession, chờ camera/runtime đóng tối đa 20 giây, rồi mới escalation đối với actual interpreter/descendants đã khớp launcher token, session, executable, PID/start-time và wrapper ancestry. Process/container được operator chạy trước đó được reuse và không bị dừng. Ledger, runtime history, database và Vision sessions không bị xóa.

Mỗi session có `vision.process.json` do chính Python interpreter ghi atomic. Identity v2 tách executable khởi chạy trong venv, base executable của Windows redirector, `sys.prefix` và `sys.base_prefix`; coordinator chỉ chấp nhận mapping đúng `pyvenv.cfg`, token/session, PID/creation time và ancestry. `vision_wrapper` và `vision` là hai identity riêng; coordinator theo dõi actual interpreter. Nếu Vision thoát sớm, state/exit code/error trong file này được đưa vào launcher error thay vì che bằng Canonical error trống.

Nếu coordinator đã chết, STOP chỉ recovery sau khi xác minh PID/start-time đã hết, chiếm được launcher lock và xác nhận session chưa bị thay thế. STOP của session cũ không thể tác động session mới. Trạng thái cuối phải có `status=STOPPED`, `reason`, `active_owned_pids=[]`.

**STOP SYSTEM không phải Emergency Stop và không xác nhận thiết bị vật lý đã an toàn.**

## Offline validation

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -B .\RUN_BLISTER_SYSTEM.py --validate-only --mode LOCAL_REAL_READ_ONLY
.\venv\Scripts\python.exe -B .\RUN_BLISTER_SYSTEM.py --validate-only --mode REMOTE_REAL_READ_ONLY
```

ValidateOnly kiểm tra environment, PowerShell/backend contract và hai URL tunnel thay đổi; không start DB/network/camera/PLC/backend/browser/Vision.

## Trạng thái cần hiểu đúng

- `PLC CONNECTED` không phải `PLC AUTO READY`.
- Camera `STREAMING` không phê duyệt Product Recipe.
- Mailbox ACK không phải Job DONE.
- Recipe PROPOSED giữ Quality/Motion blocked.
- PLC route mất vẫn cho Web/Camera chạy ở `DEGRADED`; không giữ READY giả.
- Hardware one-click hiện là `OPERATOR_ONE_CLICK_ACCEPTANCE_PENDING`.
- `COORDINATOR_EXITED` nghĩa là state đã quá hạn và PID coordinator không còn sống. `COORDINATOR_STALE` nghĩa là heartbeat quá hạn nhưng PID vẫn tồn tại; cả hai đều xóa UID/camera/PLC hiện tại khỏi GUI.
- `RUNNING` chỉ xuất hiện khi backend healthy, canonical state đúng `RUNNING`, frame/inference đang tăng, PLC response count đang tăng gần đây và Gateway canonical giữ fail-closed contract.

## Incident 0bee6560 recovery

Session `0bee6560-de04-4841-8daf-f75788afd8a1` không phải model crash. Backend đã healthy; Vision chỉ chạy khoảng một giây và mới ở bước model setup thì coordinator gặp lỗi tại publisher, sau đó outer cleanup dừng Vision/backend. Trên Windows PowerShell 5.1, `File.Replace(temp,destination,$null)` đã được tái hiện độc lập với hai path absolute và trả lỗi backup path empty/illegal.

Publisher hiện dùng full path, temp riêng cùng thư mục, flush/close trước publish và Win32 `MoveFileEx(REPLACE_EXISTING|WRITE_THROUGH)`. Retry hữu hạn áp dụng cho lỗi sharing/delete-share 5/32/33; lỗi cuối ghi `publisher-errors.log` gồm source, destination, rooted flags, runtime directory, exception type, HResult và native error. Không ghi secret.

Session lỗi cũ đã được recovery thành `STOPPED / RECOVERED_AFTER_COORDINATOR_EXIT`; bốn PID 21544/20736/11652/21996 đều được kiểm tra là đã chết trước recovery. Không có PLC WRITE hoặc camera command trong recovery.

## Hardware acceptance 60 giây

1. Đóng Pylon Viewer và mọi camera reader khác; bảo đảm PostgreSQL/Docker precondition sẵn sàng.
2. Chạy đúng lệnh ở đầu tài liệu, chọn `LOCAL_REAL_READ_ONLY`, xác nhận camera được giải phóng và bấm **START SYSTEM** một lần.
3. Trong ít nhất 60 giây kiểm tra Database/Backend UP; Camera STREAMING; YOLO và frame tăng; Canonical RUNNING; PLC MC READ CONNECTED và response count tăng; Web có cùng UID/ảnh; Gateway `HOLDING_INVALID_CANDIDATES`; PLC Write/Motion đều False.
4. Bấm **STOP SYSTEM**. Xác nhận Vision log có `VISION STOP REQUESTED`, Basler được release, owned backend dừng, `active.json` STOPPED và `active_owned_pids=[]`.
5. Bấm START lại một lần và kiểm tra không có owner trùng. Chỉ sau bằng chứng này mới đổi `OPERATOR_ONE_CLICK_ACCEPTANCE_PENDING`.

Log chính: `.runtime/system_gui/run-*/coordinator.log`, `.runtime/system_launcher/run-*/vision.stdout.log`, `vision.stderr.log`, backend logs, `active.json` và `publisher-errors.log`.

## Startup matrix

| Thành phần | Kết quả launcher |
|---|---|
| PostgreSQL configured DB | Reuse nếu read-only probe PASS; nếu cần thì tự start container có sẵn `blister-postgres`; BLOCKED nếu Docker/container thiếu |
| FastAPI backend | Reuse đúng service/origin đang healthy hoặc tự start một process group; owner khác/sai Origin trên port8000 => BLOCKED |
| Basler + YOLO + canonical Gateway + PLC READ | LOCAL mở Vision Standalone bằng `pythonw.exe`, tự start BASLER LIVE trên đúng một existing `VisionSession`; REMOTE giữ headless. Lock đang có + canonical fresh => REUSED; lock mơ hồ => BLOCKED |
| Local Web SCADA | Tự phục vụ và mở từ GUI |
| Cloudflare | OPTIONAL trong LOCAL; tự start/discover URL ở REMOTE; tunnel/security health lỗi => DEGRADED |
| Ollama | OPTIONAL, không start tự động và không chặn monitoring |
| PLC readiness / Recipe approval | Chỉ hiển thị evidence; không tự sửa/approve |
| PLC WRITE / AUTO motion | DISABLED trong cả hai mode |

Manual operator action còn lại trước START là một xác nhận có chủ đích rằng camera đã được giải phóng và setup không đổi. Sau khi xác nhận, không cần mở terminal hay bấm Start trong Vision UI.

## Vision GUI trong LOCAL mode — 2026-11-02

`START SYSTEM` ở `LOCAL_REAL_READ_ONLY` chạy đúng environment Vision đã duyệt nhưng dùng `pythonw.exe`, nên không tạo console đen. Stdout, stderr, traceback và exit code vẫn nằm trong `vision.stdout.log`, `vision.stderr.log` và launcher state của session. GUI hiện hữu tự chọn `BASLER LIVE`, đặt confirmation từ tham số launcher đã được operator xác nhận và gọi `start()` của chính `VisionApp`; nó không click UI và không tạo viewer/camera/inference thứ hai.

Đóng cửa sổ Vision sẽ yêu cầu cùng `VisionSession` dừng và process thoát; coordinator chuyển hệ thống sang lỗi và cleanup các process launcher-owned. `STOP SYSTEM` tạo stop-file theo đúng session, GUI nhận file, dừng worker, giải phóng camera rồi đóng. Lỗi callback GUI cũng ghi traceback vào stderr và đi qua cùng cleanup. Trạng thái `Vision Standalone GUI` hiển thị `OPEN`, `HEADLESS`, `EXTERNAL_OWNER`, `STALE` hoặc `STOPPED` riêng với Camera/Canonical Runtime.

Lệnh thủ công `python.exe ... run_vision.py` không có cờ vẫn giữ hành vi cũ: mở GUI ở trạng thái Idle và chờ operator chọn nguồn/Start. Bản tích hợp GUI mới đã qua test mock/offline; operator cần chạy lại LOCAL trên máy thật để xác nhận cửa sổ được hiển thị, hình/UID khớp Web, STOP giải phóng camera và START lại không trùng owner.

Web header `SIMULATION / ENDED` mô tả machine collection/run lịch sử. Vision `REAL LIVE` mô tả canonical camera stream hiện tại, `UNKNOWN / NO ACTIVE RUN` là không có machine run đang active, và `Latest Recorded Product` là record lịch sử. Các semantics này đã tách trong source; không đổi record SIMULATION cũ, không suy diễn Vision detection thành production OK hoặc recipe APPROVED.
