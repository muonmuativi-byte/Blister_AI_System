# 4.4.6 — Axis 4 encoder / MC UDP audit

2026-10-21. OFFLINE PREPARED / PENDING DESIGN APPROVAL. Không có request PLC,
camera, motion, thay Ladder/Auto Refresh/Device Map hoặc commit trong lượt này.

## 1. Bằng chứng và transport hiện có

HEAD kiểm tra thực tế: `705ecff2aa28b64fcf5f90fc667419e802ffbe0c`.
Working tree đã có nhiều thay đổi Vision/calibration chưa commit; bảo toàn.
Đọc AGENTS, context, PLC_DEVICE_MAP, PLC_AXIS4_ENCODER_EVIDENCE,
MC_UDP_ADAPTER, source `gateway/plc/mc_udp.py`, CLI `scripts/mc_udp_probe.py`,
factory và hai bộ test MC. Hồ sơ Axis4 ngày17/10 còn TBD; bằng chứng USER mới
bên dưới bổ sung hồ sơ cũ, không tự sửa physical Device Map.

- MCReadConfig → build_read_request → MitsubishiMCUDPReader.read_once →
  parse_read_response. Binary3E, connected CPU, command cố định0401/0000,
  D-device A8, low word trước; int32/uint32 đọc2word trong **một** datagram.
- Kiểm tra header/route/length/payload/endcode/sender; error giữ raw/endcode,
  không đổi missing thành0. Timeout0.1–10s; một send/receive, không retry/poll/write.
- Gate trước socket yêu cầu evidence/approval, scale/unit/expected_raw. Chuỗi
  evidence không phải xác thực quyền hay giấy phép polling. expected_raw chỉ đối
  chiếu diagnostic, không đòi encoder động luôn bằng một số cố định.
- Reader không có timestamp/RTT, lock single-owner toàn ứng dụng hay transaction ID
  của4E. Hai word trong một response không chứng minh PLC copy nguyên tử.
- Source search chỉ thấy CLI gọi reader; factory REAL vẫn chặn. Không có worker
  Gateway/Vision gọi MC reader trong source đã kiểm tra. Không kết luận các app
  bên ngoài/GX Works2 hiện không đọc đồng thời; chưa kiểm tra network/process LIVE.
- Endpoint192.168.0.10:5040/UDP/Binary3E và D100=833 là **lịch sử USER**;
  không có kết nối hiện tại được kiểm chứng. Parser mới không nạp endpoint này.

## 2. Kết luận manual

