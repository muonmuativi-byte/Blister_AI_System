# KẾ HOẠCH TỔNG THỂ & HƯỚNG DẪN ĐẤU NỐI TÍCH HỢP FPGA (`EBAZ4205`)
## HỆ THỐNG ĐO LƯỜNG ĐỘ TRỄ & PHÂN TÍCH SAI SỐ PHẦN CỨNG (HARDWARE DIAGNOSTIC & JITTER ANALYZER)

**Phạm vi tài liệu:** Tài liệu hướng dẫn duy nhất, xuyên suốt từ con số 0 cho tới khi thu được số liệu & biểu đồ đưa vào báo cáo Đồ án Tốt nghiệp (ĐATN).  
**Nguyên tắc vàng:** **0% can thiệp, 0% rủi ro** cho hệ thống phân loại vỉ thuốc đang chạy ổn định (PLC Q04UDEH + QD75MH4 + Basler + YOLO + Fly-Pick Daemon + HMI + Web SCADA). Nếu rút bo FPGA ra, hệ thống chính vẫn chạy AUTO bình thường 100%.

---

## PHẦN 1: GIẢI PHẪU PHẦN CỨNG BẠN ĐANG CÓ (ĐỐI CHIẾU TỪ ẢNH THỰC TẾ)

Bộ thiết bị bạn nhận được gồm 3 thành phần ghép sẵn với nhau:

1. **Bo mạch chính `EBAZ4205`**
   - **Chip trung tâm:** Xilinx Zynq-7000 SoC (`XC7Z010-1CLG400C`), bên trong tích hợp 2 phần trên cùng một con chip:
     * **PS (Processing System):** 2 nhân ARM Cortex-A9 (667 MHz), đi kèm RAM DDR3, khe thẻ MicroSD và cổng mạng RJ45 100Mbps.
     * **PL (Programmable Logic):** Phần cứng FPGA thuần túy (~28.000 Logic Cells) chạy xung nhịp 50–100 MHz (độ phân giải thời gian tới 10 nanosecond).
   - **Lưu ý cực quan trọng về Clock của `EBAZ4205`:** Trên bo `EBAZ4205` trong ảnh của bạn, khu vực thạch anh rời cho phần PL (`Y2`/`Y3`) chưa hàn sẵn, chỉ có thạch anh `33.333 MHz` nuôi phần PS và `25.000 MHz` cho chip mạng. Vì vậy, khi lập trình bằng Vivado, ta sẽ dùng khối **ZYNQ7 Processing System** để xuất xung nhịp chuẩn **`FCLK_CLK0 = 100 MHz`** cấp nội bộ sang phần FPGA (PL). Cách này **không cần hàn thêm linh kiện** lên bo!

2. **Bo mạch mở rộng gắn kèm `EBAZEXT-V2 (20220108)`**
   - Cắm sẵn vào 3 cổng `DATA1, DATA2, DATA3`.
   - **Các thành phần sẵn có & ký hiệu chân in trực tiếp trên mạch:**
     * **2 đèn LED test:** `D2` nối chân FPGA **`T19`**, `D3` nối chân **`V20`**.
     * **2 nút nhấn test:** `SW1` nối chân **`U19`**, `SW2` nối chân **`P19`**.
     * **Cổng USB Type-C (`POWER / UART`):** Tích hợp sẵn chip chuyển USB-UART nối với **`TXD = J20`**, **`RXD = K19`**. Cắm thẳng cáp Type-C vào máy tính là đọc được dữ liệu Serial (không cần mua thêm mạch USB-TTL ngoài).
     * **Cổng HDMI OUT (`J1`):** Xuất màn hình phụ trực tiếp từ FPGA (mở rộng nâng cao).
     * **Hàng rào chân GPIO 3.3V (Header J3 góc dưới trái):**
       | Cột trái | Cột phải | Ghi chú trên mạch |
       | :---: | :---: | :--- |
       | `3V3` | `GND` | Nguồn 3.3V nuôi mạch opto phía FPGA & Mass chung |
       | `J20` | `T20` | `J20` dùng cho UART TX; `T20` có đánh dấu Pull-up |
       | `R18` | `R19` | **Khuyên dùng làm Kênh đo 1 & Kênh đo 2** |
       | `P20` | `N20` | **Khuyên dùng làm Kênh đo 3 & Kênh dự phòng** |
       | `P18` | `N17` | Chân GPIO tự do |
       | `M18` | `M17` | Chân GPIO tự do |
       | `M20` | `M19` | Chân GPIO tự do |
       | `L17` | `L16` | Chân GPIO tự do |
       | `L20` | `L19` | Chân GPIO tự do |

