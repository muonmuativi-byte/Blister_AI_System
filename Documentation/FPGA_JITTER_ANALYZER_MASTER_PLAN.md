# KẾ HOẠCH TỔNG THỂ & HƯỚNG DẪN TỪ A-Z: TÍCH HỢP FPGA (`EBAZ4205 + EBAZEXT-V2`)
## PHIÊN BẢN 2.0: BỘ ĐO ĐA KÊNH SONG SONG & XUẤT MÀN HÌNH GIÁM SÁT HDMI PHẦN CỨNG (0% ĐỤNG HỆ THỐNG CHÍNH)

> **Mục tiêu cốt lõi:** Giải quyết trọn vẹn bài toán *"Tại sao phải dùng FPGA mà không dùng ESP32/STM32?"*.  
> FPGA sẽ thực hiện **song song 2 nhiệm vụ phần cứng thời gian thực**:
> 1. **Thu thập & Giám sát đa kênh độ phân giải 10ns:** Đếm sản lượng độc lập, phát hiện kẹt phôi (Jam) / trùng vỉ (Overlap), đo độ trễ phần cứng (Jitter) & tốc độ băng tải.
> 2. **Tổng hợp & Xuất tín hiệu hình ảnh số HDMI 720p (tốc độ TMDS ~742.5 Mbps) trực tiếp từ phần cứng FPGA** lên màn hình giám sát Andon rời (không qua Windows, bật nguồn chạy ngay sau 1 giây).
>
> **Cam kết an toàn:** Toàn bộ hệ thống phân loại chính (**PLC Q04UDEH + QD75MH4 + Basler + YOLO + Fly-Pick + HMI + Web SCADA**) **giữ nguyên 100%**. Nếu rút bo FPGA ra, dây chuyền vẫn chạy AUTO bình thường.

---

## PHẦN 1: CẢM BIẾN QUANG CÓ DÙNG KHÔNG? VÀ KẾ HOẠCH NÀY KHÁC GÌ BẢN CŨ?

1. **Vẫn CẦN đấu cảm biến quang `OPTEX FA FASTUS Z3D-100N` (đã có trong kho thiết bị của bạn):**
   - **Lý do:** Để FPGA đứng ngoài quan sát độc lập được vỉ thuốc trên băng tải mà không can thiệp vào Camera Basler hay Python, nó cần một đôi mắt vật lý riêng. Cảm biến quang `Z3D-100N` (đáp ứng $\le 0.5\text{ ms}$) đặt tại vạch `480px` chính là tín hiệu gốc chuẩn xác nhất để FPGA phát hiện: *vỉ vừa tới, vỉ bị kẹt (che cảm biến quá lâu), 2 vỉ dính sát nhau (không có khe hở), và đếm số vỉ độc lập*.
2. **Điểm giống và khác so với bản Kế hoạch v1 (Jitter Analyzer thuần):**
   - **Phần giống nhau (Giữ nguyên 100%):** Toàn bộ phần chuẩn bị mạch nạp `DLC10`, cài Vivado, cách cấp nguồn an toàn, mạch cách ly Optocoupler 24V $\to$ 3.3V, và sơ đồ đấu dây cảm biến quang + trích xuất `Y0/Y13` từ tủ điện PLC **giữ nguyên hoàn toàn**.
   - **Phần nâng cấp lên "đúng chất FPGA" (Điểm mới đắt giá):**
     * Thay vì chỉ đo 1–2 xung rồi gửi chữ qua UART cho PC vẽ đồ thị (việc mà Trọng chê là *"ESP32 cũng làm được"*), lần này ta bổ sung **Mạch Phát Hiện Kẹt/Trùng Vỉ Song Song** và **Khối Xuất Hình Ảnh HDMI Phần Cứng (TMDS 742.5 Mbps)** trực tiếp trên bo `EBAZEXT-V2`.
     * Không vi điều khiển phổ thông nào (ESP32/Arduino/PLC) vừa lấy mẫu đa kênh 100 MHz, vừa xuất được màn hình HDMI HD thời gian thực bằng logic thuần như con `EBAZ4205` này.

