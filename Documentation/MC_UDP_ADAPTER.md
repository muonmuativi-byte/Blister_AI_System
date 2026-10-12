# SW-MC-02 — Thành phần đọc Mitsubishi MC UDP dùng lại

Ngày 2026-10-12 (Asia/Saigon). Baseline `44f9e9dd6f6ee9c7f264a3bbd2ed44151fe4db8e`.
**FINAL REVIEW PASS — chỉ kiểm thử offline, chưa nối Gateway REAL.**
Commit chốt SW-MC-02 dùng message `feat: add reusable read-only mitsubishi mc udp reader`;
hash/trạng thái commit xem Git log và báo cáo bàn giao.

## Thay đổi và bằng chứng thực tế

Trước đây CLI `scripts/mc_udp_probe.py` chứa cả cấu hình, giao thức và socket.
Nay phần đó nằm tại `gateway/plc/mc_udp.py`; CLI gọi lại cùng implementation.
Không tạo bản sao thứ hai của frame builder/parser. JSON, hai tham số `--config`/`--live`,
offline mặc định, evidence gate và exit codes được giữ nguyên. Kết quả live bổ sung
request hex, sender, thông tin transport; lỗi bổ sung `error_kind` và dữ liệu chẩn đoán.

Người dùng bàn giao kết quả thật: Q04UDEHCPU `192.168.0.10:5040` DEC,
UDP/Binary/QnA-compatible 3E, `0401/0000`, D100 `uint16` = **833**, frame hợp lệ,
end code `0x0000`, GX Device Monitor = **833**. Đây là **kết quả do người dùng cung cấp**;
phase này không gửi packet, không quan sát lại PLC và không có raw capture của lần thành công đó.
Log lỗi WinError 10054 của lần thử trước vẫn là một sự kiện lịch sử riêng, không bị sửa thành PASS.
Kết quả 833 xác nhận thử đọc một raw word theo bàn giao, chưa xác nhận semantic/scaling hay commissioning.

## Giải thích Python cho người mới

Các số dòng dưới đây trỏ source sau SW-MC-02. Tên `ProbeConfig`/`ProbeError` tại CLI
là alias của `MCReadConfig`/`MCReadError`, nên code gọi probe trước đây vẫn dùng được.

1. **Đọc cấu hình:** `scripts/mc_udp_probe.py:25`, `main()`, đọc JSON rồi tạo dataclass.
   `gateway/plc/mc_udp.py:47`, `MCReadConfig.__post_init__()`, kiểm tra IPv4 dạng số,
   port, địa chỉ D dạng thập phân, loại số nguyên và timeout 0.1–10 giây.
   `uint16/int16` cần một word (2 byte); `uint32/int32` cần hai word liên tiếp (4 byte).
   Không có địa chỉ D mặc định, không tự lấy `.env`.
2. **Lập “phong bì” yêu cầu:** `gateway/plc/mc_udp.py:113`, `build_read_request()`.
   Ghép header `50 00`, route connected CPU `00 FF FF 03 00`, length `0C 00`,
   timer `10 00`, command/subcommand cố định `01 04 00 00`, địa chỉ D dùng 3 byte,
   device code `A8`, số word dùng 2 byte. Tổng 21 byte. Byte thấp đứng trước
   (little-endian); ví dụ D100 có phần địa chỉ `64 00 00`. Không có dữ liệu ghi.
   Timer trong frame không thay cho socket timeout của PC; giữ thiết kế probe đã kiểm thử.
3. **Mặc định chỉ xem gói:** CLI `main()` in `OFFLINE_PREVIEW` rồi kết thúc trước socket.
   `MitsubishiMCUDPReader.preview()` tại dòng 169 chỉ trả bytes.
   Chỉ lời gọi tường minh `read_once()` mới có thể gửi mạng.
4. **Gửi/nhận UDP:** `gateway/plc/mc_udp.py:173`, `MitsubishiMCUDPReader.read_once()`.
   Trước khi tạo socket, `require_live_evidence()` (dòng 92) kiểm tra hồ sơ bắt buộc.
   Dòng 180 tạo IPv4 UDP socket, đặt timeout; dòng 183 `sendto()` gửi một datagram;
   dòng 186 `recvfrom(65535)` nhận tối đa một datagram và địa chỉ người gửi.
   `with` đóng socket kể cả khi lỗi. Không vòng lặp, retry, reconnect hoặc polling.
