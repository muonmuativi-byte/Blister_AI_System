# HƯỚNG DẪN CHI TIẾT: CHƯƠNG TRÌNH LADDER AUTO TINH GỌN (GX WORKS2)

## 1. Tổng quan kiến trúc
Thay vì chương trình 5.456 step phức tạp do Codex sinh ra (chứa các hàm CRC-32, Lease lock, Epoch bootstrap gây lỗi `HOLD310`), chương trình mới được chuẩn hóa theo đúng chuẩn công nghiệp:
- **Tổng số step:** ~545 step (gọn hơn 90%).
- **Bảo toàn 100% logic Manual (Step 0 – 466):** Giữ nguyên toàn bộ phần JOG X/Y/Z/Trục 4, Set Home, Go Home, Chạy/Dừng Băng tải, Đọc encoder `U8\G1150` -> `D400`, và các vị trí Box 1, Box 2, Box 3 đã test thành công trên HMI.
- **Khối AUTO Sequencer tinh gọn (~100 step):** Sử dụng thanh ghi trạng thái `D200` theo chuẩn State Machine công nghiệp.

---

## 2. Bảng phân bổ địa chỉ I/O và Thanh ghi chuẩn

### A. Tín hiệu Điều khiển & Cờ báo (Bit M)
| Địa chỉ | Tên tín hiệu | Hướng | Mô tả |
|---|---|---|---|
| **M500** | AUTO START | Web SCADA / HMI -> PLC | Lệnh kích hoạt chạy tự động 1 nút nhấn |
| **M502** | AUTO STOP | Web SCADA / HMI -> PLC | Lệnh dừng tự động (Reset về IDLE, tắt hút ngay lập tức) |
| **M505** | AUTO RUNNING | PLC -> Web SCADA / HMI | Cờ báo hệ thống đang ở chế độ Tự động |
| **M510** | BLISTER DATA READY | PC (Vision) -> PLC | Xung báo đã có tọa độ vỉ thuốc mới sẵn sàng |
| **M501** | CYCLE DONE | PLC -> PC (Web SCADA) | Xung báo đã gắp - thả xong 1 chu trình |
| **M1200** | VACUUM ON (Manual) | HMI -> PLC | Lệnh bật hút chân không bằng tay |
| **M1201** | VACUUM OFF (Manual) | HMI -> PLC | Lệnh tắt hút chân không bằng tay |
| **M1210** | VACUUM COIL | Nội bộ PLC | Cuộn hút trung gian điều khiển van hút |
| **Y0** | VAN HÚT CHÂN KHÔNG | PLC -> Solenoid vật lý | Ngõ ra relay/transistor đóng ngắt van hút chân không |

### B. Vùng dữ liệu Tọa độ & Phân loại (Thanh ghi D)
| Địa chỉ | Kiểu dữ liệu | Tên | Mô tả |
|---|---|---|---|
| **D200** | INT (16-bit) | AUTO STATE | Trạng thái chu trình tự động (0, 10, 20, 30, 40, 50) |
| **D210 - D211** | DINT (32-bit) | TARGET X (PC) | Tọa độ gắp trục X (đã bù sai lệch encoder băng tải) |
| **D212 - D213** | DINT (32-bit) | TARGET Y (PC) | Tọa độ gắp trục Y |
| **D214 - D215** | DINT (32-bit) | TARGET Z (PC) | Tọa độ gắp trục Z (hạ xuống sát mặt vỉ) |
| **D216** | INT (16-bit) | DESTINATION BOX | Hộp đích: `1` = Box 1 (Đạt), `2` = Box 2 (Lỗi), `3` = Box 3 (Trống) |
| **D220 - D226** | Vùng đệm | ACTIVE TARGETS | Dữ liệu chốt an toàn trong PLC khi đang chạy gắp |
| **D250** | DINT | TOTAL SORTED | Tổng số vỉ thuốc đã phân loại |
| **D251** | DINT | COUNT BOX 1 (OK) | Số vỉ thuốc đạt chuẩn (Full) |
| **D252** | DINT | COUNT BOX 2 (NG) | Số vỉ thuốc lỗi (Partial/Wrong) |
| **D253** | DINT | COUNT BOX 3 (EMPTY)| Số vỉ thuốc rỗng (Empty) |
| **D400** | DINT | CONVEYOR ENCODER | Giá trị Encoder đọc liên tục từ module QD75 (`U8\G1150`) |

