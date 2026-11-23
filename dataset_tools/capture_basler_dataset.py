"""
Công cụ chụp Dataset chuẩn Mono8 1280x960 cho hệ thống Blister AI System (YOLO26).
Độc lập hoàn toàn với tiến trình chạy máy; khóa đúng thông số camera của hệ thống thật:
  - Độ phân giải : 1280 x 960 (OffsetX = 5, OffsetY = 2)
  - Định dạng    : Mono8 (Thang xám 8-bit, chuyển GRAY2BGR 3 kênh xám đồng nhất)
  - Phơi sáng    : 10000.0 us (Có thể bấm phím E để chuyển nhanh 10000 us <-> 5000 us khi chạy 5000 mm/min)
  - Độ lợi (Gain): 300
Hỗ trợ chụp đơn (SPACE) và chụp liên tiếp tự động (Phím A) khi băng tải chạy 2000 - 5000 mm/min.
"""
from pathlib import Path
import time

import cv2
import numpy as np
from pypylon import pylon


# =========================================================
# CẤU HÌNH CHUẨN HỆ THỐNG BLISTER AI SYSTEM
# =========================================================

OUTPUT_DIR = Path(__file__).parent / "dataset" / "images"

# Serial camera Basler của hệ thống (nếu tìm thấy đúng serial sẽ ưu tiên chọn, nếu không sẽ lấy camera đầu tiên)
PREFERRED_SERIAL = "22452240"

TARGET_WIDTH = 1280
TARGET_HEIGHT = 960
TARGET_OFFSET_X = 5
TARGET_OFFSET_Y = 2
TARGET_PIXEL_FORMAT = "Mono8"
TARGET_EXPOSURE_US = 10000.0
TARGET_GAIN_RAW = 300

FILE_EXTENSION = ".png"

CAMERA_RETRY = 5
RETRY_DELAY = 1.0

WINDOW_NAME = "Basler Mono8 1280x960 Dataset Capture (YOLO26)"

# Thu nhỏ cửa sổ hiển thị để vừa màn hình laptop (Ảnh lưu ra file vẫn giữ nguyên 1280x960 gốc)
DISPLAY_SCALE = 0.75

# Khoảng cách thời gian giữa 2 lần chụp tự động khi bật chế độ Auto-Burst (Phím A)
AUTO_CAPTURE_INTERVAL_S = 0.15  # ~6.5 ảnh/giây khi vỉ chạy nhanh qua băng tải

# Các nhãn tiền tố file giúp phân loại nhanh trong lúc chụp
CATEGORY_PREFIXES = {
    ord("0"): ("Blister_Pack", "Chung (Tat ca)"),
    ord("1"): ("Blister_OK", "1: Vi Dat (10 OK)"),
    ord("2"): ("Blister_Missing", "2: Vi Thieu (Empty)"),
    ord("3"): ("Blister_Wrong", "3: Vi Sai Mau (Wrong)"),
    ord("4"): ("Blister_Broken", "4: Vi Vo/Be (Partial)"),
    ord("5"): ("Blister_Empty", "5: Vi Rong Hoan Toan"),
}


# =========================================================
# TÌM & CẤU HÌNH CAMERA CHUẨN MONO8 1280x960
# =========================================================

def find_camera_device(factory):
    for attempt in range(1, CAMERA_RETRY + 1):
        devices = factory.EnumerateDevices()
        if len(devices) > 0:
            for dev in devices:
                if dev.GetSerialNumber() == PREFERRED_SERIAL:
                    return dev, devices
            return devices[0], devices

        print(f"[Thử lại {attempt}/{CAMERA_RETRY}] Chưa tìm thấy camera Basler...")
        time.sleep(RETRY_DELAY)

    return None, []