5. **Kiểm tra phản hồi:** `parse_read_response()` tại dòng 121 kiểm tra tối thiểu 11 byte,
   header `D0 00`, đúng route, length khớp toàn bộ datagram, end code và payload
   đúng 2/4 byte. Reader kiểm tra sender IP **và** port trước khi gọi parser.
   End code khác 0 báo lỗi; error information sai cũng bị từ chối, không decode ra số giả.
6. **Giải mã số:** dòng 140 gọi `int.from_bytes(payload, 'little', signed=config.signed)`.
   Một word không dấu có khoảng 0–65535; số có dấu dùng bù hai. Với hai word,
   word địa chỉ thấp là phần thấp: `high * 65536 + low`; int32 xét dấu trên toàn 32 bit.
   `words` vẫn giữ từng word không dấu để đối chiếu. Dòng 143 chỉ tính
   `raw * scale + offset` khi đủ metadata; `1/0/raw_word` chỉ là giải mã đồng nhất,
   không chứng minh đơn vị vật lý. `matches_recorded_gx_value` chỉ so với số đã ghi,
   không chứng minh hai mẫu được lấy cùng thời điểm.
7. **Xử lý lỗi:** `MCReadError` (dòng 100) giữ `kind`, raw bytes, end code, request,
   sender khi có. Reader phân biệt `TIMEOUT`, `SOCKET_ERROR`, `SENDER_MISMATCH`,
   `INCOMPLETE_SEND`, `PROTOCOL_ERROR`; không thay dữ liệu thiếu bằng 0.
   Config/evidence sai dùng `ValueError` trước I/O. CLI bắt các lỗi và in JSON:
   exit 0 = preview hoặc khớp expected, 1 = lỗi đọc, 2 = lỗi cấu hình,
   3 = frame hợp lệ nhưng khác expected. Khác một giá trị GX lịch sử không tự làm transport thất bại.

Tại baseline `44f9e9d`, cùng luồng này nằm trong `ProbeConfig`, `build_read_request`,
`parse_read_response`, `read_once`, `main` của probe. Thuật toán frame/parse/decode
được chuyển nguyên sang module dùng chung, không đổi sang thư viện hoặc giao thức khác.

## Public API và phạm vi approval

| API | Công dụng / I/O |
| --- | --- |
| `MCReadConfig(...)` | Frozen config cho một IP/port/device/datatype chính xác; kiểm tra offline |
| `build_read_request(config) -> bytes` | Dựng duy nhất frame đọc D `0401/0000`; offline |
| `parse_read_response(raw, config) -> dict` | Kiểm tra frame và decode; offline, không chứng minh sender |
| `MitsubishiMCUDPReader(config)` | Giữ cấu hình cố định; constructor không tạo socket |
| `reader.preview() -> bytes` | Xem request offline |
| `reader.read_once() -> dict` | Tối đa một send + một receive trong một lời gọi, có evidence gate |
| `MCReadError` | Phản hồi lỗi có thông tin transport/protocol; không có giá trị thay thế |

Bốn trường bắt buộc khi tạo config: `ip`, `port`, `device`, `datatype`.
`timeout_seconds` mặc định 3.0. Live gate còn yêu cầu `scale`, `offset`, `unit`,
`expected_raw`, `readback_evidence`, `gx_monitor_evidence`, `active_open_setting_evidence`,
`user_approval`; không nới validator khi chuyển thành component.
Giới hạn địa chỉ 24 bit chỉ xác nhận format, chưa xác nhận vùng D được cấp trong CPU.

Mỗi reader giữ đúng một phạm vi cấu hình; không nhận địa chỉ/command mới qua `read_once`.
Muốn cấu hình địa chỉ khác phải tạo config khác từ hồ sơ đã được duyệt.
Đọc 32-bit tại Dn bao gồm **Dn và D(n+1)**: approval một word không mở rộng thành hai word.
Không có allowlist máy mặc định, API ghi, generic command, RUN/STOP/RESET hoặc servo/motion.