3. **Mạch nạp & gỡ lỗi `Xilinx Platform Cable USB II (Model DLC10)`**
   - Cắm cổng USB (dây xanh) vào máy tính; sợi cáp dẹt cầu vồng 14 chân cắm sẵn vào cổng JTAG trên bo `EBAZ4205`.
   - Đèn `STATUS` trên hộp trắng chuyển **xanh lá** nghĩa là nhận đúng mạch nạp và bo FPGA đã có nguồn sống.

---

## PHẦN 2: MUA THÊM LINH KIỆN NGOÀI & CẢNH BÁO AN TOÀN ĐIỆN

> [!CAUTION]
> **NGUYÊN TẮC SỐNG CÒN CHỐNG CHÁY CHIP FPGA:**
> Toàn bộ chân GPIO của bo `EBAZ4205` / `EBAZEXT-V2` chỉ chịu được mức điện áp logic **0V – 3.3V**.
> Tủ điện PLC Mitsubishi (`QY42P` / `QX42`) và cảm biến quang `OPTEX Z3D-100N` chạy ở mức điện áp **24V DC** (hoặc 10–30V DC).
> **TUYỆT ĐỐI KHÔNG BAO GIỜ** cắm trực tiếp dây 24V hoặc dây tín hiệu từ tủ PLC/cảm biến vào chân GPIO của bo FPGA! Mọi dây tín hiệu từ ngoài đưa vào FPGA **BẮT BUỘC** phải đi qua mạch cách ly **Optocoupler**.

### Danh sách linh kiện cần chuẩn bị thêm (Tổng chi phí khoảng 80.000 – 150.000 VNĐ)

| STT | Tên linh kiện | Số lượng | Mục đích sử dụng |
| :-: | :--- | :-: | :--- |
| 1 | **Module cách ly Optocoupler PC817 (loại 4 kênh)** *hoặc* **IC Opto tốc độ cao 6N137** | 1 mạch (4 kênh) *hoặc* 2–3 con 6N137 | Cách ly hoàn toàn điện áp 24V phía PLC/Cảm biến và chuyển thành tín hiệu sạch 3.3V đưa vào FPGA. *(Dùng module PC817 4 kênh hàn sẵn có bán đại trà ở tiệm linh kiện điện tử chỉ ~25k, rất dễ đấu dây; dùng cho đo trigger và ngõ ra Y là dư sức. Nếu muốn đo thêm xung Encoder tần số cao > 20kHz mới cần 6N137).* |
| 2 | **Điện trở $2.2\,\text{k}\Omega$ (0.5W)** và **$4.7\,\text{k}\Omega$ (0.25W)** | Mỗi loại 5 con | Dùng kéo lên/hạn dòng nếu bạn tự cắm breadboard với Opto rời hoặc đấu cảm biến NPN (nếu dùng module 4 kênh sẵn thường đã có trở trên mạch — cần xem thông số điện trở đầu vào của module). |
| 3 | **Nguồn DC 12V – 2A (hoặc Adaptor 12V)** | 1 bộ | Cấp vào giắc trắng 4 chân trên bo `EBAZ4205` (nếu bo mở rộng không tự nuôi qua Type-C). |
| 4 | **Dây cắm test Breadboard (Đực-Cái, Cái-Cái 20cm)** + **1 Breadboard nhỏ** | 1 bộ | Nối chân GPIO trên bo `EBAZEXT-V2` sang mạch cách ly Opto gọn gàng, không chạm chập. |
| 5 | **Đồng hồ vạn năng (VOM)** | 1 cái | Bắt buộc dùng để đo kiểm tra nguồn 12V / 5V / 3.3V và cực tính trước khi cắm dây vào FPGA! |