[SH-080811ENG-Y](https://dl.mitsubishielectric.com/dl/fa/document/manual/plc/sh080811eng/sh080811engy.pdf),
§5.1.2 trang in55: danh sách3E có0401/0000, không có0601.
Trang57 có D/A8, không có U\\G; §5.1.3 trang60 giới hạn CPU đang kết nối.
Do đó **không có đường đọc trực tiếp Md.101 được hỗ trợ qua MC của Ethernet
tích hợp này**. GX Works2 đọc U8\\G1150 không chứng minh MC0401/0601 làm được.
Không gửi0601. Chọn phương án mirror CPU D sau duyệt thiết kế.

[QD75MH IB-0300117-B](https://dl.mitsubishielectric.com/dl/fa/document/manual/ssc/ib0300117/ib0300117b.pdf):
Md.20 là Current feed value; Md.21 là Machine feed value, không đồng nhất
Md.101 Real current value. Xem5-142,9-70,12-30; Pr.21 ảnh hưởng current feed
trong speed control. Không dùng các tên này thay thế feedback hoặc suy ra D-map.

## 3. Evidence máy và bảng bàn giao

VERIFIED—USER là người vận hành xác nhận; chưa có bản GX/export/raw MC mới để
đánh dấu VERIFIED—MACHINE trong phần mềm.

| Dữ liệu | Nguồn / địa chỉ | Kiểu, đơn vị | Chu kỳ / trạng thái |
|---|---|---|---|
| CPU/module | Q04UDEHCPU/QD75MH4, Start I/O0080H | Axis4 conveyor | USER |
| Actual position | Md.101, U8\\G1150–G1151 | signed32,0.0001mm/raw | USER; chu kỳ end-to-end TBD |
| Speed mode | ZP.PSTRT4, positioning No.3; JOG F/R có trong Ladder theo USER | Không phải feedback | Rung thực chưa có |
| Chiều | T+ tăng raw, T− giảm raw | Dấu encoder | USER; chưa gắn vector CAMERA→PICK |
| CPU mirror | D_base và D_base+1 **TBD/PROPOSED** | low/high word int32 | Chưa cấp địa chỉ |
| Snapshot sequence | CPU D pair **TBD/PROPOSED** | uint32 odd/even | Chưa triển khai |
| Encoder epoch / source tick | CPU range **TBD/PROPOSED** | width/unit/persistence TBD | Chưa triển khai |
| READY/RUN/ALARM/servo | Source/địa chỉ/mask TBD | null, không false/normal giả | Chưa xác minh |
| Host request start/end | Caller monotonic clock | s; RTT ms | Parser nhận, chưa có LIVE instrumentation |
| Camera capture association | Clock transform/uncertainty TBD | UNSYNCHRONIZED | encoder_at_capture=null |

Số học với cùng baseline3839:

| Belt đo | Raw | Delta raw | Delta mm | Sai lệch mm |
|---|---:|---:|---:|---:|
| Ban đầu |3839|0|0|—|
|100mm|1004906|1001067|100.1067|+0.1067|
|130mm|1300728|1296889|129.6889|−0.3111|

Đây là dấu **trên dây băng**. Chưa xác minh trượt vỉ, tốc độ thực, độ lặp lại,
uncertainty dụng cụ, encoder resolution/electronic gear hay đáp ứng động.

## 4. Mirror đề xuất — chưa thực hiện

Không tìm thấy project GX/Ladder/AutoRefresh export trong repo khi tìm cả ignored.
Không đủ cross-reference để tuyên bố bất cứ D nào trống. D30–D31 và D570–D571
được yêu cầu kiểm tra nhưng chưa có bảng nguồn/destination/axis/word-count;
không xác nhận chúng là Md.20, Md.21 hoặc Md.101. D100/D104 là evidence cũ Axis1/2.
**Chưa thể chọn số D cụ thể một cách có căn cứ.** Vùng symbolic trong bảng là
đề xuất để duyệt sau khi có all-device cross-reference, gồm cả indexed/indirect
access, block move, HMI, refresh, latch range, labels và initial values.

Thiết kế dự kiến: một writer PLC tạo snapshot feedback32bit nhất quán từ module,
đánh sequence odd trước cập nhật, copy position/epoch/source tick/status rồi
publish even sau cùng. Reader tương lai đọc sequence_before → payload →
sequence_after bằng reader0401 hiện có; chỉ chấp nhận sequence bằng nhau và even.
Phải xác minh chính sequence32bit/copy module→CPU không bị xé, ordering và thời
gian wrap/ABA; seqlock không sửa được nguồn đã bị xé trước khi publish.
Không dùng hai lần đọc bằng nhau làm bằng chứng tuyệt đối nguyên tử.

Reset/HOME/current-value-change/khởi động lại phải tạo epoch mới; không nối delta
qua epoch. Rollover không tự unwrap khi chưa duyệt quy tắc. Servo OFF/alarm/CPU
STOP phải làm nguồn invalid theo status đã xác minh, không suy ra từ raw đứng yên.
Heartbeat/source tick phải phân biệt conveyor đứng yên với mirror bị đóng băng.
Chu kỳ module, scan PLC, refresh, network, RTT và camera exposure phải đo riêng;
host receive time không phải thời điểm module lấy mẫu.

## 5. Parser offline và giới hạn

`gateway/plc/axis4_encoder.py:encoder_sample` tái sử dụng parse_read_response;
nhận recorded packet hoặc MCReadError, config int32/mm rõ ràng, host monotonic
start/end/now/clock identity, TTL caller, epoch và sequence evidence. Không có
socket hay reader thứ hai. Không gán mirror address mặc định.

- Xuất raw/mm, diagnostic delta/direction, read_result/endcode, RTT, quality,
  stale_reason, epoch/reset, sequence và status nullable.
- Không có sequence → CONSISTENCY_UNVERIFIED; khác/odd → torn/in-progress;
  timeout/protocol error → null position; thời gian lỗi bị từ chối.
- Delta chỉ trong cùng epoch/clock, thứ tự thời gian đúng, baseline còn mới.
  Bước nhảy ≥2^31 raw bị chặn; reset nhỏ không thể tự phát hiện chỉ từ2giá trị,
  cần nguồn reset/epoch thật và giới hạn vận tốc được duyệt sau.
- coherence=true chỉ kiểm tra cấu trúc **evidence do caller cung cấp**, không
  chứng nhận writer PLC. quality tối đa PROVISIONAL, validity=false,
  machine_ready=false. Host TTL không phát hiện mirror frozen/PLC age chưa biết.
- Camera luôn UNSYNCHRONIZED, encoder_at_capture=null, object_uid=null;
  không sửa ObjectLedger. Future correlation dùng object_uid + observation ID,
  capture timestamp/clock + encoder epoch + sample sequence và uncertainty,
  chỉ nội suy khi có hai mẫu bao quanh capture trong clock đã đồng bộ.

```text
Servo feedback → QD75MH4 Md.101
    → [PROPOSED coherent CPU mirror + epoch/status/sequence]
    → existing MC0401 reader → offline parser contract
    → [FUTURE clock alignment] ← camera capture + object_uid observation
    → [FUTURE belt displacement + slip model + BOARD→MACHINE/TCP]
    → pick prediction (BLOCKED)
```

Motor feedback ≠ belt displacement ≠ blister position ≠ encoder-at-capture
≠ predicted PICK. Kết quả Vision vẫn PROVISIONAL/UNKNOWN; không cấp quyền motion.

## 6. Kiểm thử và bước operator

Thực chạy32MC regression +10encoder = **42PASS,0FAIL,0SKIP**.
Fixtures MC/sequence/time là SIMULATED;3raw là số USER cung cấp được kiểm tra
số học offline. Socket trong tests bị mock/block. Không đọc PLC hoặc database.

PowerShell từ project root (chỉ offline):

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
& 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_mc_udp*.py' -v
& 'D:\Blister_AI_System\venv\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_axis4_encoder.py' -v
```

Operator cung cấp **bản sao offline**, chưa cần vận hành: I/O Assignment/module
tree; QD75MH4 Auto Refresh đầy đủ (đặc biệt D30/D570); cross-reference all D;
rung writer/START/JOG/reset; Axis4 Pr.1–4/Pr.21, dataNo.3; ảnh monitorMd.101,
CPU/module/servo status; cấu hình Ethernet đang dùng. Sau đó duyệt D range,
coherent-copy/epoch/tick policy trước bất cứ sửa PLC nào.

Kế hoạch READ-ONLY tương lai, **chưa thực hiện/chưa cấp quyền**:

1. Sau triển khai mirror bằng một task PLC riêng được duyệt, đối chiếu GX module
   và D pair khi đứng yên; xác nhận endian, sign, scale, version của snapshot.
2. Duyệt đúng endpoint, mọi word position/sequence/epoch/status, sốrequest/rate,
   thời hạn và điều kiện dừng. Không tái dùng approval đọc D100 cũ.
3. Dùng client hiện có, single-owner tuần tự; ghi raw request/response, monotonic
   start/end/RTT, source tick, GX evidence; không retry ngầm, không viết thiết bị.
4. Chỉ quan sát các chế độ operator đã cho phép trong quy trình riêng; xác minh
   dấu, lặp lại belt displacement, stale khi mất cập nhật, reset/epoch/servoOFF/
   alarm bằng evidence phù hợp, không chủ động tạo lỗi hay chạy motor từ reader.
5. Chốt latency/clock uncertainty/tần suất trước ghép Vision; đo slip vỉ và vùng
   camera→pick/BOARD→MACHINE/TCP riêng. Chưa đủ thì handoff vẫn blocked.

File mới: parser, tests, báo cáo này. Chỉ cập nhật context/progress; transport,
Device Map, Ladder, Vision và artifact P1–P4 giữ nguyên trong lượt này.

**AXIS 4 ENCODER READER — OFFLINE PREPARED / PENDING DESIGN APPROVAL.**