Evidence là lời xác nhận của người vận hành, không phải chứng thư bảo mật, không được kiểm chứng
tự động và không tự hết hạn. Reader không có bộ đếm tiêu thụ approval liên tiến trình:
caller phải bảo đảm mỗi lần gọi đều được phép, không lặp lại approval một lần đã dùng.
Không chạy đồng thời nhiều MC reads: 3E không có transaction ID/echo địa chỉ để ghép mẫu;
sender/route check không xác thực danh tính thiết bị hoặc bảo đảm một snapshot nhiều word là nhất quán theo chu kỳ Ladder.
Timeout áp dụng mỗi socket operation, không phải deadline chung cho mọi công việc của caller.

### Đánh giá authorization và hướng monitoring tương lai

Final review xác nhận cả CLI và Reader đều gọi cùng live evidence gate **trước socket**.
Reader không đọc `.runtime/mc_read_approved.json`, không giữ ID/path của approval cũ,
không tự tạo evidence và không mặc định dùng lại hồ sơ one-shot đã tiêu thụ.
Caller truyền `MCReadConfig` cụ thể vào constructor; phải cung cấp hồ sơ mới, đúng phạm vi được operator duyệt.
Kiểm tra chuỗi khác rỗng chỉ bảo đảm có hồ sơ khai báo: code chưa xác minh người duyệt,
thời hạn, thu hồi hay số lần được phép. Đây là giới hạn hiện hữu, không phải hệ thống phân quyền hoàn chỉnh.

Continuous READ-ONLY monitoring cần **authorization mới theo phiên/chính sách vận hành**,
không chuyển approval một request thành quyền polling. Thiết kế đề xuất cho phase sau:

- Operator duyệt endpoint, các device/word range/datatype cụ thể, chỉ command 0401/0000,
  chu kỳ/tần suất tối đa, thời hạn phiên, điều kiện dừng và chính sách lỗi; ghi người duyệt/thời điểm.
- Tầng sở hữu phiên kiểm tra scope, hiệu lực và trạng thái thu hồi **trước mỗi lần đọc**;
  thiếu/hết hạn/thu hồi thì không gọi socket. Start/stop và nhật ký thuộc tầng này.
  Reader vẫn chỉ thực hiện một request mỗi explicit call, không tự sinh thread hoặc retry.
- Tách read specification/transport khỏi hồ sơ diagnostic/GX comparison và lifecycle authorization
  khi xây integration phase đó. Giữ gate riêng của CLI diagnostic, thêm kiểm thử deny/expiry/revocation
  cho API monitoring trước khi mở đường đọc mới; không thêm cờ bỏ qua approval.
- `expected_raw` hiện vẫn bắt buộc theo schema diagnostic cũ nhưng chỉ là tham chiếu so sánh;
  không coi nó là quyền đọc, giá trị luôn bất biến hoặc tiêu chí transport PASS của mọi mẫu monitoring.
  Reference, scaling có evidence và policy authorization phải được quản lý riêng, không điền số giả để qua validator.

Đây là **đề xuất ranh giới tích hợp**, chưa có session policy, continuous authorization API,
polling hay REAL enablement được implement/cấp phép ở SW-MC-02. Không gắn vĩnh viễn transport
vào một hồ sơ one-shot; việc tách policy tương lai phải giữ nguyên yêu cầu được operator cấp quyền.

Ví dụ **chỉ offline**, dùng TEST-NET/D123 giả lập, không phải mapping máy:

```python
from gateway.plc.mc_udp import MCReadConfig, MitsubishiMCUDPReader

reader = MitsubishiMCUDPReader(MCReadConfig('192.0.2.10', 5040, 'D123', 'uint16'))
print(reader.preview().hex(' '))  # Không socket, không gửi PLC.
```

## Mapping D100/D104: tương quan, chưa xác minh

Nguồn là số GX/QD75MH4 người dùng bàn giao trong yêu cầu SW-MC-02, chưa có
project/export GX Works2 hoặc HMI, rung/cross-reference trong source đã kiểm tra.

| Quan sát | Phép ghép giả thuyết | Kết luận được phép |
| --- | --- | --- |
| D100=833, D101=1; Axis #1 current feed=6636.9 micro-m | `(1*65536 + 833)/10 = 6636.9` | Khớp số học với low-word-first 32-bit và hệ số 0.1; mẫu dương chưa phân biệt int32/uint32 |
| D104=-20, D105=-1; Axis #2 current feed=-2.0 micro-m | Word hex `FFEC FFFF`; 32-bit `FFFFFFEC` = -20 nếu signed; `/10 = -2.0` | Khớp giả thuyết int32 và hệ số 0.1; không xác nhận rung ghi hoặc đơn vị |