---

## PHẦN 2: GIẢI PHẪU CHI TIẾT PHẦN CỨNG BẠN ĐANG CẦM TRÊN TAY

Đối chiếu trực tiếp từ 5 bức ảnh thực tế bạn đã gửi:

1. **Bo mạch chính `EBAZ4205` (Bo lớn phía trên):**
   - **Chip chính:** Xilinx Zynq-7000 SoC (`XC7Z010-1CLG400C`) gồm:
     * **PS (Processing System):** 2 nhân ARM Cortex-A9 (667 MHz), RAM DDR3, khe MicroSD, cổng Ethernet RJ45.
     * **PL (Programmable Logic):** Khối mạch số FPGA thực thụ (~28.000 Logic Cells).
   - **Lưu ý cực quan trọng về Clock:** Bo `EBAZ4205` của bạn **chưa hàn thạch anh rời cho phần PL** (chỉ có thạch anh `33.333 MHz` cho PS và `25.000 MHz` cho mạng). Vì vậy trong Vivado, bắt buộc phải cấu hình khối **ZYNQ7 Processing System** xuất xung nhịp **`FCLK_CLK0 = 100 MHz`** cấp nội bộ sang FPGA (không phải hàn thêm linh kiện).
2. **Bo mạch mở rộng `EBAZEXT-V2 (20220108)` (Bo nhỏ gắn phía dưới):**
   - **Các chân đã đọc chính xác trực tiếp từ chữ in trên ảnh bo của bạn:**
     * **LED báo:** `D2` = chân **`T19`**, `D3` = chân **`V20`**.
     * **Nút nhấn:** `SW1` = chân **`U19`**, `SW2` = chân **`P19`**.
     * **Cổng USB Type-C (UART):** `TXD` = **`J20`**, `RXD` = **`K19`**.
     * **Hàng rào chân GPIO 3.3V (Header J3 góc dưới trái):**
       `3V3`, `GND`, `J20`, `T20 (>Pull-up)`, **`R18`**, **`R19`**, **`P20`**, **`N20`**, `P18`, `N17`, `M18`, `M17`, `M20`, `M19`, `L17`, `L16`, `L20`, `L19`.
   - **Cổng HDMI OUT (`J1` góc dưới phải):** Có sẵn trên bo `EBAZEXT-V2`!
     * *Lưu ý quan trọng:* Chữ in tên chân FPGA nối ra cổng HDMI không in trên mặt trên của bo `EBAZEXT-V2`. Trước khi tới Giai đoạn 5 (xuất HDMI), bạn cần **hỏi lại Trọng (người cho bo) file `.xdc` / sơ đồ chân HDMI của bo `EBAZEXT-V2`**, hoặc chúng ta sẽ dùng đồng hồ VOM đo thông mạch 8 chân HDMI sang hàng chân `DATA1/DATA2` để xác định chính xác 100%.
3. **Mạch nạp `Xilinx Platform Cable USB II (Model DLC10)` (Hộp trắng):**
   - Dùng để nạp code xuống FPGA và chạy công cụ **Vivado ILA** (soi sóng tín hiệu thật bên trong chip).

---

## PHẦN 3: CHUẨN BỊ LINH KIỆN & ĐẤU DÂY AN TOÀN BÊN NGOÀI

> [!CAUTION]
> **CẢNH BÁO CHẾT CHIP — BẮT BUỘC ĐỌC TRƯỚC KHI ĐẤU DÂY:**
> Chân GPIO của bo `EBAZ4205 / EBAZEXT-V2` chỉ chịu tối đa **3.3V**.
> Tủ điện PLC Mitsubishi (`QY42P`) và cảm biến quang `OPTEX Z3D-100N` chạy điện áp **24V DC**.
> **TUYỆT ĐỐI KHÔNG** cắm thẳng bất kỳ sợi dây nào từ tủ điện 24V hoặc cảm biến quang vào bo FPGA! Mọi tín hiệu đi vào FPGA **bắt buộc phải qua mạch cách ly quang Optocoupler**.

