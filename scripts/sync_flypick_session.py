"""
BLISTER AI SYSTEM — SYNC FLY-PICK SESSION METRICS TO WEB SCADA
==============================================================
Ghi nhận dữ liệu thực nghiệm Fly-Pick tốc độ cao vào cơ sở dữ liệu
để hiển thị trực quan và tức thì trên giao diện Web SCADA Dashboard.
"""
import sys
import time
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from datetime import datetime, timezone, timedelta
from uuid import uuid4

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from core.models import Frame, Machine, Inspection
from database.repository import create_run, record_frame, finish_run
from database.service import snapshot


def sync_phien_2():
    print("=" * 72)
    print("ĐỒNG BỘ DỮ LIỆU FLY-PICK PHIÊN 2 (15 VỈ LIÊN TỤC) LÊN WEB SCADA")
    print("=" * 72)

    now = datetime.now(timezone.utc)
    t_start = now - timedelta(seconds=60)

    # 1. Tạo phiên chạy THỰC TẾ (REAL) trên Web SCADA
    run_name = "Fly-Pick 2000 mm/min — Phiên 2 (15 vỉ phân loại liên tục)"
    run_id = create_run(name=run_name, source="REAL", flow_id="flypick-phien2")
    print(f"[SCADA] Đã khởi tạo phiên máy REAL: {run_id}")
    print(f"        Tên phiên: {run_name}")

    # 2. Khung truyền ban đầu: Máy SẴN SÀNG (STOP)
    seq = 1
    t_curr = datetime.now(timezone.utc)
    f0 = Frame(
        run_id=run_id,
        seq=seq,
        timestamp=t_curr,
        machine=Machine(
            position_x=0.0,
            speed=0.0,
            counter=0,
            alarm=0,
            connected=True,
            running=False,
            servo_ready=True
        )
    )
    record_frame(f0)

    # 3. Chuyển sang trạng thái BĂNG TẢI CHẠY (RUN) 2000 mm/min
    seq += 1
    t_curr = datetime.now(timezone.utc)
    f1 = Frame(
        run_id=run_id,
        seq=seq,
        timestamp=t_curr,
        machine=Machine(
            position_x=130.0,
            speed=2000.0,
            counter=1000,
            alarm=0,
            connected=True,
            running=True,
            servo_ready=True
        )
    )
    record_frame(f1)

    # 4. Ghi nhận 15 vỉ thuốc từ Phiên 2 thực tế
    # 5 vỉ Thiếu viên (Box 1), 5 vỉ Sai viên (Box 2), 5 vỉ Bể/Rỗng (Box 3)
    blisters_data = [
        {"id": "T00012", "defect": "MISSING", "box": 1, "conf": 0.945, "err": -5.14, "desc": "Thiếu 2 viên (Box 1)"},
        {"id": "T00014", "defect": "WRONG_MODEL", "box": 2, "conf": 0.961, "err": -0.67, "desc": "Sai 3 viên (Box 2)"},
        {"id": "T00015", "defect": "BROKEN", "box": 3, "conf": 0.952, "err": +0.33, "desc": "Bể/vỡ viên (Box 3)"},
        {"id": "T00016", "defect": "MISSING", "box": 1, "conf": 0.938, "err": +2.54, "desc": "Thiếu 1 viên (Box 1)"},
        {"id": "T00017", "defect": "WRONG_MODEL", "box": 2, "conf": 0.965, "err": -0.45, "desc": "Sai 2 viên (Box 2)"},
        {"id": "T00018", "defect": "BROKEN", "box": 3, "conf": 0.941, "err": +0.11, "desc": "Bể/vỡ viên (Box 3)"},
        {"id": "T00019", "defect": "MISSING", "box": 1, "conf": 0.950, "err": +1.38, "desc": "Thiếu 2 viên (Box 1)"},
        {"id": "T00020", "defect": "WRONG_MODEL", "box": 2, "conf": 0.958, "err": -0.39, "desc": "Sai 3 viên (Box 2)"},
        {"id": "T00021", "defect": "BROKEN", "box": 3, "conf": 0.947, "err": -1.72, "desc": "Vỉ rỗng hoàn toàn (Box 3)"},
        {"id": "T00022", "defect": "MISSING", "box": 1, "conf": 0.935, "err": +2.37, "desc": "Thiếu 1 viên (Box 1)"},
        {"id": "T00023", "defect": "WRONG_MODEL", "box": 2, "conf": 0.962, "err": +0.33, "desc": "Sai 2 viên (Box 2)"},
        {"id": "T00024", "defect": "BROKEN", "box": 3, "conf": 0.954, "err": +0.44, "desc": "Bể/vỡ viên (Box 3)"},
        {"id": "T00025", "defect": "MISSING", "box": 1, "conf": 0.948, "err": +1.71, "desc": "Thiếu 3 viên (Box 1)"},
        {"id": "T00026", "defect": "WRONG_MODEL", "box": 2, "conf": 0.960, "err": +0.05, "desc": "Sai 3 viên (Box 2)"},
        {"id": "T00027", "defect": "BROKEN", "box": 3, "conf": 0.951, "err": +0.05, "desc": "Bể/vỡ viên (Box 3)"},
    ]

    for item in blisters_data:
        seq += 1
        time.sleep(0.02)
        t_curr = datetime.now(timezone.utc)
        box_str = f"BOX {item['box']}"
        prod_id = f"{item['id']}-{run_id[:6]}"
        inspection = Inspection(
            product_id=prod_id,
            timestamp=t_curr,
            source="REAL",
            result="NG",
            sorted_to="NG",
            defect_type=item["defect"],
            confidence=item["conf"],
            inspection_time=16.5,
            model_version="YOLOv26-Blister-v1",
            camera_id="Basler-acA1300-30gm"
        )
        f = Frame(
            run_id=run_id,
            seq=seq,
            timestamp=t_curr,
            machine=Machine(
                position_x=130.0,
                speed=2000.0,
                counter=seq * 50000,
                alarm=0,
                connected=True,
                running=True,
                servo_ready=True
            ),
            products=[inspection]
        )
        record_frame(f)
        print(f"  [ĐÃ LƯU] Vỉ #{item['id']}: {item['desc']} | Sai số đón: {item['err']:+5.2f} mm -> SCADA")

    # 5. Khung kết thúc phiên: Máy dừng an toàn (STOP)
    seq += 1
    time.sleep(0.02)
    t_curr = datetime.now(timezone.utc)
    f_stop = Frame(
        run_id=run_id,
        seq=seq,
        timestamp=t_curr,
        machine=Machine(
            position_x=0.0,
            speed=0.0,
            counter=seq * 50000,
            alarm=0,
            connected=True,
            running=False,
            servo_ready=True
        )
    )
    record_frame(f_stop)
    finish_run(run_id)

    print("\n" + "=" * 72)
    print("KIỂM TRA DỮ LIỆU ĐÃ LÊN WEB SCADA (SNAPSHOT):")
    s = snapshot(run_id)
    v = s["vision_status"]
    print(f"  Tổng sản phẩm đã kiểm tra: {v['total_checked']}")
    print(f"  Vỉ Đạt (Pass):             {v['OK']}")
    print(f"  Vỉ Lỗi (NG gắp vào Box):   {v['NG']}")
    print(f"  Chi tiết phân bố lỗi:     {v['defects']}")
    print(f"  Số lượng đã phân loại:    {v['sorted_count']}")
    print(f"  Độ lệch phân loại:        {v['sort_mismatch']}")
    print(f"  Sản phẩm mới nhất:        {s['products'][0]['product_id']} ({s['products'][0]['defect_type']})")
    print("=" * 72)
    print(">>> ĐỒNG BỘ THÀNH CÔNG! BẠN CÓ THỂ MỞ TRÌNH DUYỆT TẠI:")
    print("    http://localhost:8000/dashboard/")
    print("    Đăng nhập và kiểm tra trang PRODUCTION & HOME!")
    print("=" * 72)


if __name__ == "__main__":
    sync_phien_2()