`micro-m` giữ nguyên cách ghi người dùng; không đổi thành mm. Chưa đủ evidence để gán
D100 → X_POSITION hay D104 → Y_POSITION. **Không suy luận địa chỉ Z.**
Chưa xác minh instruction/module buffer nào ghi các word, cập nhật theo chu kỳ nào,
ghi nguyên double-word hay tách word, độ ổn định/nhất quán lúc đọc, offset và engineering unit.
Cần current Ladder cross-reference + thông số QD75MH4 + HMI binding/format để chốt từng mapping.
Chi tiết semantic map vẫn `TBD / UNVERIFIED` trong `PLC_DEVICE_MAP.md`.

## Ranh giới tích hợp

`gateway/plc/interface.py:48` yêu cầu `read_data`, `read_product_event`, `get_health`.
Component này trả raw integer/transport diagnostics, **chưa phải `MitsubishiPLC(PLCInterface)`**.
Khi có Device Map được duyệt, lớp MitsubishiPLC tương lai mới có thể dùng reader,
chuyển semantic/scaling thành `MachineSnapshot` và báo `AdapterHealth`;
field chưa có nguồn phải giữ `None/UNKNOWN`, không lấy D100 tùy ý cho `position_x`.

`gateway/plc/factory.py` giữ SIMULATION mặc định, REAL vẫn fail-fast.
`gateway/main.py` giữ nguyên: `process_frame()` hiện chỉ chấp nhận SIMULATION,
gọi `simulate_sorting()` để tạo acknowledgement giả lập. Không nối raw reader vào
pipeline này: telemetry PLC thật không được đi kèm synthetic sort confirmation.
REAL pipeline tương lai cần thiết kế nguồn dữ liệu, product/cycle correlation,
acknowledgement PLC thật và chính sách lỗi riêng trước khi enable.

Không đổi interface/factory/Gateway/settings/FakePLC, database, frontend, WebSocket,
Product Sensor, Ladder, PLC parameters hoặc `.runtime` evidence đã dùng.

## Kiểm chứng

PowerShell tại `D:\Blister_AI_System`:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -p 'test_mc_udp*.py' -v
.\venv\Scripts\python.exe -B -m unittest discover -s tests -v
git diff --check
```

- MC focused **32/32 PASS**: 21 probe regression + 11 adapter tests mới.
- Full Python **212/212 PASS**, gồm SIMULATION và REAL fail-fast; test doubles cho DB/network.
- AST **83 files PASS**, `ast.parse` tracked + untracked Python, không execute source.
- So sánh AST với baseline xác nhận frame builder/parser/decoder và config/evidence validator
  giữ nguyên thuật toán (chỉ đổi tên class và thêm docstring); integration boundary files không đổi.
- `git diff --check` PASS; không test phần cứng. Không chạy Gateway/service/generator.
- Test mới bao phủ 16/32-bit, số âm, header/route/length/payload/end code lỗi,
  timeout không retry, sender sai, socket error/short send, config/evidence thiếu,
  scope cố định, fixed command, constructor/preview/import không tự I/O.
- Lần chạy focused đầu có một test fixture dùng unit rỗng thay vì null nên config chặn sớm;
  sửa test để kiểm tra đúng live gate, không nới validation. Các lượt focused/full sau đều PASS.

Final review chạy lại MC **32/32**, full Python **212/212**, AST **83 files**, diff check: **PASS**.
Không đổi logic source/tests sau review; bổ sung đánh giá authorization và chốt tài liệu.
Staged diff check phát hiện một dòng trống thừa EOF trong module mới (untracked trước staging);
đã bỏ dòng trống, chạy lại focused/full/AST và staged diff check trước commit.
Phạm vi commit đúng 9 tệp SW-MC-02; giữ lịch sử context/progress có trước.
Hardware accessed trong SW-MC-02: **NO**. PLC writes: **NO**. Không tag/push.
Tiếp theo: bổ sung Ladder/HMI/QD75 mapping và review ranh giới authorization/normalized adapter
trước phase integration riêng. Phase này không cấp phép live read mới.