### A. Danh sách đồ cần mua thêm (~100.000 – 180.000 VNĐ)
1. **Module cách ly Optocoupler PC817 loại 4 kênh (loại có sẵn LED báo trên mạch)** — 1 mạch (~25.000đ). *(Nếu muốn đo thêm xung Encoder trục 4 tần số hàng chục kHz sau này thì mua thêm 1–2 con IC Opto tốc độ cao **6N137**).*
2. **Điện trở $2.2\,\text{k}\Omega$ (0.5W)** — 5 con (để hạn dòng bảo vệ đầu vào Opto nếu mạch Opto là loại dùng cho 5V).
3. **Adaptor nguồn 12V – 2A DC** — 1 cái (phòng trường hợp bo mở rộng không cấp ngược nguồn cho bo chính qua cổng Type-C).
4. **Dây cắm test Breadboard (Đực–Cái và Cái–Cái 20cm)** — 1 bó.
5. **1 sợi cáp HDMI** (nối từ bo `EBAZEXT-V2` ra màn hình TV/LCD máy tính) + **1 sợi cáp USB Type-C truyền được dữ liệu** (nối từ bo `EBAZEXT-V2` vào máy tính).
6. **Đồng hồ vạn năng (VOM)** — 1 cái (để đo kiểm điện áp `3.3V / 0V` trước khi cắm vào chân FPGA).

### B. Sơ đồ đấu dây tổng thể (3 Kênh đầu vào cách ly + Xuất HDMI)

```text
+-----------------------------------------------------------------------+
|                   PHÍA TỦ ĐIỆN & BĂNG TẢI (24V DC)                    |
|                                                                       |
|  1. Cảm biến quang OPTEX FA FASTUS Z3D-100N (Loại NPN, đặt tại 480px) |
|     - Dây Nâu (Brown)  ---> Nguồn +24V DC (Tủ điện)                   |
|     - Dây Xanh (Blue)  ---> Nguồn 0V DC (GND Tủ điện)                 |
|     - Dây Đen (Black)  ---> Chân IN1(-) của Module Opto               |
|                             [Chân IN1(+) <--- +24V (qua trở 2.2k nếu  |
|                              module là loại 5V)]                      |
|                                                                       |
|  2. Ngõ ra Van hút Chân không PLC (Chân Y0 trên QY42P - dạng NPN)     |
|     - Nguồn +24V Tủ    ---> Chân IN2(+) của Module Opto               |
|     - Chân Y0 trên PLC ---> Chân IN2(-) của Module Opto               |
|     (Đấu kẹp song song với dây hiện có, KHÔNG tháo dây máy chính)     |
|                                                                       |
|  3. Ngõ ra Báo máy đang chạy AUTO (Chân Y13 trên QY42P - dạng NPN)    |
|     - Nguồn +24V Tủ    ---> Chân IN3(+) của Module Opto               |
|     - Chân Y13 trên PLC---> Chân IN3(-) của Module Opto               |
+-----------------------------------------------------------------------+
                                   ||
                 CÁCH LY QUANG HOÀN TOÀN (OPTO PC817)
              (Không nối chung dây GND của 24V sang FPGA!)
                                   ||
+-----------------------------------------------------------------------+
|               PHÍA BO FPGA EBAZ4205 + EBAZEXT-V2 (3.3V)               |
|                                                                       |
|  - Chân 3V3 (Header J3) ---> Cấp vào chân VCC vế Output của Opto      |
|  - Chân GND (Header J3) ---> Cấp vào chân GND vế Output của Opto      |
|                                                                       |
|  - Output Kênh 1 (Opto) ---> Chân R18 (Header J3 - Cảm biến quang)    |
|  - Output Kênh 2 (Opto) ---> Chân R19 (Header J3 - Tín hiệu Y0 PLC)   |
|  - Output Kênh 3 (Opto) ---> Chân P20 (Header J3 - Trạng thái Y13)    |
|                                                                       |
|  - Cổng Type-C (EBAZEXT-V2) ---> Cáp Type-C vào PC (Gỡ lỗi UART)      |
|  - Cổng HDMI J1 (EBAZEXT-V2)---> Cáp HDMI ra màn hình phụ 720p        |
|  - Dây cầu vồng JTAG         ---> Mạch nạp DLC10 vào cổng USB PC      |
+-----------------------------------------------------------------------+
```

