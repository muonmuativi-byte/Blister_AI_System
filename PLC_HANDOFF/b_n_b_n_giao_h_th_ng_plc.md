# BẢN BÀN GIAO HỆ THỐNG & CHƯƠNG TRÌNH PLC (GX WORKS2)

## 1. Cấu hình phần cứng & Thông số PLC (PLC Parameters)
* **Dòng PLC CPU:** Mitsubishi MELSEC-Q `Q04UDEH` / `QNUDECPU`, lập trình trên phần mềm **GX Works2** (chương trình chính: `MAIN` dạng Scan).
* **Cài đặt Timer:** Low-Speed Timer = `100 ms`, High-Speed Timer = `10.00 ms`.
* **Cấu hình I/O (I/O Assignment):**
  * **Slot 0:** Module Output `QY42P` (64 points) – Địa chỉ: `Y00` đến `Y3F` (Start XY: `0000`).
  * **Slot 1:** Module Input `QX42` (64 points) – Địa chỉ: `X40` đến `X7F` (Start XY: `0040`).
  * **Slot 2:** Module định vị 4 trục `QD75MH4` (Intelligent 32 points) – Địa chỉ: `X80` đến `X9F` và `Y80` đến `Y9F` (Start XY: `0080`, truy xuất Buffer Memory qua địa chỉ đầu `U8`).
* **Cấu hình Ethernet tích hợp (Built-in Ethernet Port):**
  * **IP PLC:** `192.168.0.10`, Subnet Mask: `255.255.255.0`, Default Router: `192.168.0.20`.
  * **Định dạng truyền thông:** Binary Code, cho phép Online Change.
  * **Open Setting (Kết nối số 2):** Giao thức `UDP` – `MC Protocol` tại cổng Host Station Port `5040` (`1380H`) dùng để giao tiếp với PC chạy Camera AI.

---

## 2. Bảng dữ liệu định vị trên QD75MH4 (Positioning Data)
Hệ thống gồm 3 trục cánh tay (Trục 1: X, Trục 2: Y, Trục 3: Z chạy nội suy tuyến tính 3 trục `15h: ABS line 3`) và 1 trục băng tải (Trục 4 chạy điều khiển tốc độ `04h: FWD V1`):

| Data No. | Chức năng (Comment) | Control System | Trục 1 (X) | Trục 2 (Y) | Trục 3 (Z) | Trục 4 (Băng tải) | Tốc độ (Command Speed) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **No. 1** | `ERROR_RESET` | `01h: ABS line 1` | `0.0 um` | `0.0 um` | `0.0 um` | `0.0 um` | Trục 1: `3000`, Trục 2,3,4: `2000 mm/min` (Ghi đè từ `D40`, `D34`, `D36`, `D38`) |
| **No. 2** | `ABS_X` / `Y` / `Z` | `01h: ABS line 1` | `0.0 um` | `0.0 um` | `0.0 um` | *(Trống)* | Trục 1: `3000`, Trục 2: `2000`, Trục 3: `999 mm/min` (Tọa độ ghi đè từ `D34`, `D36`, `D38`) |
| **No. 3** | Chạy băng tải | `04h: FWD V1` | *(Trống)* | *(Trống)* | *(Trống)* | `0.0 um` | Trục 4: `2000.00 mm/min` (Ghi đè từ `D58` vào `U8\G20024`) |
| **No. 4** | `ALL GO HOME` | `15h: ABS line 3` | `0.0 um` | `0.0 um` | `0.0 um` | *(Trống)* | `3000.00 mm/min` |
| **No. 5** | `gap` (Vị trí gắp) | `15h: ABS line 3` | `18000.0 um` | `70000.0 um` | `20000.0 um` | *(Trống)* | `3000.00 mm/min` |
| **No. 6** | `box 1` (Vật loại 2) | `15h: ABS line 3` | `130620.4 um` | `188888.0 um` | `15000.0 um` | *(Trống)* | `3000.00 mm/min` |
| **No. 7** | `box 2` (Vật loại 3) | `15h: ABS line 3` | `66666.6 um` | `188888.0 um` | `15000.0 um` | *(Trống)* | `3000.00 mm/min` |
| **No. 8** | `box 3` (Vật loại 4) | `15h: ABS line 3` | `2500.0 um` | `188888.0 um` | `15000.0 um` | *(Trống)* | `3000.00 mm/min` |

---

## 3. Giao thức Camera AI ↔ PLC (`BLISTER_AI_V1_6_DEVICE_AUDIT_TEMPLATE.csv`)