def configure_camera_for_system(camera, exposure_us=TARGET_EXPOSURE_US):
    """
    Thiết lập thông số phần cứng camera khớp 100% với sequence.json của hệ thống chạy thật.
    """
    # Đưa Offset về 0 trước khi đổi Width/Height để tránh lỗi vượt khung cảm biến
    for attr, val in (("OffsetX", 0), ("OffsetY", 0)):
        try:
            getattr(camera, attr).SetValue(val)
        except Exception:
            pass

    settings_to_apply = [
        ("Width", TARGET_WIDTH),
        ("Height", TARGET_HEIGHT),
        ("OffsetX", TARGET_OFFSET_X),
        ("OffsetY", TARGET_OFFSET_Y),
        ("PixelFormat", TARGET_PIXEL_FORMAT),
        ("AcquisitionMode", "Continuous"),
        ("TriggerSelector", "FrameStart"),
        ("TriggerMode", "Off"),
        ("ExposureTimeAbs", float(exposure_us)),
        ("GainRaw", TARGET_GAIN_RAW),
    ]

    for name, expected in settings_to_apply:
        try:
            node = getattr(camera, name)
            if node.GetValue() != expected:
                node.SetValue(expected)
        except Exception as exc:
            print(f"[Cảnh báo] Không thể đặt {name}={expected}: {exc}")

    # Đọc lại thông số thực tế để xác nhận
    actual = {}
    for name, _ in settings_to_apply:
        try:
            actual[name] = getattr(camera, name).GetValue()
        except Exception:
            actual[name] = None

    print("---------------------------------------------------------")
    print("THÔNG SỐ CAMERA BASLER ĐÃ KHÓA CHUẨN HỆ THỐNG:")
    print(f"  - Kích thước : {actual.get('Width')} x {actual.get('Height')} (Offset: {actual.get('OffsetX')}, {actual.get('OffsetY')})")
    print(f"  - PixelFormat: {actual.get('PixelFormat')} (Chuẩn ảnh xám Mono8)")
    print(f"  - Exposure   : {actual.get('ExposureTimeAbs')} us")
    print(f"  - GainRaw    : {actual.get('GainRaw')}")
    print("---------------------------------------------------------")
    return actual


# =========================================================
# QUẢN LÝ SỐ THỨ TỰ FILE ẢNH
# =========================================================

def get_next_image_index(output_dir):
    existing_files = list(output_dir.glob(f"*{FILE_EXTENSION}"))
    largest_index = 0

    for file_path in existing_files:
        try:
            number_text = file_path.stem.split("_")[-1]
            number = int(number_text)
            largest_index = max(largest_index, number)
        except ValueError:
            continue

    return largest_index + 1


# =========================================================
# VẼ GIAO DIỆN HƯỚNG DẪN TRÊN MÀN HÌNH PREVIEW (KHÔNG LƯU VÀO ẢNH)
# =========================================================

def draw_information(
    frame,
    saved_count,
    category_counts,
    next_index,
    file_prefix,
    category_label,
    fps,
    auto_mode,
    exposure_us,
):
    h, w = frame.shape[:2]

    # Vẽ vạch Trigger tham chiếu ở giữa khung hình (Y = 480 px) để căn vỉ thuốc
    trigger_y = h // 2
    cv2.line(frame, (0, trigger_y), (w, trigger_y), (0, 140, 255), 1, cv2.LINE_AA)
    cv2.putText(
        frame,
        "TRIGGER LINE (Y=480px)",
        (w - 260, trigger_y - 8),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 140, 255),
        1,
    )

    # Hộp nền mờ góc trái giúp đọc chữ rõ trên nền ảnh xám
    overlay = frame.copy()
    cv2.rectangle(overlay, (10, 10), (620, 285), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

    status_color = (0, 0, 255) if auto_mode else (0, 255, 0)
    mode_text = "AUTO-BURST: ON (Dang chup lien tuc!)" if auto_mode else "MANUAL (Bam SPACE hoac A)"

    cv2.putText(frame, f"FPS: {fps:.1f} | MONO8 {w}x{h} | Exp: {int(exposure_us)} us", (22, 38),
                cv2.FONT_HERSHEY_SIMPLEX, 0.68, (0, 255, 255), 2)
    cv2.putText(frame, f"Che do: {mode_text}", (22, 68),
                cv2.FONT_HERSHEY_SIMPLEX, 0.68, status_color, 2)
    cv2.putText(frame, f"Loai dang chon: {category_label}", (22, 98),
                cv2.FONT_HERSHEY_SIMPLEX, 0.68, (255, 220, 0), 2)
    cv2.putText(frame, f"Da luu: {saved_count} anh | Tiep: {file_prefix}_{next_index:06d}{FILE_EXTENSION}", (22, 128),
                cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 255, 128), 2)

    # Thống kê số lượng từng loại đã chụp trong phiên
    stats_str = (
        f"OK:{category_counts['Blister_OK']} | "
        f"Thieu:{category_counts['Blister_Missing']} | "
        f"Sai:{category_counts['Blister_Wrong']} | "
        f"Vo:{category_counts['Blister_Broken']} | "
        f"Rong:{category_counts['Blister_Empty']} | "
        f"Chung:{category_counts['Blister_Pack']}"
    )
    cv2.putText(frame, stats_str, (22, 158),
                cv2.FONT_HERSHEY_SIMPLEX, 0.54, (220, 220, 220), 1)

    cv2.putText(frame, "[SPACE]: Chup 1 anh  |  [A]: Bat/Tat Chup Lien Tuc khi vi chay", (22, 192),
                cv2.FONT_HERSHEY_SIMPLEX, 0.56, (255, 255, 255), 1)
    cv2.putText(frame, "[Phim 1..5]: Chon loai (1:OK, 2:Thieu, 3:Sai, 4:Vo, 5:Rong, 0:Chung)", (22, 220),
                cv2.FONT_HERSHEY_SIMPLEX, 0.54, (200, 255, 200), 1)
    cv2.putText(frame, "[E]: Doi Exposure (10000 <-> 5000 us)  |  [ESC / Q]: Thoat", (22, 248),
                cv2.FONT_HERSHEY_SIMPLEX, 0.54, (200, 200, 255), 1)