### C. Quy trình kiểm tra an toàn trước khi cấp điện (Làm đúng 100%)
1. **Kiểm tra nguồn cấp cho bo FPGA (Chưa cắm dây Opto vào FPGA):**
   - Cắm cáp USB Type-C từ PC vào cổng Type-C trên bo `EBAZEXT-V2`.
   - Quan sát trên bo chính `EBAZ4205`:
     * Nếu đèn LED nguồn trên bo `EBAZ4205` sáng và dùng VOM đo giữa chân `3V3` và `GND` trên Header J3 thấy đúng **`3.3V`**: Nghĩa là bo đã lấy nguồn đủ qua Type-C $\to$ **KHÔNG cắm thêm nguồn 12V nữa**.
     * Nếu bo `EBAZ4205` không sáng đèn và chân `3V3 = 0V`: Rút cáp, lấy Adaptor **12V DC** đo VOM xác định đúng cực dương/âm rồi mới cắm vào đầu giắc trắng 4 chân trên `EBAZ4205` (2 chân phía ngoài/góc ghi `GND`, 2 chân phía trong ghi `12V` — đối chiếu lại chữ in trên bo cho thật chắc chắn trước khi cắm).
2. **Test nguội mạch Opto bằng VOM (Bắt buộc):**
   - Đấu cảm biến quang + PLC vào phía 24V của Opto, cấp 3.3V và GND cho phía Output Opto (tạm thời **chưa cắm** dây Output `OUT1, OUT2, OUT3` vào các chân `R18, R19, P20` của FPGA!).
   - Bật nguồn tủ điện và dùng VOM đo điện áp giữa chân `OUT1` với `GND` bên vế 3.3V:
     * Không có vỉ trước cảm biến $\to$ VOM phải chỉ **`~3.3V`**.
     * Đưa vỉ thuốc che cảm biến quang $\to$ đèn trên cảm biến sáng, đèn trên module Opto sáng, VOM tụt xuống **`~0.0V – 0.2V`**.
   - Nếu VOM vọt lên quá 3.5V (chứng tỏ đấu nhầm dây 24V sang vế Output!) $\to$ dừng lại sửa ngay. Chỉ khi đo chuẩn **`3.3V / 0V`** mới tắt nguồn và cắm 3 dây `OUT1, OUT2, OUT3` vào `R18, R19, P20`.

---

## PHẦN 4: LỘ TRÌNH THỰC HÀNH TỪNG GIAI ĐOẠN (TỪ LÚC TẢI PHẦN MỀM ĐẾN KHI CHẠY XONG)

---

### GIAI ĐOẠN 0: TẢI VÀ CÀI ĐẶT PHẦN MỀM LẬP TRÌNH FPGA (Ngày 1)

Người mới hay tải nhầm bản nặng 100GB hoặc thiếu driver mạch nạp. Hãy làm đúng từng bước sau:

1. **Tải AMD/Xilinx Vivado (Bản miễn phí Standard Edition):**
   - Vào trang chủ tải phần mềm của AMD Xilinx (tìm từ khóa `Vivado ML Download`), đăng ký 1 tài khoản miễn phí.
   - Chọn tải bản **Vivado 2022.2** hoặc **2023.2** (chọn file cài đặt web **Unified Installer for Windows** ~300 MB để tùy chọn tải đúng phần mình cần cho nhẹ).