### a. Vùng nhớ PC (Camera AI) ghi xuống PLC (`D1000` – `D1063`)
* **`D1000`:** Magic word = `0xB116` (`HB116`).
* **`D1001`:** Protocol version = `2` (`K2`).
* **`D1002`:** TEST mode = `1`.
* **`D1003`:** Source (`1` = SIMULATED_TEST; `2` = AI reserved/rejected).
* **`D1004` – `D1005`:** `sequence` (uint32 LOW/HIGH).
* **`D1006` – `D1007`:** `PLC epoch` (uint32 LOW/HIGH).
* **`D1008` – `D1009`:** `lease` (uint32 LOW/HIGH).
* **`D1010`:** Kết quả phân loại vật (`quality`):
  * `0` = UNKNOWN (Chưa có vật / chưa xác định)
  * `1` = **OK (Vật loại 1)** $\rightarrow$ Băng tải chạy đi qua, không gắp.
  * `2` = **MISSING (Vật loại 2)** $\rightarrow$ Đưa vào **Box 1 (Data No. 6)**.
  * `3` = **BROKEN (Vật loại 3)** $\rightarrow$ Đưa vào **Box 2 (Data No. 7)**.
  * `4` = **WRONG_MODEL (Vật loại 4)** $\rightarrow$ Đưa vào **Box 3 (Data No. 8)**.
* **`D1011` – `D1015`:** `quality validity` (`D1011`), `reason` (`D1012`), `encoder validity` (`D1013`), `encoder signed32` (`D1014`–`D1015`).
* **`D1016` – `D1039`:** `session UUID` (`D1016`–`D1023`), `generation UUID` (`D1024`–`D1031`), `object UUID` (`D1032`–`D1039`).
* **`D1040` – `D1049`:** `host handoff ns` (`D1040`–`D1043`), `sequence copy` (`D1044`–`D1045`), `pocket_ok` (`D1046`), `pocket_empty` (`D1047`), `pocket_wrong` (`D1048`), `validity flags` (`D1049`).
* **`D1050` – `D1057`:** Tọa độ 32-bit (0.001 mm/raw): `BOARD X` (`D1050`–`D1051`), `BOARD Y` (`D1052`–`D1053`), `MACHINE X` (`D1054`–`D1055`), `MACHINE Y` (`D1056`–`D1057`).
* **`D1058` – `D1062`:** `calibration status` (`D1058`), `time-sync status` (`D1059`), `RESERVED` (`D1060`), `CRC32 payload` (`D1061`–`D1062`).
* **`D1063`:** Cờ `COMMIT = (uint32 sequence % 65535) + 1` (`0` = không hợp lệ; `<> 0` = báo hiệu PC đã ghi xong gói dữ liệu).

### b. Vùng nhớ PLC phản hồi lên PC (`D1100` – `D1115`)
* **`D1100`:** Magic word = `0xB116` (`HB116`).
* **`D1101`:** Protocol version = `2` (`K2`).
* **`D1102`:** `READY` (`1` = Auto đang bật/sẵn sàng, `0` = tắt).
* **`D1103`:** `status/error enum` (`0` = OK).
* **`D1104` – `D1105`:** `PLC epoch` (uint32 LOW/HIGH).
* **`D1106` – `D1107`:** `lease` (uint32 LOW/HIGH).
* **`D1108` – `D1109`:** `ACK sequence` (uint32 LOW/HIGH – copy từ `D1004`–`D1005`).
* **`D1110` – `D1111`:** `ACK payload CRC32` (uint32 LOW/HIGH – copy từ `D1061`–`D1062`).
* **`D1112` – `D1113`:** `accepted TEST count` (uint32 LOW/HIGH – bộ đếm gói tin đã xử lý).
* **`D1114` – `D1115`:** `ACK CRC32` (uint32 LOW/HIGH).

---

## 4. Tóm tắt chương trình nền hiện có (Step 0 đến Step 450)

1. **Khởi tạo & Giám sát (`SM403` - Step 0 đến Step 78):**
   * Bật `Y80` (PLC READY).
   * Ghi tốc độ `D40` vào Data No. 1 của 4 trục (`U8\G2004`, `U8\G8004`, `U8\G14004`, `U8\G20004`) và tốc độ băng tải `D58` vào Data No. 3 Trục 4 (`U8\G20024`).
   * Ghi tọa độ `D34` (X), `D36` (Y), `D38` (Z) vào Data No. 1 (`U8\G2006`, `U8\G8006`, `U8\G14006`) và Data No. 2 (`U8\G2016`, `U8\G8016`, `U8\G14016`).
   * Đọc trạng thái trục (`Md.26`) lưu vào `D500` (Trục 1), `D501` (Trục 2), `D502` (Trục 3), `D533` (Trục 4).
   * Đọc mã lỗi trục (`Md.23`) lưu vào `D510` (Trục 1), `D511` (Trục 2), `D512` (Trục 3).
