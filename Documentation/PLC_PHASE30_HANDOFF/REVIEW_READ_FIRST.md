# BLISTER AI — KIỂM TRA BÀN GIAO PLC PHASEMAIN, 29/10/2026

## Nguồn kiểm tra

- `pr_30_PhaseMAIN.gxw` (file nhị phân GX Works2; chưa mở/compile bằng GX Works2 trong môi trường kiểm tra).
- `pr_30_PhaseMAIN.pdf` (169 trang; bản in Ladder MAIN kết thúc step 2908 ở trang 169).
- `Cross Reference.pdf` (57 trang).
- Source Python Phase09C/Quality/Recipe: kết quả được operator chuyển nguyên văn, **không được chạy lại trên PC Windows ở lần kiểm tra này**.

## Kết quả xác minh từ Ladder

1. PDF trang 11–12: PLC `192.168.0.10`, MC Protocol UDP Binary cổng 5040. Trang 10: QD75MH4 tại base `0080`. Trang 16: `DMOV U8\G1150 D400` đọc một giá trị định vị; **không phải encoder-at-capture đồng bộ camera**.
2. PDF trang 165–166: AUTO Direct staging đọc `D210..D213`, trigger `M510 OR M540` → `M511`; `D200` quản lý trạng thái Job. PDF trang 166: NG class 2–4 kích `M640` → `D260..D265`; class OK không yêu cầu pick.
3. PDF trang 167 step 2642–2659: `M306` cùng các cờ điều kiện tạo `PLS M810`; `BMOV D1328 D3000 K64`, `DMOV D1332 D3080`, tăng `D3082`, SET `M820`. M306 đến từ nhánh receiver xử lý TEST (xem trang 140–141); không thể suy ra source2 AI đã được bật.
4. PDF trang 168 step 2788–2805: snapshot thứ cấp `BMOV D3000 D3100 K64`, sequence `D3080 -> D3164` và kiểm tra `D3104` so với `D3164`.
5. PDF trang 169 step 2812–2889: kiểm tra magic/version/source/mode/class và các guard. Trong đó `D3102=K1`, `D3103=K1` (đối chiếu `MAILBOX_PROTOCOL.md` để định danh chuẩn). Hiện **không có bằng chứng source2 đã được phép đi qua**.
6. PDF trang 169 step 2889–2908: xử lý chỉ tạo `M838`, `M839`, `M840`, `M841`; kết thúc chương trình bằng `END`. Không thấy `MOV/BMOV` từ bridge vào `D210..D213`, cũng không có nhánh phát `M540` từ bridge. Xref cho `D210`: AND> step2390 và BMOV step2401 (đọc); `M510` LD step2368; `M540` OR step2369. Do đó **bridge validated receipt → AUTO staging chưa khép kín**.
7. Xref: `M820` chỉ có `SET` step2660; `M831` `SET` step2800; `M841` `SET` step2907; không có `RST` được liệt kê trong Xref. Cần kiểm tra vòng đời reset/ack/rearm và multi-job; không kết luận có thể chạy liên tục chỉ từ one-shot.
8. Xref không ghi nhận `M812` trong MAIN bản này, phù hợp việc cô lập diagnostic; tuy nhiên cần verify phiên bản thực sự đã download lên CPU.
9. PDF trang 167 step2587–2618 sử dụng `M699` cho simulated motion handshake (`D270`, `M650`, `M670`); đây **không phải** phản hồi QD75 servo thực.

## Đánh giá tích hợp

- Python Phase09C: operator báo 141 tests PASS, TEST ACK trên simulator, single writer/dedup/ledger; chưa live PLC write.
- Vision: camera LIVE → Object UID → Candidate đã có; Product Recipe 2×5 vẫn `PROPOSED`, QualityResult REAL vẫn UNKNOWN, MACHINE/TCP và encoder-at-capture chưa được chấp thuận. `eligible_for_motion=false` là đúng.
- Người vận hành báo đã triển khai E-Stop phần cứng nối QD75MH4. **Thông tin này được ghi nhận như khai báo hiện trường**, không thay cho biên bản đo/kiểm thử dừng và không có trong bản in để đối chiếu.
- Bản file GXW/PDF không đủ để khẳng định CPU thực đang chạy đúng revision; cần kiểm tra online program/parameter compare và logic/feedback safety.

## Việc cần thực hiện theo thứ tự, không bật motion

A. **Codex trên PC:** đưa đủ 3 file vào `Documentation/PLC_PHASE30_HANDOFF`; hash/đối chiếu revision, kiểm tra Gateway `gateway/plc/mc_udp.py` và `result_mailbox.py`; thực hiện kết nối PLC **READ ONLY**, đọc các vùng được xác minh (ví dụ D200, D270, D1100..D1115, D1480..D1483) trong trạng thái machine stop, tạo JSON báo cáo kết nối; không ghi bất kỳ M/D nào. Không dùng ping đơn thuần để kết luận MC Protocol PASS.

B. **PLC specialist:** hoàn thành validated receipt → owned staging/dispatch, mapping Job ID/class/unit; bổ sung yêu cầu source2 theo contract, sao cho AI Live không mạo danh TEST; chính sách release cache/slot và reset các SET latch; giới hạn mạch test/diagnostic; tách Mailbox ACK, Job ACTIVE, Motion DONE, Job DONE. Xác minh GXWorks2 compile và GX Simulator2 nhiều Job, guard invalid + BUSY/reset/duplicate.

C. **Sau GX PASS:** operator tiến hành MC Protocol TEST tại CPU thực với motion cách ly và sự đồng thuận của PLC specialist; sử dụng duy nhất sender/codec V2, không ghi thẳng D210/M540, không set M699. Kết quả đọc/ACK chỉ là receipt, không tự gọi Job DONE.

D. **Để gắp thật:** Quality Product Recipe chính thức và ground truth, camera→machine/TCP, encoder-at-capture và timing, hành trình/limit/interlock, thực nghiệm E-Stop/servo feedback, rồi 1 NG Job tốc độ thấp trước khi nâng highspeed.

## Câu hỏi review ưu tiên cho PLC

- M838/M839/M841 được kết nối vào staging/trigger ở đâu? Nếu không có, bổ sung gate và trạng thái sở hữu.
- M820/M831/M841 khi nào được reset? Epoch/lease/seq nào xác nhận rearm và chuyển job kế tiếp?
- Source2 được xử lý tại receiver validator và bridge thế nào? Chặn raw detection/UNKNOWN/geometry null ra sao?
- D210..D213 loại dữ liệu/đơn vị nào, mapping JobID/seq/class/location như thế nào? Kiểm tra không truncate UID/sequence 32bit.
- Cache receipt bốn slot được giải phóng bởi Job ACK hay Job DONE; backpressure và retry có đúng contract không?
- Với OK không pick, cảm biến passage xác nhận DONE nằm ở đâu? Với NG, đâu là tín hiệu Motion DONE thực, không dựa `M699`?
- Bằng chứng E-Stop wiring/test và QD75 feedback, parameter, revision đúng CPU đang RUN ở đâu?

## SHA256
- `pr_30_PhaseMAIN.gxw`: `4f8eb399d071492b1dc2b27dcda50e17cdefc07d626b43e756e593dc64242e5d`
- `pr_30_PhaseMAIN.pdf`: `636dd8780ac4b18cfd9d32529c3da90f3a985680a693ea626b57306694efeb29`
- `Cross Reference.pdf`: `2ee054d3e4722135dcf9f2ecf7ed11a9f1f418386589b242122a4015592a868c`