---

## PHẦN 3: SƠ ĐỒ ĐẤU DÂY CHI TIẾT BÊN NGOÀI

Hệ thống đo **Hardware Diagnostic & Jitter Analyzer** sẽ giám sát song song **3 điểm đo vàng** trên dây chuyền của bạn:

1. **Kênh 1 (Tín hiệu Vật lý - `CH1_SENSOR`):** Cảm biến quang **`OPTEX FA FASTUS Z3D-100N`** đặt ngay tại vị trí vạch chiếu của camera tương ứng với **`TRIGGER_LINE_V = 480.0` px**. Báo chính xác khoảnh khắc mép trước vỉ thuốc **thực sự** đi tới vạch 480px (độ trễ cảm biến $\le 0.5\text{ ms}$).
2. **Kênh 2 (Tín hiệu Phản ứng Phần mềm / PLC - `CH2_PLC_CMD`):** Đấu song song trích xuất từ ngõ ra **`Y0`** (van hút chân không khi robot tới điểm gắp) hoặc **1 ngõ ra dự phòng trên module `QY42P` (ví dụ `Y4`)** được kích khi PLC nhận xung `M510..M514` từ Python.
   - *Mẹo cực hay không cần sửa PLC Ladder:* Nếu đo khoảng thời gian từ lúc vỉ đi qua cảm biến quang (`CH1`) đến lúc van hút `Y0` thực sự đóng (`CH2`) trên **từng vỉ NG**, bạn sẽ đo được **tổng thời gian bay thực tế + Jitter toàn hệ thống (End-to-End Latency)**!
   - *Nếu muốn tách riêng đo Jitter của riêng Windows + YOLO + MC Protocol:* Bạn chỉ cần thêm đúng 1 câu lệnh ngắn trong Ladder (ví dụ `LD M511 -> OUT Y4` hoặc `LD M510 -> OUT Y4` xung 50ms) để chốt đúng khoảnh khắc Python báo sang PLC!
3. **Kênh 3 (Tín hiệu Chu kỳ Băng tải - `CH3_CONVEYOR_RUN`):** Đấu song song vào **`Y13`** (đèn/rơ-le báo băng tải đang chạy `M505`) để FPGA chỉ đếm thời gian khi máy đang trong trạng thái AUTO RUN.

### Sơ đồ khối đấu dây tổng thể (Cách ly 100% giữa Tủ Điện 24V và FPGA 3.3V)

```text
+-------------------------------------------------------------------+
|                   PHÍA TỦ ĐIỆN & BĂNG TẢI (24V DC)                |
|                                                                   |
|  1. Cảm biến quang OPTEX Z3D-100N (NPN)                           |
|     - Dây Nâu (Brown)  ---> +24V DC (Nguồn tủ điện)               |
|     - Dây Xanh (Blue)  ---> 0V (GND tủ điện)                      |
|     - Dây Đen (Black)  ---> Chân IN(-) Opto Kênh 1                |
|                             [Chân IN(+) Opto Kênh 1 <--- +24V]    |
|                                                                   |
|  2. Ngõ ra PLC Mitsubishi QY42P (Y0 hoặc Y4 - dạng Sink NPN)      |
|     - Chân +24V tủ     ---> Chân IN(+) Opto Kênh 2                |
|     - Chân Y0 (hoặc Y4)---> Chân IN(-) Opto Kênh 2                |
|     (Đấu song song với dây hiện có, KHÔNG tháo dây máy chính)     |
|                                                                   |
|  3. Ngõ ra báo AUTO RUN (Y13 trên QY42P)                          |
|     - Chân +24V tủ     ---> Chân IN(+) Opto Kênh 3                |
|     - Chân Y13         ---> Chân IN(-) Opto Kênh 3                |
+-------------------------------------------------------------------+
                                 ||
                 CÁCH LY QUANG HOÀN TOÀN (OPTO PC817)
              (Không nối chung Mass 0V của 24V sang FPGA!)
                                 ||
+-------------------------------------------------------------------+
|                   PHÍA BO FPGA EBAZEXT-V2 (3.3V)                  |
|                                                                   |
|  - Chân 3V3 trên EBAZEXT-V2 ---> Cấp nguồn VCC (3.3V) cho vế ra   |
|                                  của mạch Opto (hoặc qua trở 2.2k)|
|  - Chân GND trên EBAZEXT-V2 ---> Chân GND vế ra của mạch Opto     |
|                                                                   |
|  - Ngõ ra Opto Kênh 1 ---> Chân R18 (Header J3 trên EBAZEXT-V2)   |
|  - Ngõ ra Opto Kênh 2 ---> Chân R19 (Header J3 trên EBAZEXT-V2)   |
|  - Ngõ ra Opto Kênh 3 ---> Chân P20 (Header J3 trên EBAZEXT-V2)   |
|                                                                   |
|  - Cổng USB Type-C trên EBAZEXT-V2 ---> Nối thẳng vào PC (COM)    |
|  - Cáp JTAG DLC10 trên EBAZ4205    ---> Nối thẳng vào PC (Vivado) |
+-------------------------------------------------------------------+
```