2. **Các tùy chọn phải tick khi cài đặt Vivado:**
   - Màn hình chọn Product: Chọn **Vivado** $\to$ chọn bản **Vivado ML Standard** (miễn phí, không cần crack hay mua license).
   - Màn hình chọn Thiết bị (Devices) — **BỎ TICK hết** các dòng đắt tiền như Versal, UltraScale+, Kintex, Artix... **CHỈ GIỮ LẠI duy nhất mục `SoCs` $\to$ `Zynq-7000`**! *(Giúp bộ cài từ 100 GB rút gọn xuống chỉ còn ~25–35 GB)*.
   - Màn hình cuối cùng: **BẮT BUỘC TICK vào `Install Cable Drivers`** (đây là driver cho hộp nạp `DLC10` màu trắng của bạn).
3. **Kiểm tra nhận mạch nạp `DLC10` và sống/chết bo `EBAZ4205`:**
   - Bật nguồn bo `EBAZ4205 + EBAZEXT-V2`.
   - Cắm hộp nạp trắng `DLC10` vào cổng USB máy tính (kiểm tra đèn `STATUS` trên hộp trắng chuyển sang **Xanh lá**).
   - Mở **Vivado** $\to$ ở góc dưới màn hình chào chọn **Open Hardware Manager** $\to$ bấm **Open Target** $\to$ **Auto Connect**.
   - **Thành công:** Cửa sổ bên trái hiện ra **`arm_dap_0`** và **`xc7z010_1`**.

---

### GIAI ĐOẠN 1: BÀI TẬP ĐẦU TIÊN — NHÁY ĐÈN LED & BẤM NÚT TRÊN BO (Ngày 2 – 3)

*Mục tiêu: Làm quen quy trình viết mạch số trên Vivado, cấu hình xung nhịp `100 MHz` từ Zynq PS, và nạp thành công xuống bo thật.*

1. **Tạo Project mới:**
   - Mở Vivado $\to$ *Create Project* $\to$ Đặt tên `ebaz_blister_monitor` $\to$ Chọn *RTL Project* $\to$ Tick *Do not specify sources at this time*.
   - Bước *Default Part*: Gõ vào ô tìm kiếm **`xc7z010clg400-1`** và chọn đúng mã này (đây chính là mã in trên lưng con chip vuông màu đen của bạn).
2. **Tạo Block Design để lấy Clock 100 MHz:**
   - Bên thanh trái chọn **Create Block Design** $\to$ Bấm dấu `+` tìm và thêm **`ZYNQ7 Processing System`**.
   - Bấm dòng chữ xanh **Run Block Automation** hiện ở đầu cửa sổ $\to$ OK.
   - Double-click vào khối Zynq $\to$ Vào mục **Clock Configuration** $\to$ Mở rộng **PL Fabric Clocks** $\to$ Tick chọn **`FCLK_CLK0`** và nhập **`100`** (MHz) $\to$ OK.
   - Chuột phải vào chân `FCLK_CLK0` của khối Zynq $\to$ Chọn **Make External** (để đưa xung clock ra dùng cho code Verilog). Tương tự cho `FCLK_RESET0_N`.
   - Lưu ý quan trọng cho Zynq: Ở bước này, để Zynq tự bật clock `FCLK_CLK0` mà chưa cần cài Linux/Vitis phức tạp, bạn có thể xuất `Create HDL Wrapper`, hoặc mở **Vitis** tạo 1 chương trình rỗng `Hello World` chạy khởi tạo PS `init_platform()` rồi nạp. *(Đến bước này khi làm thực tế, gọi tôi chỉ từng click chuột để làm trong 5 phút!).*
3. **Viết file Verilog đầu tiên (`led_test.v`) + File chân (`ebaz4205.xdc`):**
   - Dùng `clk_100m` làm bộ đếm 27-bit để chớp tắt đèn LED `D2 (T19)` mỗi 0.5 giây; nối nút nhấn `SW1 (U19)` ra đèn LED `D3 (V20)`.
   - Khai báo đúng 4 chân đã đọc trên mạch:
     ```tcl
     set_property -dict { PACKAGE_PIN T19 IOSTANDARD LVCMOS33 } [get_ports led_d2]
     set_property -dict { PACKAGE_PIN V20 IOSTANDARD LVCMOS33 } [get_ports led_d3]
     set_property -dict { PACKAGE_PIN U19 IOSTANDARD LVCMOS33 } [get_ports btn_sw1]
     set_property -dict { PACKAGE_PIN P19 IOSTANDARD LVCMOS33 } [get_ports btn_sw2]
     ```