2. **Các bit điều khiển Manual & Định vị sẵn có (Step 107 đến Step 450):**
   * **`M1`:** Về gốc (Machine OPR `K9001`) cho Trục 1 (`D42`/`M42`), Trục 2 (`D46`/`M46`), Trục 3 (`D62`/`M62`).
   * **`M2` / `M3`:** `SET Y81` / `RST Y81` (Bật/Tắt Servo ON toàn bộ trục, báo trạng thái ra `M18`).
   * **`M4`:** Reset lỗi cả 4 trục (`MOV K1` vào `U8\G1502`, `G1602`, `G1702`, `G1802`).
   * **`M5`/`M6` (Trục 1), `M7`/`M8` (Trục 2), `M9`/`M10` (Trục 3):** Chạy JOG thuận/nghịch (`Y88` đến `Y8D`) với tốc độ `D40`.
   * **`M20`/`M21` (Trục 4):** Chạy JOG thuận/nghịch băng tải (`Y8E`, `Y8F`) với tốc độ `D58`.
   * **`M11`, `M12`, `M13`:** Chạy riêng từng trục 1, 2, 3 theo **Data No. 2** (`K2`).
   * **`M14`:** Chạy băng tải Trục 4 theo **Data No. 3** (`MOV K3 D88`, `ZP.PSTRT4 U8 D86 M86`).
   * **`M15`:** Dừng băng tải Trục 4 (`OUT Y87`, báo trạng thái ra `M19`).
   * **`M16`:** Chạy nội suy 3 trục về vị trí gốc chờ **Data No. 4 (`ALL GO HOME`)** (`MOV K4 D94`, `ZP.PSTRT1 U8 D92 M92`).
   * **`M17`:** Chạy nội suy 3 trục đến vị trí gắp **Data No. 5 (`gap`)** (`MOV K5 D98`, `ZP.PSTRT1 U8 D96 M96`).
   * **`M22`:** Chạy nội suy 3 trục đến **Box 1 – Data No. 6** (`MOV K6 D102`, `ZP.PSTRT1 U8 D100 M100`).
   * **`M23`:** Chạy nội suy 3 trục đến **Box 2 – Data No. 7** (`MOV K7 D106`, `ZP.PSTRT1 U8 D104 M104`).
   * **`M24`:** Chạy nội suy 3 trục đến **Box 3 – Data No. 8** (`MOV K8 D110`, `ZP.PSTRT1 U8 D108 M108`).
   * **`M25`:** Chạy Block Start `K7000` tại Point 1 cho Trục 1 (`D112`/`M112`, tự reset `M25` khi `M112` ON).
   * **Cờ báo bận (BUSY):** `X8C` (Trục 1), `X8D` (Trục 2), `X8E` (Trục 3), `X8F` (Trục 4).

---

## 5. Phần chương trình Auto đã viết thêm (Từ Step 451 trở đi)

### a. Danh sách thiết bị cấp mới cho chu trình Auto
* **`M26`:** Nút kích **Auto ON** (chạy 1 chu trình phân loại).
* **`M27`:** Nút kích **Auto OFF** (dừng và xóa toàn bộ cờ bước Auto).
* **`D200`:** Thanh ghi lưu loại vật đọc từ `D1010` (`1` = Vật loại 1, `2` = Vật loại 2, `3` = Vật loại 3, `4` = Vật loại 4).
* **`M200`:** Cờ duy trì trạng thái đang trong chu trình Auto.
* **`M201` – `M206`:** Cờ bước tuần tự điều khiển chu trình.
* **`T0`:** Timer chờ vật loại 1 đi qua hết băng tải (`K30` = 3.0 giây).