### Hướng dẫn chi tiết cách đấu mạch Opto Kênh 1 (Cảm biến `OPTEX Z3D-100N`)
Cảm biến `Z3D-100N` là loại **ngõ ra NPN (Open Collector kéo xuống 0V khi có vật)**:
- Khi **không có vỉ thuốc**: Dây Đen (Black) thả nổi $\to$ Không có dòng qua LED trong Opto $\to$ Transistor ngõ ra Opto tắt $\to$ Chân `R18` trên FPGA được kéo lên mức **3.3V (Mức 1)**.
- Khi **có vỉ thuốc đi qua vạch cảm biến**: Dây Đen kéo xuống `0V` $\to$ Dòng điện đi từ `+24V` $\to$ qua trở hạn dòng $2.2\,\text{k}\Omega$ $\to$ qua LED trong Opto (chân 1 $\to$ 2) $\to$ về dây Đen $\to$ `0V`. Đèn Opto sáng $\to$ Transistor bên vế 3.3V dẫn $\to$ Chân `R18` bị kéo xuống **`0V` (Mức 0 - sườn xuống Falling Edge)**.
- *Trong code Verilog:* Chỉ cần bắt sườn xuống (`falling_edge`) ở chân `R18` (kèm bộ lọc chống dội phần cứng `debounce` ~100 $\mu\text{s}$) là bắt chính xác khoảnh khắc vỉ đi qua!

### Lưu ý khi dùng Module Opto PC817 bán sẵn (loại 4 kênh):
- Nếu bạn mua **Module cách ly Opto PC817 4 kênh loại có sẵn LED báo**:
  * **Phía đầu vào (Input 24V):** Module thường ghi rõ `IN1+ / IN1-` (hoặc `V+ / IN1`). Bạn đấu `+24V` vào chân dương, dây tín hiệu NPN (`Black` cảm biến hoặc chân `Y0/Y4/Y13` PLC) vào chân âm kích mức thấp. *Lưu ý đọc kỹ thông số trở trên module*: Nếu module thiết kế cho 12V–24V (có sẵn trở $2.2\text{k} - 3\text{k}\Omega$) thì đấu thẳng 24V; nếu module loại 3.3V/5V (trở $470\Omega - 1\text{k}\Omega$) thì **bắt buộc nối tiếp thêm 1 điện trở $2.2\,\text{k}\Omega$ 0.5W** ở đầu vào 24V để không bị cháy LED bên trong PC817!
  * **Phía đầu ra (Output 3.3V):** Cấp chân `3V3` và `GND` từ header J3 của bo `EBAZEXT-V2` vào chân `VCC` và `GND` của phía Output trên module. Nối chân `OUT1` $\to$ `R18`, `OUT2` $\to$ `R19`, `OUT3` $\to$ `P20`.
  * **Dùng VOM kiểm tra nguội trước khi cắm vào FPGA:** Chưa nối dây vào FPGA vội! Hãy thử đưa tay qua cảm biến quang và đo điện áp tại chân `OUT1` (so với `GND` bên vế 3.3V): khi không có vật phải là **`3.3V`** (hoặc `~3.2V`), khi đưa tay qua phải tụt xuống **`~0.1V`**. Đạt đúng mức 3.3V / 0V này mới được phép cắm vào chân `R18` của FPGA!

