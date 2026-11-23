"""
Công cụ kiểm tra trực tiếp mô hình YOLO26 Vỉ Thuốc (5 class) trên luồng Camera Basler chuẩn Mono8 1280x960.
Độc lập 100% với hệ thống PLC/SCADA; dùng để:
  1. Kiểm tra thực tế góc đèn 35 độ và độ nét ở tốc độ 2000 - 5000 mm/min.
  2. Bắt tận tay và cảnh báo trên màn hình nếu có hiện tượng "2 object đè lên cùng 1 pocket" (IoU > 0.45 hoặc Tổng > 10).
"""
from pathlib import Path
import time

import cv2
import torch
from ultralytics import YOLO
from pypylon import pylon

from capture_basler_dataset import (
    PREFERRED_SERIAL,
    TARGET_WIDTH,
    TARGET_HEIGHT,
    TARGET_EXPOSURE_US,
    find_camera_device,
    configure_camera_for_system,
)


# ===========================
# CẤU HÌNH KIỂM TRA YOLO26
# ===========================

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SYSTEM_MODEL = ROOT_DIR / "models" / "best.pt"
LOCAL_MODEL = Path(__file__).resolve().parent / "best.pt"

MODEL_PATH = LOCAL_MODEL if LOCAL_MODEL.exists() else DEFAULT_SYSTEM_MODEL

CONFIDENCE = 0.40
IMG_SIZE = 960  # Khớp 100% với inference_imgsz=960 của V1_BLISTER_POCKET trong hệ thống thật

WINDOW_NAME = "Basler Mono8 1280x960 - YOLO26 Blister & Pocket Inspector"
DISPLAY_SCALE = 0.75

CLASS_COLORS = {
    "blister_full": (255, 180, 0),     # Xanh dương sáng
    "blister_partial": (255, 0, 255),  # Tím (Vỉ vỡ)
    "pocket_ok": (0, 220, 0),          # Xanh lá (Viên đạt)
    "pocket_empty": (0, 0, 255),       # Đỏ (Túi trống)
    "pocket_wrong": (0, 165, 255),     # Vàng cam (Viên sai)
}


def compute_iou(box_a, box_b):
    """Tính độ chồng lấn IoU giữa 2 bounding box [x1, y1, x2, y2]."""
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    inter_w = max(0.0, x2 - x1)
    inter_h = max(0.0, y2 - y1)
    inter_area = inter_w * inter_h
    if inter_area <= 0:
        return 0.0

    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union = area_a + area_b - inter_area
    return inter_area / union if union > 0 else 0.0


def find_overlapping_pockets(pocket_boxes, iou_threshold=0.45):
    """Tìm các cặp pocket đè lên nhau (2 object trong cùng 1 pocket)."""
    overlaps = []
    n = len(pocket_boxes)
    for i in range(n):
        for j in range(i + 1, n):
            iou = compute_iou(pocket_boxes[i]["xyxy"], pocket_boxes[j]["xyxy"])
            if iou >= iou_threshold:
                overlaps.append((pocket_boxes[i], pocket_boxes[j], iou))
    return overlaps