### b. Sơ đồ Ladder (Từ Step 451)
```text
// =========================================================================
// BẬC 1: BẬT / TẮT CHẾ ĐỘ AUTO (M26: AUTO ON, M27: AUTO OFF)
// =========================================================================
|   M26      M27                                                           |
|--| ^ |----| / |------------------------------------+---[SET   M200     ]-|
|                                                    +---[SET   Y81      ]-| (Bật Servo toàn trục)
|                                                    +---[RST   M26      ]-|
|                                                                          |
|   M27                                                                    |
|--|   |---------------------------------------------+---[RST   M200     ]-|
|                                                    +---[BKRST M201 K10 ]-| (Xóa M201..M210)
|                                                    +---[RST   M14      ]-|
|                                                    +---[RST   M16      ]-|
|                                                    +---[RST   M17      ]-|
|                                                    +---[RST   M22      ]-|
|                                                    +---[RST   M23      ]-|
|                                                    +---[RST   M24      ]-|
|                                                    +---[MOV   K0  D200 ]-|
|                                                    +---[SET   M15      ]-| (Kích Y87 dừng băng tải)
|                                                    +---[RST   M27      ]-|

|   M15      X8F      M27                                                  |
|--|   |----| / |----| / |-------------------------------[RST   M15      ]-|


// =========================================================================
// BẬC 2: GIAO THỨC PHẢN HỒI CAMERA AI (PLC -> PC: D1100..D1115)
// =========================================================================
|  SM400                                                                   |
|--|   |---------------------------------------------+---[MOV  HB116 D1100]| (Magic 0xB116)
|                                                    +---[MOV  K2    D1101]| (Protocol ver 2)
|                                                    +---[MOV  K0    D1103]| (Status = 0 OK)
|                                                    +---[DMOV D1006 D1104]| (Echo Epoch)
|                                                    +---[DMOV D1008 D1106]| (Echo Lease)
|                                                                          |
|  M200                                                                    |
|--|   |-------------------------------------------------[MOV  K1    D1102]| (Auto READY = 1)
|                                                                          |
|  M200                                                                    |
|--| / |-------------------------------------------------[MOV  K0    D1102]| (Auto READY = 0)


// =========================================================================
// BẬC 3: ĐỌC DỮ LIỆU VẬT TỪ CAMERA (D1010) LƯU VÀO BIẾN D200
// =========================================================================
|  M200   M201   X8C   [= D1000 HB116] [<> D1063 K0] [>= D1010 K1] [<= D1010 K4]
|--| |----|/|----|/|---------| |-------------| |-----------| |-----------| |--+
|                                                                             |
|                                                    +---[MOV  D1010 D200 ]---| (Lưu loại vật vào D200)
|                                                    +---[DMOV D1004 D1108]---| (ACK Sequence)
|                                                    +---[DMOV D1061 D1110]---| (ACK Payload CRC)
|                                                    +---[DINC D1112      ]---| (Tăng bộ đếm gói tin)
|                                                    +---[MOV  K0    D1063]---| (Xóa cờ Commit sau khi đọc)
|                                                    +---[SET  M201       ]---| (Bắt đầu xử lý vật)


// =========================================================================
// BẬC 4: NHÁNH 1 - NẾU LÀ VẬT LOẠI 1 (D200 = 1: OK) -> BĂNG TẢI ĐI QUA, KHÔNG GẮP
// =========================================================================
|  M200   M201   M202   [= D200 K1]                                        |
|--| |----| |----|/|--------| |----------------------+---[RST  M15        ]|
|                                                    +---[SET  M14        ]| (Chạy băng tải trục 4)
|                                                    +---[SET  M202       ]|
|                                                                          |
|  M86                                                                     |
|--| |---------------------------------------------------[RST  M14        ]|
|                                                                          |
|  M200   M202   [= D200 K1]                                               |
|--| |----| |--------| |---------------------------------(T0   K30        )|
|                                                                          |
|   T0                                                                     |
|--| |-----------------------------------------------+---[SET  M15        ]| (Dừng băng tải Y87)
|                                                    +---[SET  M206       ]| (Sang bước kết thúc chu trình)


// =========================================================================
// BẬC 5: NHÁNH 2, 3, 4 - NẾU LÀ VẬT LOẠI 2, 3, 4 (D200 = 2, 3, 4)
// Bước 5.1: Chạy 3 trục đến tọa độ Gắp (Data No. 5 - M17)
// =========================================================================
|  M200   M201   M202   [>= D200 K2]   [<= D200 K4]   X8C                  |
|--| |----| |----|/|---------| |------------| |-------|/|---+---[SET M17  ]| (Gọi Data No. 5 - gap)
|                                                           +---[SET M202 ]|
|                                                                          |
|  M96                                                                     |
|--| |-----------------------------------------------+---[RST  M17        ]|
|                                                    +---[SET  M203       ]|

// Bước 5.2: Sau khi đến vị trí Gắp xong (X8C OFF), phân nhánh đi tới Box 1, 2, 3
|  M200   M203   M204   M17    X8C    [= D200 K2]                          |
|--| |----| |----|/|----|/|----|/|--------| |--------+---[SET  M22        ]| (Vật loại 2 -> Box 1: Data No.6)
|                                                    +---[SET  M204       ]|
|                                                                          |
|  M200   M203   M204   M17    X8C    [= D200 K3]                          |
|--| |----| |----|/|----|/|----|/|--------| |--------+---[SET  M23        ]| (Vật loại 3 -> Box 2: Data No.7)
|                                                    +---[SET  M204       ]|
|                                                                          |
|  M200   M203   M204   M17    X8C    [= D200 K4]                          |
|--| |----| |----|/|----|/|----|/|--------| |--------+---[SET  M24        ]| (Vật loại 4 -> Box 3: Data No.8)
|                                                    +---[SET  M204       ]|

|  M100                                                                    |
|--| |-----------------------------------------------+---[RST  M22        ]|
|                                                    +---[SET  M205       ]|
|  M104                                                                    |
|--| |-----------------------------------------------+---[RST  M23        ]|
|                                                    +---[SET  M205       ]|
|  M108                                                                    |
|--| |-----------------------------------------------+---[RST  M24        ]|
|                                                    +---[SET  M205       ]|

// Bước 5.3: Sau khi đã đến Box 1/2/3 xong (X8C OFF), quay về HOME (Data No. 4 - M16)
|  M200   M205   M22    M23    M24    X8C                                  |
|--| |----| |----|/|----|/|----|/|----|/|------------+---[RST  M205       ]|
|                                                    +---[SET  M16        ]| (Về Home: Data No. 4)
|                                                                          |
|  M92                                                                     |
|--| |-----------------------------------------------+---[RST  M16        ]|
|                                                    +---[SET  M206       ]|


// =========================================================================
// BẬC 6: HOÀN TẤT 1 CHU TRÌNH AUTO -> TỰ ĐỘNG DỪNG KẾT THÚC 1 CHU TRÌNH
// =========================================================================
|  M200   M206   M16    X8C    X8F                                         |
|--| |----| |----|/|----|/|----|/|-------------------+---[BKRST M200 K10  ]| (Xóa M200..M209)
|                                                    +---[MOV   K0   D200 ]| (Xóa biến lưu vật D200)

|--------------------------------------------------------[END             ]|
```