### Hướng dẫn cấp nguồn an toàn cho cụm `EBAZ4205 + EBAZEXT-V2`
1. **Tháo rời hoặc kiểm tra trước khi cắm nguồn 12V:**
   - Nhìn kỹ đầu giắc trắng 4 chân (`DATA1..3` nằm bên dưới, đầu giắc trắng 4 chân nằm ở góc). Trên bo `EBAZ4205` có in chữ **`12V`** (2 chân dưới/trong) và **`GND`** (2 chân trên/ngoài).
   - Dùng đồng hồ VOM đo thang điện áp DC nguồn adaptor 12V bên ngoài **trước khi cắm**, xác định đúng dây `+12V` và `GND`.
   - **Kiểm tra cách cấp nguồn của `EBAZEXT-V2`:** Cắm thử riêng sợi cáp USB Type-C từ máy tính vào cổng Type-C trên `EBAZEXT-V2`. Quan sát các đèn LED nguồn trên bo `EBAZ4205` (gần các cuộn cảm nguồn DC-DC):
     * Nếu thấy đèn nguồn bo `EBAZ4205` sáng và đo tại chân `3V3` trên Header J3 đạt **3.3V**: Nghĩa là bo mở rộng đã tự lấy nguồn 5V từ cổng Type-C chuyển xuống nuôi cả bo chính `EBAZ4205` — **không cần cấp thêm 12V nữa!** (Tránh cấp song song 2 nguồn dễ xung đột áp).
     * Nếu chỉ có chip USB-UART sáng đèn còn bo chính `EBAZ4205` tắt tối thui (áp chân `3V3` = 0V): Lúc này mới cấp nguồn **12V DC** đúng cực vào đầu giắc trắng 4 chân trên `EBAZ4205`.

---

## PHẦN 4: BẢNG KẾ HOẠCH TUẦN TỰ CHI TIẾT (TỪ CON SỐ 0 ĐẾN NGHIỆM THU)

Bạn đi tuần tự từng bước, hoàn thành chắc chắn bước trước mới sang bước sau:

### GIAI ĐOẠN 1: CÀI ĐẶT PHẦN MỀM & KHÁM SỨC KHỎE BO FPGA (Ngày 1 – 2)
- [ ] **Bước 1.1 — Tải & Cài đặt AMD/Xilinx Vivado:**
  * Tải bản **Vivado ML Standard Edition (phiên bản 2022.2 hoặc 2023.2)** từ trang chủ AMD/Xilinx (bản Standard miễn phí, hỗ trợ đầy đủ chip `XC7Z010` và có sẵn Vitis/SDK).
  * Trong lúc cài đặt (chọn cấu phần): Tick chọn **`Zynq-7000`** (bỏ chọn Ultrascale+, Versal cho nhẹ ổ cứng — còn khoảng 35–45 GB) và nhớ tick **`Install Cable Drivers`**.
- [ ] **Bước 1.2 — Kiểm tra nhận mạch nạp `DLC10` & Chip `XC7Z010`:**
  * Cấp nguồn đúng cách cho cụm `EBAZ4205 + EBAZEXT-V2`.
  * Cắm dây xanh USB của hộp **`Xilinx Platform Cable USB II (DLC10)`** vào máy tính. Kiểm tra đèn `STATUS` trên hộp trắng sáng **Xanh lá**.
  * Mở Vivado $\to$ vào **Hardware Manager** $\to$ **Open Target** $\to$ **Auto Connect**.
  * **Kết quả đạt yêu cầu:** Vivado hiện lên cây thiết bị gồm **`arm_dap_0`** và **`xc7z010_1`**. (Nếu chưa thấy hoặc báo lỗi driver, kiểm tra lại Device Manager xem có `Xilinx USB Cable` không và đảm bảo dây JTAG 14 chân không cắm lệch chân).

---

