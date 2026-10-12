# SW-MC-01 — Standalone Mitsubishi UDP MC read-only probe

Mốc SW-MC-01: 2026-10-10 (Asia/Saigon), OFFLINE COMPLETE.

## Cập nhật SW-MC-02 — 2026-10-12

- Người dùng bàn giao live read D100 uint16=833, end code 0000, frame hợp lệ, GX=833 tại Q04UDEHCPU `192.168.0.10:5040` UDP/Binary/3E. Không lặp lại live test; đây là nguồn user report, không phải PLC readback mới của phase này.
- Framing/parser/config/UDP đã chuyển sang `gateway/plc/mc_udp.py`; CLI giữ JSON schema, offline default, `--config`/`--live`, live evidence gate và exit codes. `ProbeConfig`/`ProbeError` là alias tương thích; `read_once()` gọi `MitsubishiMCUDPReader`. Kết quả có thêm transport/request/sender và error kind.
- Giải thích hàm/số dòng, public API, mapping 32-bit đang điều tra và ranh giới Gateway: [MC_UDP_ADAPTER.md](MC_UDP_ADAPTER.md). MC tests 32/32, full Python 212/212, AST 83 files PASS; không hardware access trong SW-MC-02.
- Chưa có normalized MitsubishiPLC/Device Map hoặc Gateway REAL. Không dùng approval một lần trước để tự gửi request mới.

**Phần còn lại dưới đây lưu hồ sơ SW-MC-01 tại thời điểm đó. Các nhãn NONE/UNKNOWN, chưa có response/live approval là trạng thái lịch sử; cập nhật hiện tại ở trên và trong PLC_DEVICE_MAP.md. Layout, schema và live gate vẫn áp dụng.**

## Baseline và phạm vi

- HEAD đầu lượt: `2c8144ad2527719cffe52c849b9e6a6db864c368`; working tree CLEAN.
- Đã đọc AGENTS/context/device map, PLCInterface, factory, Gateway, settings, FakePLC và dependency manifest. Code mặc định SIMULATION; REAL fail-fast trước persistence. WebSocket đã commit tại HEAD, ghi chú “chưa commit” trước đây đã lỗi thời.
- Trước: chưa có probe UDP độc lập. Sau: `scripts/mc_udp_probe.py` dùng Python standard library, không thêm dependency; chỉ dựng/gửi batch word read. Không dùng pymcprotocol TCP.
- Không sửa Gateway/PLCInterface/factory/settings, frontend/WebSocket, database, GX Works2 hoặc `.env`; không tích hợp MitsubishiPLC, không Product Sensor, không lệnh máy. Không chạy service/generator/migration.

## Cấu hình được người dùng bàn giao

| Mục | Giá trị | Mức xác minh |
| --- | --- | --- |
| CPU / motion | Q04UDEHCPU / QD75MH4 | Theo yêu cầu và checkpoint |
| IP / port | `192.168.0.10:5040` (DEC; port `13B0H`) | Người dùng xác nhận trên ảnh GX Works2; chưa kiểm tra PLC đang áp dụng |
| Connection No. 2 | UDP / MC Protocol / Binary | Như trên; chưa có MC response thật |
| Start XY | QY42P=`0000H`, QX42=`0040H`, QD75MH4=`0080H` | I/O Assignment trên ảnh theo bàn giao; không phải semantic device map |
| Thiết bị đọc được duyệt | **NONE** | D100 chỉ là ứng viên, không được dùng làm mặc định |
| Datatype / số word / signedness / scaling / GX value | **UNKNOWN** | Thiếu Ladder/HMI mapping và GX Device Monitor evidence |

Repo không có project/export GX Works2/HMI hay mapping D100 đủ để xác nhận. Đã tìm trong tracked files và tài liệu/source liên quan; không dùng backup/chat cũ làm bằng chứng máy hiện tại. Không tạo thanh ghi mới.

## Bằng chứng giao thức chính thức