def main():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy file model tại: {MODEL_PATH}")

    device = 0 if torch.cuda.is_available() else "cpu"

    print("=" * 65)
    print("CÔNG CỤ KIỂM TRA TRỰC TIẾP YOLO26 TRÊN CAMERA BASLER (MONO8)")
    print("=" * 65)
    print("Thiết bị suy luận :", "GPU CUDA" if device == 0 else "CPU")
    print("Đường dẫn Model   :", MODEL_PATH)
    print("Kích thước suy luận:", IMG_SIZE)
    print("Ngưỡng Confidence :", CONFIDENCE)
    print("=" * 65)

    model = YOLO(str(MODEL_PATH))
    print("Các lớp trong Model:", model.names)

    factory = pylon.TlFactory.GetInstance()
    target_device, all_devices = find_camera_device(factory)

    if target_device is None:
        raise RuntimeError("Không tìm thấy camera Basler.")

    if not factory.IsDeviceAccessible(target_device, pylon.DeviceAccessMode_Control):
        raise RuntimeError(
            "Camera đang bị phần mềm khác (Pylon Viewer hoặc Vision Standalone) chiếm quyền! "
            "Hãy đóng các phần mềm đó trước."
        )

    camera = pylon.InstantCamera(factory.CreateDevice(target_device))
    camera.RegisterConfiguration(None, pylon.RegistrationMode_ReplaceAll, pylon.Cleanup_None)
    camera.Open()

    current_exposure_us = TARGET_EXPOSURE_US
    configure_camera_for_system(camera, exposure_us=current_exposure_us)

    camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)

    previous = time.perf_counter()

    try:
        while camera.IsGrabbing():
            grab = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
            try:
                if not grab.GrabSucceeded():
                    continue
                raw_mono = grab.Array.copy()
            finally:
                grab.Release()

            if raw_mono.ndim == 2:
                frame = cv2.cvtColor(raw_mono, cv2.COLOR_GRAY2BGR)
            else:
                gray = cv2.cvtColor(raw_mono, cv2.COLOR_BGR2GRAY)
                frame = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

            if frame.shape[:2] != (TARGET_HEIGHT, TARGET_WIDTH):
                frame = cv2.resize(frame, (TARGET_WIDTH, TARGET_HEIGHT), interpolation=cv2.INTER_AREA)

            t0 = time.perf_counter()
            results = model.predict(
                source=frame,
                imgsz=IMG_SIZE,
                conf=CONFIDENCE,
                device=device,
                verbose=False,
                save=False,
            )
            infer_ms = (time.perf_counter() - t0) * 1000.0
            result = results[0]

            display = frame.copy()
            counts = {
                "blister_full": 0,
                "blister_partial": 0,
                "pocket_ok": 0,
                "pocket_empty": 0,
                "pocket_wrong": 0,
            }
            pocket_boxes = []

            if result.boxes is not None:
                for box in result.boxes:
                    cls_id = int(box.cls[0])
                    cls_name = model.names.get(cls_id, str(cls_id))
                    conf = float(box.conf[0])
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                    if cls_name in counts:
                        counts[cls_name] += 1

                    if cls_name.startswith("pocket_"):
                        pocket_boxes.append({
                            "cls": cls_name,
                            "conf": conf,
                            "xyxy": [float(x1), float(y1), float(x2), float(y2)],
                        })

                    color = CLASS_COLORS.get(cls_name, (200, 200, 200))
                    thickness = 3 if cls_name.startswith("blister_") else 2

                    cv2.rectangle(display, (int(x1), int(y1)), (int(x2), int(y2)), color, thickness)
                    short_name = cls_name.replace("pocket_", "P_").replace("blister_", "B_")
                    cv2.putText(
                        display,
                        f"{short_name} {conf:.2f}",
                        (int(x1), max(18, int(y1) - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.52,
                        color,
                        2,
                    )

            # Kiểm tra hiện tượng 2 object đè lên cùng 1 pocket
            overlaps = find_overlapping_pockets(pocket_boxes, iou_threshold=0.45)
            for p_a, p_b, iou in overlaps:
                ax1, ay1, ax2, ay2 = map(int, p_a["xyxy"])
                cv2.rectangle(display, (ax1 - 3, ay1 - 3), (ax2 + 3, ay2 + 3), (0, 0, 255), 3)
                cv2.putText(
                    display,
                    f"TRUNG 2 BOX ({p_a['cls'].split('_')[-1]}+{p_b['cls'].split('_')[-1]})",
                    (ax1, min(TARGET_HEIGHT - 10, ay2 + 18)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 0, 255),
                    2,
                )

            now = time.perf_counter()
            fps = 1.0 / (now - previous) if now > previous else 0.0
            previous = now

            total_pockets = counts["pocket_ok"] + counts["pocket_empty"] + counts["pocket_wrong"]

            # Bảng thông tin tổng hợp góc trái
            overlay = display.copy()
            cv2.rectangle(overlay, (10, 10), (650, 210), (20, 20, 20), -1)
            cv2.addWeighted(overlay, 0.65, display, 0.35, 0, display)

            cv2.putText(
                display,
                f"FPS: {fps:.1f} | Infer: {infer_ms:.1f} ms | MONO8 {TARGET_WIDTH}x{TARGET_HEIGHT} | imgsz={IMG_SIZE}",
                (22, 38),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.62,
                (0, 255, 255),
                2,
            )
            cv2.putText(
                display,
                f"Pockets: OK={counts['pocket_ok']} | Empty={counts['pocket_empty']} | Wrong={counts['pocket_wrong']} | TONG={total_pockets}/10",
                (22, 72),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 0) if (total_pockets == 10 and not overlaps) else (0, 165, 255),
                2,
            )
            cv2.putText(
                display,
                f"Blister: Full={counts['blister_full']} | Partial(Vo)={counts['blister_partial']}",
                (22, 104),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.60,
                (255, 220, 100),
                2,
            )

            if overlaps or total_pockets > 10:
                warn_msg = f"CANH BAO: Phat hien {len(overlaps)} cap pocket de nhau (Tong pocket={total_pockets})!"
                cv2.putText(display, warn_msg, (22, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 0, 255), 2)
            else:
                cv2.putText(
                    display,
                    "Trang thai Pocket: KHONG CO BOX TRUNG LAP",
                    (22, 140),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.60,
                    (0, 255, 128),
                    2,
                )

            cv2.putText(
                display,
                "[E]: Doi Exposure (10000 <-> 5000 us)  |  [ESC / Q]: Thoat",
                (22, 180),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.54,
                (220, 220, 220),
                1,
            )

            if DISPLAY_SCALE != 1.0:
                display = cv2.resize(
                    display,
                    None,
                    fx=DISPLAY_SCALE,
                    fy=DISPLAY_SCALE,
                    interpolation=cv2.INTER_AREA,
                )

            cv2.imshow(WINDOW_NAME, display)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("e"), ord("E")):
                current_exposure_us = 5000.0 if current_exposure_us == 10000.0 else 10000.0
                try:
                    camera.ExposureTimeAbs.SetValue(current_exposure_us)
                    print(f"[EXPOSURE] Đã đổi thời gian phơi sáng thành: {current_exposure_us} us")
                except Exception as exc:
                    print(f"[Cảnh báo] Không đổi được Exposure: {exc}")
            elif key == 27 or key in (ord("q"), ord("Q")):
                break

    finally:
        if camera.IsGrabbing():
            camera.StopGrabbing()
        if camera.IsOpen():
            camera.Close()
        cv2.destroyAllWindows()
        print("Đã đóng camera an toàn.")


if __name__ == "__main__":
    main()