### GIAI ĐOẠN 2: BÀI TẬP LÀM QUEN CƠ BẢN — NHÁY LED & BẮT NÚT NHẤN (Ngày 3)
*Mục tiêu: Hiểu quy trình tạo Project $\to$ Block Design xuất Clock 100MHz từ Zynq PS $\to$ Viết code Verilog $\to$ Gán chân `.xdc` $\to$ Chạy thực tế trên bo.*

- [ ] **Bước 2.1 — Tạo Project chuẩn cho `XC7Z010CLG400-1`:**
  * Trong Vivado tạo New Project $\to$ RTL Project $\to$ Chọn đúng part chip: **`xc7z010clg400-1`** (đọc từ lưng chip trong ảnh: `XC7Z010-1CLG400`).
- [ ] **Bước 2.2 — Tạo Block Design cấp xung nhịp 100MHz (`FCLK_CLK0`):**
  * Tạo Block Design $\to$ Thêm IP **`ZYNQ7 Processing System`** $\to$ Run Block Automation $\to$ Double click vào khối Zynq, vào mục *Clock Configuration* $\to$ *PL Fabric Clocks* bật **`FCLK_CLK0 = 100 MHz`**.
  * Đưa chân `FCLK_CLK0` làm port đầu ra cấp cho mạch Verilog của bạn.
  * *(Lưu ý kỹ thuật nhỏ: Với Zynq, để `FCLK_CLK0` phát ra ổn định sau khi cấp nguồn hoặc nạp qua JTAG, bạn có thể xuất `Bitstream + XSA` sang Vitis chạy 1 hàm `main()` rỗng 5 dòng khởi tạo PS `init_platform()`, hoặc dùng chế độ nạp cấu hình JTAG kèm file khởi tạo `ps7_init.tcl` tự động trong Vivado Hardware Manager!)*
- [ ] **Bước 2.3 — Viết module Verilog nháy LED (`blink_test.v`):**
  * Khai báo bộ đếm 27-bit đếm xung `100 MHz` $\to$ mỗi 0.5 giây đảo trạng thái LED `D2 (T19)`.
  * Nối nút nhấn `SW1 (U19)` điều khiển trực tiếp LED `D3 (V20)`.
  * Viết file ràng buộc chân **`ebaz4205.xdc`**:
    ```tcl
    set_property -dict { PACKAGE_PIN T19 IOSTANDARD LVCMOS33 } [get_ports led_d2]
    set_property -dict { PACKAGE_PIN V20 IOSTANDARD LVCMOS33 } [get_ports led_d3]
    set_property -dict { PACKAGE_PIN U19 IOSTANDARD LVCMOS33 } [get_ports btn_sw1]
    set_property -dict { PACKAGE_PIN P19 IOSTANDARD LVCMOS33 } [get_ports btn_sw2]
    ```
- [ ] **Bước 2.4 — Generate Bitstream & Nạp thử:**
  * Bấm *Generate Bitstream* $\to$ Nạp xuống bo $\to$ Thấy đèn `D2` chớp nhịp 1Hz đều đặn, bấm `SW1` thấy `D3` sáng/tắt ngay lập tức $\to$ **Hoàn thành bước làm chủ phần cứng!**

---

### GIAI ĐOẠN 3: TRUYỀN DỮ LIỆU UART TỪ FPGA LÊN MÁY TÍNH (Ngày 4 – 5)
*Mục tiêu: Mở đường truyền thông từ chip FPGA qua cổng USB Type-C (`TXD = J20`) lên Python trên Windows.*

- [ ] **Bước 3.1 — Viết module `uart_tx.v` (Baudrate 115200 bps, 8N1):**
  * Với clock `100 MHz`, chu kỳ chia bit = $100,000,000 / 115,200 = 868$ xung clock cho mỗi bit UART.
  * Gán chân **`J20`** (`IOSTANDARD LVCMOS33`) cho cổng `uart_tx_pin` trong file `.xdc` (không cần dùng `K19` nếu chỉ truyền 1 chiều lên PC).
