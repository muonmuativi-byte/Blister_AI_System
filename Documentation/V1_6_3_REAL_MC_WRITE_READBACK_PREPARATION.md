# V1.6.3 — chuẩn bị MC WRITE/READBACK một word

Ngày audit: 2026-10-26. **REAL MC READ PASS — operator xác nhận. REAL MC WRITE/READBACK BLOCKED — EVIDENCE_MISSING; chưa đạt PREPARED — PENDING EXPLICIT APPROVAL.**

## 1. Kết quả READ được giữ nguyên

Operator xác nhận tại `192.168.0.10:5040`: D400–D401 = `[36173, 5]`; D1100–D1115, D1400–D1403, D1480–D1483 đều bằng 0. Không yêu cầu lặp bài đọc thủ công. Đây là kết quả do operator bàn giao, không phải lần Codex đọc thiết bị hoặc tái kiểm raw log. Giá trị 0 không chứng minh địa chỉ rảnh, mailbox READY hoặc quyền ghi.

## 2. Hồ sơ mới đã nhận trong lúc audit

Kiểm kê đầu task chỉ có GXW22/10 và Markdown cũ. Trong lúc kiểm tra cuối, PLC_HANDOFF được cập nhật từ bên ngoài task: GXW cũ không còn trong thư mục, ba file mới xuất hiện. Codex không thực hiện thay đổi bộ hồ sơ này. Báo cáo dưới đây dùng bộ mới:

| File trong PLC_HANDOFF | SHA256 | Đã kiểm tra |
| --- | --- | --- |
| `pr_24_10_TEST_GXW2.gxw` | `0b722d37b66df55e0f847046a4683012d59ab11f6fe647eef5e05b3487183c2c` | Hash bản handoff; chưa giải mã/compiler hoặc xác minh khớp CPU |
| `Print_Ladder_GXW2yv.pdf` | `6e3060bb6da122b9e36af9c7a1f95b82e4d24f0c7a61f9294dbea3ab8b4f0f03` | 157 trang: parameters 1–15, MAIN 16–157, ngày in 24/10/2026 |
| `DEVICE_MAP_V1_6.csv` | `141b9832ed71eb7238b9e10d63abdd93e1ad8fb0c62edabc00f976ad1fe70636` | Map mailbox/staging/state/CRC/cache, không phải Device List toàn máy |
| `b_n_b_n_giao_h_th_ng_plc.md` | `2c3c2bb0a24aed443dabf47791400b79373fb3e17d933227780be0a6c604bfc6` | Bản cũ, không dùng làm Ladder 24/10 |

Bản gốc `D:/KhoaHocDoAn/Main!!!/GxWork2/pr_24_10_TEST_GXW2.gxw` có 1,043,968 bytes; lúc thử hash bị tiến trình khác giữ. Bản handoff mới đã hash được, không còn coi GXW/PDF/CSV là thiếu. Chưa chứng minh hai bản GXW giống nhau hoặc khớp CPU.

**Chính xác phần còn thiếu** (tên dưới là tên bàn giao đề nghị, không giả nhận tên gốc):

| File đề nghị | Phần chưa có trong bộ đã nhận |
| --- | --- |
| `GXW_20261024_CROSS_REFERENCE.csv` | Cross Reference toàn project và truy vấn địa chỉ scratch được dành riêng; PDF có tham chiếu A/S, B/D cạnh rung nhưng chưa phải chứng cứ một D không được dùng ở mọi nơi |
| `GXW_20261024_DEVICE_LIST.csv` | Device Use/List toàn chương trình và vùng reserved; CSV hiện có chỉ map V1.6 |
| `GXW_20261024_AUTO_REFRESH.pdf` | Intelligent module/network Auto Refresh; PDF đã có CPU parameters nhưng chưa thấy báo cáo Auto Refresh QD75/module tương ứng |
| `HMI_20261024_DEVICE_USAGE.csv` + source/export HMI | GOT/SoftGOT bindings, macro/recipe/script/indirect và client ghi ngoài; nếu không có phải xác nhận rõ. Các GTX lịch sử ngoài repo chưa xác minh revision đang dùng |
| `GXW_20261024_SCRATCH_REVIEW.md` | Một D được dành riêng; audit block/index/indirect/FB/task, người review/ngày, revision khớp CPU và ownership không reader chức năng/writer khác |

Không cần hoàn thiện mailbox v2 để thử scratch; cần biết các vùng nó chiếm để loại trừ xung đột.

## 3. Audit bộ mới