1. [Mitsubishi QnUCPU Built-in Ethernet, SH-080811ENG-Y](https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080811eng/sh080811engy.pdf): model Q04UDEHCPU ở bìa; §5.1.1 trang in 53–54: Binary, UDP và MC Open Setting; §5.1.2 trang 55/57: `0401/0000` đọc word, `0401/0001` đọc bit; D=`A8H`, địa chỉ decimal. §5.1.3 trang 60: 3E áp dụng, CPU bỏ qua monitoring timer; request UDP tiếp theo khi request trước chưa trả lời có thể bị bỏ. Trạng thái setting đang active trên máy vẫn cần bằng chứng riêng.
2. [Mitsubishi MC Protocol Reference, SH-080008-AB](https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080008/sh080008ab.pdf): §5.2–5.3 trang 41–44 và Appendix 7 trang 485 xác nhận cấu trúc 3E binary, byte thấp trước, request/response subheader `50 00`/`D0 00`; connected-CPU route `00 FF FF 03 00`; length tính từ timer (request) hoặc end code (response), little-endian. End code `0000` là thành công; error information chứa route và command/subcommand. Trang PDF tương ứng = trang in + 1 (chỉ số trang bắt đầu từ 0).

Layout triển khai, không phải gói đã gửi máy:

```text
Request (21 bytes):
50 00 | 00 FF FF 03 00 | 0C 00 | 10 00 | 01 04 | 00 00 | aa aa aa | A8 | nn 00
subhdr| connected CPU | length| timer | 0401  | 0000  | D index  | D  | 1 or 2 words

Success response:
D0 00 | 00 FF FF 03 00 | LL LL | 00 00 | 2 or 4 payload bytes
Error response:
D0 00 | 00 FF FF 03 00 | 0B 00 | EE EE | 00 FF FF 03 00 | 01 04 00 00
```

`aa aa aa` là địa chỉ decimal encode 24-bit little-endian; `LL LL`=2+payload bytes. Timer `0010` chỉ là field giao thức; timeout có hiệu lực nằm ở Python. Chỉ connected CPU được hỗ trợ; frame lỗi khác route hoặc thiếu error information bị báo malformed và giữ raw/end code, không giải mã thành dữ liệu.

## Hành vi probe

- Mặc định `OFFLINE_PREVIEW`, không tạo socket; bắt buộc cấu hình IP literal, UDP port hợp lệ, D address, datatype. Không load `.env` hay module nghiệp vụ.
- `uint16/int16` = 1 word; `uint32/int32` = 2 word liên tiếp, low word trước. Không hỗ trợ float/bit/random read; nếu bằng chứng máy yêu cầu loại khác, dừng và review mở rộng riêng. Giới hạn 24-bit chỉ kiểm tra format, **không xác nhận range được cấp trong CPU**.
- Một lần gọi live chỉ gửi **1 request**, nhận tối đa **1 datagram**, không retry/poll. Socket mới đóng sau lần thử; timeout mặc định 3 giây mỗi thao tác, cho phép 0.1–10 giây. Không coi socket creation/send thành communication success.
- Chỉ có `0401/0000`, device code D cố định; không generic send/command API, không write/remote operation/monitor registration/password unlock. `build_read_request` chỉ tạo bytes offline.
- Kiểm tra chính xác sender IP+port, header, connected-CPU route, chiều dài toàn datagram, end code và payload. Buffer nhận 65535 tránh cắt âm thầm UDP payload IPv4. Sai sender/frame/end code dừng ngay; timeout/socket failure không sinh giá trị 0 giả.
- Kết quả giữ raw hex, words unsigned, decoded integer có signedness, engineering=`raw * scale + offset` chỉ khi đủ metadata. Error giữ raw/end code nếu đã nhận/đọc được. So sánh expected raw báo mismatch riêng.
- `VALID_READ_RESPONSE` chỉ xác nhận frame; ngay cả match expected cũng giữ `REQUIRES_GX_WORKS2_CROSS_CHECK`. 3E không có transaction ID/echo address; sender check không phải authentication. Không chạy probe đồng thời với MC client khác cùng port; không tự chạy lại sau timeout. Giá trị vị trí thay đổi theo thời gian cần đối chiếu thời điểm phù hợp, không điều khiển máy để tạo test value.

## Hồ sơ còn thiếu trước live