4. **Chạy *Generate Bitstream* và Nạp (`Program Device`):**
   - Đèn `D2` nhấp nháy đều 1Hz, bấm nút `SW1` đèn `D3` đổi trạng thái $\to$ **Chúc mừng, bạn đã chính thức làm chủ được phần cứng FPGA!**

---

### GIAI ĐOẠN 2: XÂY DỰNG LÕI ĐO LƯỜNG SONG SONG ĐA KÊNH TRONG FPGA (Ngày 4 – 7)

*Mục tiêu: Lập trình 3 khối chạy SONG SONG thực sự trong chip `XC7Z010` mà không cần bất kỳ vòng lặp tuần tự nào.*

Trong file Verilog chính `blister_parallel_monitor.v`, bạn tạo 3 khối phần cứng hoạt động đồng thời:

1. **Khối 1 — Bộ Lọc Chống Nhiễu & Bắt Sườn Đa Kênh (`debounce_sync.v`):**
   - Nhận song song 3 tín hiệu từ mạch Opto (`R18`: Cảm biến quang, `R19`: Ngõ ra `Y0` PLC, `P20`: Trạng thái chạy `Y13`).
   - Đồng bộ qua 2 tầng thanh ghi Flip-Flop để chống lỗi bất ổn định (Metastability) và lọc gai nhiễu dưới `100 us`.
2. **Khối 2 — Bộ Giám Sát Kẹt Phôi, Trùng Vỉ & Đếm Sản Lượng Độc Lập (`jam_overlap_detector.v`):**
   - Mỗi khi cảm biến quang `R18` bị che (xuống mức 0):
     * **Đếm thời gian che sáng ($T_{\text{cover}}$):** Nếu thời gian che vượt ngưỡng tối đa (ví dụ > 800 ms ở tốc độ hiện tại) $\to$ Bật cờ cảnh báo **`JAM_ALARM = 1`** (Kẹt vỉ trước cảm biến!).
     * **Đo khe hở giữa 2 vỉ ($T_{\text{gap}}$):** Khi vỉ trước vừa đi qua (lên mức 1) mà chưa tới ngưỡng tối thiểu (ví dụ < 50 ms) đã gặp vỉ tiếp theo $\to$ Bật cờ **`OVERLAP_ALARM = 1`** (2 vỉ dính sát nhau!).
     * **Bộ đếm `total_blisters_fpga`:** Tăng 1 cho mỗi vỉ hợp lệ đi qua, độc lập hoàn toàn để đối chiếu chéo với số đếm trên HMI/Web SCADA.
3. **Khối 3 — Bộ Đo Độ Trễ Hệ Thống 10ns (`latency_jitter_timer.v`) + Vivado ILA:**
   - Ngay sườn xuống của `R18` (vỉ tới vạch 480px) $\to$ Khởi động bộ đếm 32-bit ở `100 MHz` (mỗi nhịp = `10 ns`).
   - Ngay sườn xuống của `R19` (PLC đóng van hút `Y0` gắp vỉ lỗi) $\to$ Chốt thanh ghi `delta_t_reg`.
   - Gắn **IP Vivado ILA (Integrated Logic Analyzer)** vào 3 chân `R18, R19, P20` và `delta_t_reg`. Khi dây chuyền chạy thật, bạn chụp được đồ thị sóng Logic Analyzer thực tế đưa vào báo cáo ĐATN!
4. **Khối 4 — Giao tiếp UART (`TXD = J20`):**
   - Đẩy dữ liệu đo được lên PC (qua cáp Type-C sẵn có) ở tốc độ `115200 bps` để kiểm chứng số liệu trước khi vẽ lên HDMI.

---

### GIAI ĐOẠN 3: BƯỚC ĐỘT PHÁ "ĐÚNG CHẤT FPGA" — XUẤT MÀN HÌNH GIÁM SÁT HDMI PHẦN CỨNG (Ngày 8 – 12)