- [ ] **Bước 3.2 — Test truyền chuỗi lên máy tính:**
  * Mở **Device Manager** trên Windows xem cổng USB Type-C nhận là `COMx` (thường dùng chip CH340 hoặc CP2102 tùy lô bo `EBAZEXT-V2`; nếu chưa thấy cổng COM thì cài thêm driver CH340/CP2102).
  * Mở phần mềm Serial Terminal (PuTTY, Tera Term hoặc script Python `pyserial`) ở tốc độ `115200`.
  * Khi bấm nút `SW1` trên bo, trên màn hình máy tính lập tức hiện đúng dữ liệu gửi từ FPGA $\to$ **Thông suốt đường truyền dữ liệu tốc độ cao!**

---

### GIAI ĐOẠN 4: ĐẤU NỐI CÁCH LY & LẬP TRÌNH BỘ ĐO JITTER PHẦN CỨNG (Ngày 6 – 9)
*Mục tiêu: Lắp cảm biến quang + Opto cách ly + viết lõi đo lường 10ns trong FPGA + tích hợp ILA Logic Analyzer.*

- [ ] **Bước 4.1 — Lắp đặt & Test nguội mạch Opto (theo Phần 3):**
  * Gá cảm biến `OPTEX Z3D-100N` ở bên hông băng tải, điều chỉnh chiết áp độ nhạy sao cho khi có vỉ thuốc đi qua vạch `480px` của camera thì đèn chỉ thị trên cảm biến sáng ổn định.
  * Đấu dây Opto theo sơ đồ Phần 3, **dùng VOM đo kiểm tra kỹ mức `3.3V / 0V`** ở đầu ra Opto trước khi cắm vào chân `R18`, `R19`, `P20` của `EBAZEXT-V2`.
  * Gán thêm chân vào `.xdc`:
    ```tcl
    set_property -dict { PACKAGE_PIN R18 IOSTANDARD LVCMOS33 PULLUP true } [get_ports ch1_sensor_in]
    set_property -dict { PACKAGE_PIN R19 IOSTANDARD LVCMOS33 PULLUP true } [get_ports ch2_plc_cmd_in]
    set_property -dict { PACKAGE_PIN P20 IOSTANDARD LVCMOS33 PULLUP true } [get_ports ch3_run_in]
    ```
- [ ] **Bước 4.2 — Thiết kế lõi `jitter_analyzer.v` bên trong FPGA:**
  * **Khối chống nhiễu & đồng bộ 2 tầng Flip-Flop (2-FF Synchronizer + Debounce):** Lọc bỏ gai nhiễu cơ khí/điện từ (< 100 $\mu\text{s}$).
  * **Khối Đồng hồ đo thời gian 32-bit (100 MHz):** Đếm từng nhịp `10 ns` (tối đa đo được hơn 42 giây liên tục không bị tràn số).
  * **Logic State Machine đo lường cho từng vỉ thuốc:**
    1. Khi thấy `ch3_run_in == 0` (tức máy đang chạy AUTO RUN):
    2. Bắt **sườn xuống** của `ch1_sensor_in` (vỉ thuốc thực sự chạm vạch quang) $\to$ Ghi lại mốc thời gian $T_1 = 0$, bắt đầu đếm `counter_us` (tính theo $\mu\text{s}$ hoặc ticks 10ns) và tăng biến `blister_seq_id`.
    3. Bắt **sườn xuống** của `ch2_plc_cmd_in` (lệnh PLC phản ứng cho vỉ đó) $\to$ Chốt ngay giá trị độ trễ $\Delta T = T_2 - T_1$.
    4. Đóng gói khung dữ liệu chuẩn 8 byte (Header `0xAA 0x55`, `Seq_ID`, `Delta_T_us` 32-bit, Checksum) và đẩy qua module `uart_tx` gửi ngay lên PC!
    5. Nếu vỉ Đạt (OK) đi thẳng không kích lệnh gắp (quá timeout 2.5 giây không thấy xung `ch2`), FPGA tự đánh dấu vỉ đó là `PASS_THROUGH` và sẵn sàng đón vỉ tiếp theo.