# =========================================================
# CHƯƠNG TRÌNH CHÍNH
# =========================================================

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 65)
    print("CÔNG CỤ CHỤP DATASET BASLER CHUẨN MONO8 1280x960 (YOLO26)")
    print("=" * 65)
    print("Thư mục lưu ảnh:", OUTPUT_DIR.resolve())

    next_index = get_next_image_index(OUTPUT_DIR)
    saved_count = 0
    category_counts = {prefix: 0 for prefix, _ in CATEGORY_PREFIXES.values()}

    current_prefix, current_label = CATEGORY_PREFIXES[ord("0")]
    auto_mode = False
    last_auto_save_time = 0.0
    current_exposure_us = TARGET_EXPOSURE_US

    factory = pylon.TlFactory.GetInstance()
    target_device, all_devices = find_camera_device(factory)

    if target_device is None:
        raise RuntimeError(
            "Không tìm thấy camera Basler! Hãy kiểm tra dây cáp mạng GigE và tắt Pylon Viewer/Vision GUI trước."
        )

    print(f"Tìm thấy {len(all_devices)} camera:")
    for idx, dev in enumerate(all_devices):
        print(f"  [{idx}] {dev.GetModelName()} (Serial: {dev.GetSerialNumber()})")

    if not factory.IsDeviceAccessible(target_device, pylon.DeviceAccessMode_Control):
        raise RuntimeError(
            "Camera đang bị phần mềm khác (Pylon Viewer hoặc Vision Standalone) chiếm quyền! "
            "Hãy đóng các phần mềm đó trước khi chạy tool chụp ảnh."
        )

    camera = pylon.InstantCamera(factory.CreateDevice(target_device))
    # Không cho configurator mặc định tự ý đổi chế độ camera
    camera.RegisterConfiguration(None, pylon.RegistrationMode_ReplaceAll, pylon.Cleanup_None)

    camera.Open()
    print(f"Đã kết nối camera: {camera.GetDeviceInfo().GetModelName()} ({camera.GetDeviceInfo().GetSerialNumber()})")

    configure_camera_for_system(camera, exposure_us=current_exposure_us)

    camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)

    previous_time = time.perf_counter()

    try:
        while camera.IsGrabbing():
            grab_result = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)

            try:
                if not grab_result.GrabSucceeded():
                    print("Lỗi lấy ảnh:", grab_result.ErrorCode, grab_result.ErrorDescription)
                    continue

                # Lấy trực tiếp mảng Mono8 1280x960 từ cảm biến giống hệt standalone_session.py
                raw_mono = grab_result.Array.copy()

            finally:
                grab_result.Release()

            if raw_mono.ndim == 2:
                # Chuyển GRAY2BGR để tạo ảnh 3 kênh xám đồng nhất giống hệt luồng chạy thật
                frame_original = cv2.cvtColor(raw_mono, cv2.COLOR_GRAY2BGR)
            else:
                # Phòng trường hợp camera trả về 3 kênh, ép về chuẩn xám Mono8 -> BGR đồng nhất
                gray = cv2.cvtColor(raw_mono, cv2.COLOR_BGR2GRAY)
                frame_original = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

            if frame_original.shape[:2] != (TARGET_HEIGHT, TARGET_WIDTH):
                frame_original = cv2.resize(frame_original, (TARGET_WIDTH, TARGET_HEIGHT), interpolation=cv2.INTER_AREA)

            current_time = time.perf_counter()
            elapsed = current_time - previous_time
            previous_time = current_time
            fps = 1.0 / elapsed if elapsed > 0 else 0.0

            # Bản hiển thị có thông tin hướng dẫn, bản lưu đĩa (frame_original) sạch 100%
            frame_display = frame_original.copy()
            draw_information(
                frame_display,
                saved_count=saved_count,
                category_counts=category_counts,
                next_index=next_index,
                file_prefix=current_prefix,
                category_label=current_label,
                fps=fps,
                auto_mode=auto_mode,
                exposure_us=current_exposure_us,
            )

            if DISPLAY_SCALE != 1.0:
                frame_display = cv2.resize(
                    frame_display,
                    None,
                    fx=DISPLAY_SCALE,
                    fy=DISPLAY_SCALE,
                    interpolation=cv2.INTER_AREA,
                )

            cv2.imshow(WINDOW_NAME, frame_display)

            key = cv2.waitKey(1) & 0xFF
            should_save = False

            # Phím SPACE: chụp đơn 1 tấm
            if key == 32:
                should_save = True

            # Phím A: Bật/tắt chế độ chụp liên tục khi vỉ chạy tốc độ cao (2000 - 5000 mm/min)
            elif key in (ord("a"), ord("A")):
                auto_mode = not auto_mode
                state_str = "BẬT (Đang chụp liên tục)" if auto_mode else "TẮT"
                print(f"[AUTO-BURST] Đã {state_str}")

            # Phím E: Đổi nhanh Exposure 10000 us <-> 5000 us
            elif key in (ord("e"), ord("E")):
                current_exposure_us = 5000.0 if current_exposure_us == 10000.0 else 10000.0
                try:
                    camera.ExposureTimeAbs.SetValue(current_exposure_us)
                    print(f"[EXPOSURE] Đã đổi thời gian phơi sáng thành: {current_exposure_us} us")
                except Exception as exc:
                    print(f"[Cảnh báo] Không đổi được Exposure: {exc}")

            # Phím 0..5: Đổi nhanh nhãn tiền tố tên file
            elif key in CATEGORY_PREFIXES:
                current_prefix, current_label = CATEGORY_PREFIXES[key]
                print(f"[LOẠI VỈ] Đã chuyển sang chụp: {current_label} (Tiền tố: {current_prefix}_)")

            # Phím ESC hoặc Q: Thoát
            elif key == 27 or key in (ord("q"), ord("Q")):
                break

            # Kiểm tra chu kỳ chụp tự động nếu đang bật Auto-Burst
            if auto_mode and (current_time - last_auto_save_time >= AUTO_CAPTURE_INTERVAL_S):
                should_save = True
                last_auto_save_time = current_time

            if should_save:
                file_name = f"{current_prefix}_{next_index:06d}{FILE_EXTENSION}"
                save_path = OUTPUT_DIR / file_name

                success = cv2.imwrite(str(save_path), frame_original)
                if success:
                    saved_count += 1
                    next_index += 1
                    category_counts[current_prefix] += 1
                    print(
                        f"Đã lưu ảnh #{saved_count} [{frame_original.shape[1]}x{frame_original.shape[0]} Mono8]: "
                        f"{save_path.name}"
                    )
                else:
                    print("Không thể lưu ảnh:", save_path)

    except KeyboardInterrupt:
        print("\nĐã nhận lệnh dừng Ctrl+C.")

    finally:
        if camera.IsGrabbing():
            camera.StopGrabbing()
        if camera.IsOpen():
            camera.Close()
        cv2.destroyAllWindows()

        print("=" * 65)
        print("ĐÃ ĐÓNG CAMERA AN TOÀN.")
        print(f"Tổng số ảnh vừa chụp trong phiên: {saved_count}")
        for prefix, label in CATEGORY_PREFIXES.values():
            print(f"  - {label:25s}: {category_counts[prefix]} ảnh")
        print("Thư mục lưu ảnh:", OUTPUT_DIR.resolve())
        print("=" * 65)


if __name__ == "__main__":
    main()