*Mục tiêu: Biến bo `EBAZ4205 + EBAZEXT-V2` thành một Bảng Giám Sát Andon Công Nghiệp cắm thẳng vào màn hình qua cổng HDMI `J1` — giải quyết triệt để lý do kỹ thuật tại sao phải dùng FPGA thay vì ESP32!*

1. **Xác minh sơ đồ chân HDMI của bo `EBAZEXT-V2`:**
   - Bo `EBAZEXT-V2` đưa 4 cặp tín hiệu vi sai HDMI (`TMDS_CLK+/-`, `TMDS_D0+/-`, `TMDS_D1+/-`, `TMDS_D2+/-`) ra qua các chân `DATA1/DATA2` của `EBAZ4205`.
   - *Hành động cần làm trước khi viết code HDMI:* Xin lại Trọng file cấu hình chân `.xdc` cũ của bo `EBAZEXT-V2` (hoặc dùng VOM đo thông mạch 8 chân trên ổ HDMI `J1` để ánh xạ chính xác vào `.xdc`).
2. **Cấu hình Clock HDMI bằng IP `Clocking Wizard (MMCM)` trong Vivado:**
   - Lấy đầu vào `100 MHz` từ Zynq PS, dùng khối MMCM phần cứng sinh ra song song 2 xung nhịp chuẩn HDMI 720p (1280×720 @ 60Hz):
     * **`clk_pixel = 74.25 MHz`** (xung nhịp quét từng điểm ảnh).
     * **`clk_serial = 371.25 MHz`** (xung nhịp 5x DDR để đẩy bit TMDS tốc độ **742.5 Mbps**).
3. **Ghép khối Xuất Hình Phần Cứng (3 thành phần Verilog):**
   - **Khối 1 (`hdmi_timing_gen.v`):** Quét bộ đếm ngang `H_COUNT (0..1649)` và dọc `V_COUNT (0..749)` tạo tín hiệu `HSYNC`, `VSYNC`, `Active_Video`, tọa độ `(x, y)` của điểm ảnh hiện tại.
   - **Khối 2 (`osd_renderer.v` — Bộ vẽ Giao diện Công nghiệp trực tiếp bằng logic):**
     * Không cần tốn RAM lớn hay Linux nặng nề! Dựa vào tọa độ `(x, y)` đang quét, mạch phần cứng tô màu nền tối công nghiệp, vẽ khung bảng, dùng bảng font ký tự `8x16` lưu sẵn trong Block RAM (BRAM) của FPGA để in thẳng lên màn hình HDMI các thông số sống:
       - Trạng thái băng tải: **`RUNNING`** (nền Xanh) / **`STOPPED`** (nền Xám) / **`JAM ERROR!`** (nền Đỏ nhấp nháy).
       - **`TOTAL COUNT`** (số vỉ đếm bằng cảm biến quang).
       - **`LAST LATENCY (ms)`** (thời gian trễ vỉ gần nhất).
       - **Biểu đồ thanh (Bar Graph) & Sóng xung thời gian thực** của 2 kênh `Sensor (R18)` và `PLC Y0 (R19)` chạy cuộn ngang màn hình như một chiếc máy hiện sóng Oscilloscope thực thụ!
   - **Khối 3 (`tmds_encoder.v` + `OBUFDS` + `OSERDESE2`):** Mã hóa màu RGB 24-bit thành chuẩn TMDS 10-bit/kênh và đẩy tốc độ cao ra 4 cặp chân vi sai cổng HDMI `J1`.

---

### GIAI ĐOẠN 4: TÍCH HỢP THỬ NGHIỆM TRÊN DÂY CHUYỀN & HOÀN THIỆN BÁO CÁO ĐATN (Ngày 13 – 14)