- [ ] **Bước 4.3 — Gắn lõi Vivado ILA (Integrated Logic Analyzer):**
  * Trong Block Design hoặc RTL, thêm IP **`ILA (Integrated Logic Analyzer)`** vào các tín hiệu `ch1_sensor_in`, `ch2_plc_cmd_in`, và `delta_t_reg`.
  * Khi dây chuyền chạy thật, bạn bấm nút *Trigger* trên Vivado ILA: **máy tính sẽ chụp được đồ thị xung điện thực tế ở độ phân giải nanosecond**, thấy rõ khoảng cách thời gian giữa vỉ qua cảm biến và lúc PLC/Python phản hồi!

---

### GIAI ĐOẠN 5: THU THẬP SỐ LIỆU THỰC NGHIỆM & VẼ BIỂU ĐỒ CHO LUẬN VĂN (Ngày 10 – 12)
*Mục tiêu: Tạo ra bộ dữ liệu chứng cứ khoa học đắt giá đưa vào Chương Thực nghiệm của ĐATN.*

- [ ] **Bước 5.1 — Viết script Python độc lập (`scripts/fpga_jitter_logger.py`):**
  * Đọc cổng COM từ cổng USB Type-C của `EBAZEXT-V2` (không đụng chạm gì tới daemon chính `run_flypick_auto_daemon.py`).
  * Tự động lưu thành file `.csv` gồm: `Thoi_gian`, `STT_Vi`, `Toc_do_bang_tai_mm_min`, `Do_tre_phan_cung_ms`, `Sai_so_quy_doi_mm`.
- [ ] **Bước 5.2 — Chạy thực nghiệm ở nhiều dải tốc độ trên HMI:**
  * Chạy thử nghiệm ở các tốc độ trong code của bạn: `500`, `1000`, `1500`, `2000`, `2500 mm/min` (mỗi mức cho chạy 20–30 vỉ).
  * Thu thập bảng thống kê:
    - Độ trễ trung bình ($\mu$), Độ lệch chuẩn ($\sigma$), Max / Min Jitter (ms).
    - Sai số quãng đường tương ứng trên băng tải ($\Delta S = v \times \Delta t_{\text{jitter}}$ tính bằng `mm`).
- [ ] **Bước 5.3 — Xuất biểu đồ & hình ảnh đưa vào báo cáo ĐATN:**
  * Dùng Python `matplotlib` vẽ **Biểu đồ phân bố độ trễ (Histogram / Boxplot)** theo từng mức tốc độ băng tải.
  * Xuất **ảnh chụp dạng sóng thực tế từ Vivado ILA** (chứng minh hệ thống đo phần cứng FPGA hoạt động ở tần số 100 MHz).
  * Ghi phần phân tích so sánh: Chỉ ra rõ tại sao ở tốc độ thấp sai số Jitter nhỏ, còn ở tốc độ `2500 mm/min` sai số Jitter của Windows/Camera Free-run lên tới vài mm $\to$ Chứng minh sự cần thiết của thuật toán *Online Adaptive Tuning* hiện có và đề xuất hướng nâng cấp lên *Hardware Trigger FPGA* ở tương lai!

---

## PHẦN 5: TÓM TẮT QUY TẮC THAO TÁC AN TOÀN KHI LÀM VIỆC

1. **Khi test code FPGA:** Luôn test trước bằng 2 nút nhấn `SW1/SW2` và đèn LED `D2/D3` trên bàn làm việc trước khi cắm dây Opto vào tủ điện.
2. **Không cắm/rút dây JTAG hoặc dây GPIO khi bo đang có điện** (luôn ngắt nguồn 12V/Type-C trước khi cắm rút dây).
3. **Tuyệt đối giữ nguyên khối PLC + Python chính:** Trong suốt quá trình làm FPGA này, bạn chỉ đấu dây song song thụ động ở các tiếp điểm phụ/Opto, hoàn toàn không thay đổi logic điều khiển băng tải hay robot đang chạy ổn.
4. **Cần trợ giúp ở bước nào:** Khi bạn thực hiện đến bước nào (ví dụ lúc cài Vivado, lúc tạo Block Design Zynq `FCLK_CLK0 = 100 MHz`, lúc viết code Verilog `uart_tx.v` hay `jitter_analyzer.v`), bạn chỉ cần mở lại đúng file kế hoạch này và gọi tôi hỗ trợ viết từng đoạn code / kiểm tra từng chân một!