---

## 3. Hoạt động của State Machine (`D200`)
```mermaid
stateDiagram-v2
    [*] --> State0_IDLE: Khởi động / M502
    State0_IDLE --> State10_READY: M500 (AUTO START)
    State10_READY --> State20_PICK_MOVE: PC ghi D210-D216 & xung M510
    State20_PICK_MOVE --> State30_SUCTION: Trục XY tới vị trí vỉ thuốc
    State30_SUCTION --> State40_PLACE: Bật Y0, hút dính vỉ (T0=200ms), nâng Z
    State40_PLACE --> State50_DONE: Tới Box 1/2/3, ngắt Y0 (T1=200ms)
    State50_DONE --> State10_READY: Xung M501 (Báo PC), về Home, lặp lại
```

1. **`D200 = 0` (IDLE / STOP):** Hệ thống dừng, van hút `Y0` tắt. Nhấn `M500` -> chuyển sang `10`.
2. **`D200 = 10` (READY):** Bật cờ `M505` sẵn sàng. Băng tải chạy. Camera chụp vỉ thuốc, tính toán tọa độ bù encoder, ghi vào `D210..D216` rồi kích `M510`.
3. **`D200 = 20` (MOVING TO PICK):** PLC chốt tọa độ vào `D220..D226`, nạp tọa độ vào Point 5 của module QD75 (`U8\G2046`, `U8\G8046`), kích phát xung `ZP.PSTRT1 U8 D96 M96`. Khi tới nơi -> chuyển sang `30`.
4. **`D200 = 30` (SUCTION ON):** Hạ trục Z, bật van hút `SET M1210` -> `OUT Y0`. Timer `T0` (200ms) chờ áp suất chân không ổn định -> Nâng trục Z an toàn -> chuyển sang `40`.
5. **`D200 = 40` (MOVE TO BOX & DROP):** Dựa vào `D226`:
   - `D226 = 1`: Di chuyển đến Box 1 (`Point 6`).
   - `D226 = 2`: Di chuyển đến Box 2 (`Point 7`).
   - `D226 = 3`: Di chuyển đến Box 3 (`Point 8`).
   Khi đến miệng hộp: Ngắt van hút `RST M1210` -> `Y0` tắt, vỉ thuốc rơi vào hộp. Timer `T1` (200ms) đảm bảo rơi -> chuyển sang `50`.
6. **`D200 = 50` (CYCLE DONE):** Tăng biến đếm `D250`, phát xung `M501` báo cho PC SCADA hoàn thành 1 sản phẩm. Di chuyển trục về vị trí chờ (`Point 4`), tự động quay về `D200 = 10` để chờ vỉ tiếp theo.

---

## 4. Hướng dẫn nạp vào GX Works2 (3 bước)

1. Mở phần mềm **GX Works2**.
2. Trên thanh menu, chọn:
   **`Project` -> `Import from CSV/TXT File...`**
3. Chọn đường dẫn đến file:
   `D:\PLC\Final_AUTO_Integration\out\CLEAN_AUTO_MAIN.csv`
4. Chọn CPU: **Q04UDEH** (hoặc dòng Q-CPU bạn đang dùng).
5. Nhấn **OK** -> Chương trình sẽ tự động chuyển thành sơ đồ hình thang Ladder hoàn chỉnh!
6. Nhấn **F4 (Compile / Build)** -> Kiểm tra 0 Error.
7. Khi lên phòng lab, kết nối cáp USB hoặc Ethernet và tải vào PLC (**Online -> Write to PLC**).