Đã trích text toàn bộ 157 trang vào `.runtime/v163_audit/ladder.txt`, tìm các instruction block/DMOV/index/refresh và xem ảnh trang 7,35,74,135 để đối chiếu bố cục/lệnh. Chưa review trực quan từng rung của cả 157 trang, chưa compile hay đọc CPU.

| Hạng mục | Bằng chứng | Kết luận |
| --- | --- | --- |
| CPU/program/device | PDF p2: File Register/Device Initial Value/Local Device Not Used; p5 liệt kê MAIN Scan; p7 D=12K và cột latch/local/write protection trống | Có thông tin cấu hình từ bản in; không chứng minh D bất kỳ rảnh |
| Cross Reference | A/S và B/D cạnh rung, ví dụ p35 D1000/D1200/D1401 | PARTIAL; chưa Device List và audit candidate toàn hệ thống |
| HMI/external writer | Chưa có export đang dùng | BLOCKED |
| Auto Refresh | PDF CPU parameters p1–15; chưa thấy module Auto Refresh | BLOCKED |
| Indirect/index | Không tìm thấy token Z số, D số Z số, ZR số hoặc @D số trong text trích; chưa full IL/label/source review và HMI/module audit | Không coi kết quả tìm chuỗi bằng chứng không có indirect |
| Device Map | CSV mới cấp D1200–D1391 staging/snapshot, D1400–1403 state/READY, D1410–1425 tính COMMIT/unsigned, D1440–1455 ACK staging, D1460–1465 CRC, D1470/cache used, D1472–1475 highwater/count, D1480–1483 epoch/lease, D1500–1560 CRC buffer, D1600–1855 receipt cache | Tất cả loại khỏi scratch, kể cả giá trị hiện bằng 0 |

Mở rộng các lệnh block thấy trong PDF (địa chỉ đầu không đại diện toàn vùng):

| Trang / lệnh | Khoảng nguồn → đích |
| --- | --- |
| 35: BMOV D1000 D1200 K64 | D1000–1063 → D1200–1263 |
| 36: BMOV D1000 D1264 K64 | D1000–1063 → D1264–1327 |
| 71: BMOV D1264 D1500 K61 | D1264–1324 → D1500–1560 |
| 74: BMOV D1501 D1500 K60; MOV D1465 D1560 | D1501–1560 → D1500–1559; D1560 cũng có writer riêng |
| 130: BMOV D1264 D1328 K64 | D1264–1327 → D1328–1391 |
| 135: bốn BMOV D1328 tới D1600/D1664/D1728/D1792 K64 | D1328–1391 → D1600–1663 /1664–1727 /1728–1791 /1792–1855 |
| 140: BMOV D1440 D1500 K14 | D1440–1453 → D1500–1513 |
| 143: BMOV D1501 D1500 K13 | D1501–1513 → D1500–1512 |
| 148: BMOV D1440 D1100 K16 | D1440–1455 → D1100–1115 |

BKCMP còn đọc cả vùng: p36 D1200/D1264 K64, p109/111/113/115 D1280 so với D1616/D1680/D1744/D1808 K24, p149 D1000/D1264 K64. Reader chức năng cũng loại scratch dù không ghi.

DMOV và phép toán double word bao gồm word kế tiếp: p16 U8\G1150→D400/401; nguồn motion D34/35, D36/37, D38/39, D40/41, D58/59; p135 D1332/1333→D1472/1473; p138–139 các cặp epoch/lease/seq/CRC/count tới D1444..1455; p146 D1460/1461→D1454/1455. P22–30 có ZP.PSTRT dùng D42,D46,D62,D66,D72,D82,D86,D92,D96,D100,D104,D108,D112 làm đầu control block; không xem word lân cận là rảnh khi chưa mở rộng toàn bộ instruction contract.

Map template `Documentation/PLC_DEVICE_MAP.md` chưa đồng bộ bản CSV này. Markdown cũ nối D1010→D200→motion không thay thế Ladder mới; không lấy mô tả cũ kết luận revision mới đang có đường đó.

**Chưa đề xuất địa chỉ số và chưa cấp allowlist.** Loại mailbox TX/ACK, encoder, motion, staging/cache/CRC và mọi vùng reserved. Không chọn khoảng hở giữa các vùng CSV: thiếu HMI/refresh/Device List và xác nhận dành riêng nên vẫn BLOCKED.

## 4. Hướng dẫn operator hiện tại (offline)

Địa chỉ đã xác minh: **CHƯA CÓ**. Allowlist: `[]`. Script WRITE: **chưa tạo**, đúng điều kiện chỉ tạo sau khi có bằng chứng địa chỉ an toàn. Không có lệnh LIVE WRITE hợp lệ ở giai đoạn này.