1. **Chạy thử nghiệm song song (Không ảnh hưởng máy chính):**
   - Bật hệ thống phân loại vỉ thuốc chính chạy chế độ AUTO (`500`, `1000`, `1500`, `2000`, `2500 mm/min`).
   - Cấp nguồn cho `EBAZ4205 + EBAZEXT-V2` cắm dây HDMI ra một màn hình phụ đặt cạnh tủ điện.
   - Quan sát thực tế: Màn hình HDMI của FPGA hiển thị tức thời từng vỉ thuốc chạy qua cảm biến, đếm khớp sản lượng, báo ngay lập tức nếu bạn cố tình giữ tay che cảm biến giả lập kẹt phôi, và vẽ đồ thị độ trễ từng vỉ.
2. **Chụp ảnh & Lưu dữ liệu cho Luận văn:**
   - Chụp ảnh thực tế màn hình **HDMI Andon FPGA** đang chạy cạnh tủ PLC & Web SCADA.
   - Xuất ảnh dạng sóng thật từ **Vivado ILA** (độ phân giải 10ns).
   - Lưu file log CSV từ UART qua Python (`matplotlib`) để lập bảng số liệu Jitter theo từng mức tốc độ.

---

## PHẦN 5: TƯ VẤN CÂU TRẢ LỜI MẪU KHI BẢO VỆ TRƯỚC HỘI ĐỒNG (VÀ KHI NÓI CHUYỆN VỚI TRỌNG)

Nếu giảng viên phản biện hoặc Trọng hỏi: *"Tại sao bài toán giám sát này em không dùng ESP32 mà lại dùng FPGA Zynq-7000?"*, bạn trả lời thẳng 3 ý kỹ thuật không thể bắt bẻ:

1. **"Tính song song & Độ chính xác thời gian thực tuyệt đối (Deterministic Timing):"** Khối phần cứng PL trong FPGA lấy mẫu đồng thời đa kênh (cảm biến quang tốc độ cao, trạng thái van PLC, trạng thái băng tải) ở xung nhịp 100 MHz (độ phân giải 10 ns) hoàn toàn độc lập với nhau, không có hiện tượng ngắt CPU hay trễ vòng lặp tuần tự như vi điều khiển.
2. **"Tổng hợp tín hiệu Video số HDMI tốc độ cao bằng phần cứng:"** FPGA vừa đo đạc đa kênh, vừa nội suy vẽ đồ họa (OSD + dạng sóng logic) và mã hóa đẩy trực tiếp ra chuẩn **TMDS HDMI 720p ở tốc độ bit 742.5 Mbps** trên các cặp vi sai song song — tác vụ mà vi điều khiển thông thường (ESP32/STM32) không đủ băng thông và tài nguyên phần cứng để tự thực hiện đồng thời.
3. **"Tách biệt an toàn khỏi hệ thống điều khiển chính:"** FPGA đóng vai trò thiết bị chẩn đoán và giám sát song song cách ly quang 100%, giúp bảo toàn tính ổn định của PLC Mitsubishi Q04UDEH trong dây chuyền sản xuất thực tế.

---

## BƯỚC HÀNH ĐỘNG NGAY HÔM NAY CHO NGƯỜI MỚI BẮT ĐẦU

1. **Hỏi xin bạn Trọng 1 thông tin duy nhất:** *"Cho tao xin cái file `.xdc` (hoặc sơ đồ chân HDMI) của bo mở rộng `EBAZEXT-V2` hồi trước mày dùng với con `EBAZ4205` này nhé!"* (Chỉ cần có file này, phần HDMI ở Giai đoạn 3 sẽ đi nhanh gấp 5 lần!).
2. **Tải sẵn bộ cài `Vivado ML Standard Edition (2022.2 hoặc 2023.2)`** (chỉ tick `Zynq-7000` + `Install Cable Drivers`).
3. **Mua sẵn 1 mạch Optocoupler `PC817` 4 kênh + ít dây test breadboard + mấy con trở $2.2\,\text{k}\Omega$.**

Khi nào bạn cài xong Vivado và cắm mạch nạp `DLC10` thấy hiện ra chip `xc7z010_1` (hoặc cần tôi viết sẵn bộ code Verilog từng giai đoạn cho bạn chép vào chạy), hãy báo tôi biết để tôi đồng hành cùng bạn ở từng giai đoạn!