### c. Mã lệnh Instruction List (nối tiếp sau Step 450)
```text
// --- Bật / Tắt Auto ---
LDP M26
ANI M27
SET M200
SET Y81
RST M26

LD M27
RST M200
BKRST M201 K10
RST M14
RST M16
RST M17
RST M22
RST M23
RST M24
MOV K0 D200
SET M15
RST M27

LD M15
ANI X8F
ANI M27
RST M15

// --- Khởi tạo thanh ghi phản hồi Protocol Camera (D1100..D1115) ---
LD SM400
MOV HB116 D1100
MOV K2 D1101
MOV K0 D1103
DMOV D1006 D1104
DMOV D1008 D1106

LD M200
MOV K1 D1102
LDI M200
MOV K0 D1102

// --- Đọc Camera lưu vào biến D200 ---
LD M200
ANI M201
ANI X8C
AND= D1000 HB116
AND<> D1063 K0
AND>= D1010 K1
AND<= D1010 K4
MOV D1010 D200
DMOV D1004 D1108
DMOV D1061 D1110
DINC D1112
MOV K0 D1063
SET M201

// --- Vật loại 1 (D200 = K1): Băng tải chạy đi qua không gắp ---
LD M200
AND M201
ANI M202
AND= D200 K1
RST M15
SET M14
SET M202

LD M86
RST M14

LD M200
AND M202
AND= D200 K1
OUT T0 K30

LD T0
SET M15
SET M206

// --- Vật loại 2, 3, 4 (D200 = K2..K4): Đến vị trí Gắp (Data No. 5) ---
LD M200
AND M201
ANI M202
AND>= D200 K2
AND<= D200 K4
ANI X8C
SET M17
SET M202

LD M96
RST M17
SET M203

// --- Từ vị trí Gắp phân loại vào Box 1 (No.6), Box 2 (No.7), Box 3 (No.8) ---
LD M200
AND M203
ANI M204
ANI M17
ANI X8C
MPS
AND= D200 K2
SET M22
SET M204
MRD
AND= D200 K3
SET M23
SET M204
MPP
AND= D200 K4
SET M24
SET M204

LD M100
RST M22
SET M205

LD M104
RST M23
SET M205

LD M108
RST M24
SET M205

// --- Sau khi đến Box xong, quay về Home (Data No. 4) ---
LD M200
AND M205
ANI M22
ANI M23
ANI M24
ANI X8C
RST M205
SET M16

LD M92
RST M16
SET M206

// --- Kết thúc 1 chu trình ---
LD M200
AND M206
ANI M16
ANI X8C
ANI X8F
BKRST M200 K10
MOV K0 D200

END
```