1. Project/revision và rung/cross-reference chứng minh thanh ghi hiện hữu là readback, không command/safety/Product Sensor; HMI object đang hiển thị từ địa chỉ nào, word range được CPU cấp.
2. Datatype, signedness, số word, thứ tự word, scale, offset, đơn vị từ Ladder/HMI. Không suy luận 16/32-bit hoặc mm từ con số hiển thị.
3. GX Device Monitor online cùng device/format: raw words/decoded value, timestamp, CPU/project và giá trị dự kiến để cross-check.
4. Bằng chứng online rằng `192.168.0.10`, UDP port 5040, Binary MC Connection 2 đang active; PC NIC/IP/subnet và đường tới đúng PLC. Không yêu cầu/khởi tạo reset, download hay đổi parameter trong phase này.
5. Trình bày cấu hình cuối cùng, request preview, datatype/size/GX value/active setting cho người dùng; **chờ chấp thuận rõ trước request vật lý đầu tiên** (theo mục 7 của yêu cầu SW-MC-01). Hiện chưa xin chấp thuận live vì chưa có thiết bị đọc được xác minh.

Mẫu JSON dưới đây cố ý chưa chạy được: không có địa chỉ hay giá trị giả. Chỉ điền evidence và `user_approval` sau khi thực sự nhận được. Các trường evidence là hồ sơ do người vận hành cung cấp, không phải cơ chế tự xác minh hoặc quyền truy cập bảo mật.

```json
{
  "ip": "192.168.0.10",
  "port": 5040,
  "device": null,
  "datatype": null,
  "timeout_seconds": 3.0,
  "scale": null,
  "offset": null,
  "unit": null,
  "expected_raw": null,
  "readback_evidence": "",
  "gx_monitor_evidence": "",
  "active_open_setting_evidence": "",
  "user_approval": ""
}
```

Sau khi có cấu hình đã review, lưu local vào `.runtime/mc_read_approved.json` (ignored). PowerShell, thư mục `D:\Blister_AI_System`:

```powershell
.\venv\Scripts\python.exe -B -m scripts.mc_udp_probe --config .runtime/mc_read_approved.json
```

Kết quả mong đợi: `OFFLINE_PREVIEW`, cấu hình/word count/request hex, không traffic. Chỉ sau chấp thuận live riêng mới thêm `--live` vào đúng lệnh trên. CLI exit 0=preview hoặc frame hợp lệ khớp expected đã ghi; 1=transport/protocol error; 2=config/evidence thiếu/sai; 3=frame hợp lệ nhưng GX expected mismatch. Exit 0 không phải commissioning PASS.

## Kiểm chứng phase này

PowerShell tại `D:\Blister_AI_System`:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p test_mc_udp_probe.py -v
.\venv\Scripts\python.exe -B -m unittest discover -s tests -v
git diff --check
```

- Focused MC **21/21 PASS**; full Python **201/201 PASS** (180 baseline + 21 mới). Socket mocks/fixtures, không phần cứng; tests nghiệp vụ dùng DB/network doubles. D123 và IP TEST-NET trong test chỉ là fixture, không approval máy.
- AST **81 Python files PASS**, đọc source qua `ast.parse`, không import/execute script; `--help` PASS. JavaScript không required vì frontend unchanged.
- Lần đầu 4 test CLI lỗi quyền Temp Windows; đã bỏ tạo file tạm, mock nội dung JSON, chạy lại cả focused/full PASS. Không nới quyền sandbox.
- Final verify: source/tests không đổi; tái sử dụng kết quả kiểm thử trên theo yêu cầu người dùng. `git diff --check` PASS; chốt đúng 6 tệp với message `feat: add read-only udp mc protocol probe`, hash tra Git log. Không tag/push; thống kê staged và commit xem báo cáo bàn giao.
- Live PLC access **NO**; PLC writes **NO**; PLC response end code thật **N/A**. `0000`/`C051` chỉ thuộc fixtures. Gateway modified **NO**; database changed **NO**.
- Chưa kiểm chứng Windows UDP thật, packet capture, active Open Setting, device mapping, GX cross-check hoặc commissioning. Bước tiếp theo: review code/diff và cung cấp evidence ở trên.

**SW-MC-01 OFFLINE PROBE: COMPLETE. Bước tiếp theo: xác minh GX Works2 read device, rồi xin approval riêng cho lần live read đầu tiên.**