Nếu cần xem trạng thái chuẩn bị, mở **Windows PowerShell**, chạy từ thư mục gốc (không phải bài đọc PLC lại):

```powershell
Set-Location -LiteralPath 'D:\Blister_AI_System'
.\venv\Scripts\python.exe -B -m scripts.plc_communication_check --scratch-plan
```

Kết quả dự kiến: `SCRATCH_NOT_APPROVED`, `full_mailbox=BLOCKED`; `result.json` chứa `approved_device=null`, `write_allowlist=[]`, `mc_1401_frame=null`, `live_write_available=false`. Exit code 0 chỉ nghĩa xuất kế hoạch offline thành công, **không phải WRITE PASS**. Trường reason của helper cũ nói package chưa có đã lỗi thời một phần: GXW/PDF/CSV đã nhận; blocker còn lại là HMI/refresh/Device List và xác minh scratch như mục 2–3.

## 5. Điều kiện để tạo script sau audit

Sau khi một D có đầy đủ bằng chứng không có reader chức năng/writer khác, tạo utility độc lập mailbox, tái dùng codec MC hiện có, DRY_RUN mặc định, hardcode đúng một D/1 word/endpoint đã duyệt. Không cho CLI thay địa chỉ, count hoặc command tùy ý. LIVE chỉ do operator chạy sau xác nhận riêng địa chỉ/revision và cô lập chuyển động theo quy trình máy; Codex không chạy LIVE. Phải kiểm tra mọi gate trước mở socket, khóa phiên để tránh chạy song song và ghi log bền vững trước mỗi thao tác ghi.

Trình tự dự kiến: 0401 đọc O → lưu O bền vững → 1401 ghi T (một uint16 khác O) → 0401 xác minh T → 1401 phục hồi O → 0401 xác minh O. Chưa chốt T số cụ thể vì chưa duyệt địa chỉ/giá trị; bản hướng dẫn LIVE phải ghi chính xác quy tắc T và các xác nhận trước khi phát hành.

Log cần có revision/hash bằng chứng, operator/approval, endpoint, địa chỉ/count, O/T, thời gian UTC và monotonic/RTT, request/response hex, end code, trạng thái từng bước, lỗi và tình trạng phục hồi. Nếu ghi timeout thì kết quả UNKNOWN, không suy ra chưa ghi; không retry mù. Lỗi test readback phải chuyển sang quy trình phục hồi có kiểm soát khi kết nối còn xác minh được; mất kết nối/ghi trễ có thể ngăn phục hồi, phải lưu O và yêu cầu operator đối soát. Không được hứa luôn khôi phục được khi mất điện/mạng hoặc tiến trình bị dừng.

PASS thật chỉ khi write/readback T khớp và restore/readback O khớp, đúng một D, các phản hồi hợp lệ/end code 0000. Sai T/O hoặc end code lỗi: FAIL; timeout/mất log/không xác minh được phục hồi: UNKNOWN, tuyệt đối không PASS. Thiếu bằng chứng hoặc approval: BLOCKED trước network. Scratch PASS không nghiệm thu mailbox hoặc chuyển động.

## 6. Kiểm chứng và bước tiếp theo

- Đọc helper/test MC hiện có, hồ sơ bàn giao cũ và bộ GXW/PDF/CSV mới, Device Map và patch package; kiểm kê/hash hồ sơ mới, trích 157 trang và kiểm tra hình các trang nêu trên. Không suy diễn cross-reference từ chuỗi trong GXW nhị phân.
- 5/5 test `test_plc_communication_check.py` PASS: transport mock, chặn thiếu approval, semantics/count, dry-run/scratch không socket, giữ lỗi raw và dừng. Không DB/PLC/camera/network thật.
- Chạy offline scratch-plan: `.runtime/plc_communication_check/run-20261026T032738709313Z/result.json`, đúng allowlist rỗng và không frame 1401.
- Chỉ bổ sung tài liệu và context/progress; giữ nguyên Vision V1.5.3, mailbox v2, GXW, PLC parameters và thay đổi sẵn có của người dùng. Không force bit, sửa/download Ladder, LIVE hoặc commit.
- Bước tiếp theo: bổ sung các exports còn thiếu ở mục 2 và xác nhận bộ đã nhận khớp revision CPU; audit một D trước, rồi mới tạo/test utility và xin duyệt địa chỉ cùng điều kiện cô lập. Không cần chạy lại MC READ.
